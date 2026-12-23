#define _QNX_SOURCE 1
#include <dlfcn.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "libretro.h"

static FILE *logf;
static char sys_dir[1024], save_dir[1024], core_dir[1024];
static unsigned frames_run;
static unsigned video_frames;
static unsigned long long audio_frames;

static void plog(const char *fmt, ...)
{
    va_list ap;
    if (!logf) return;
    va_start(ap, fmt);
    vfprintf(logf, fmt, ap);
    va_end(ap);
    fputc('\n', logf);
    fflush(logf);
}

static void RETRO_CALLCONV h_log(enum retro_log_level level, const char *fmt, ...)
{
    va_list ap;
    (void)level;
    if (!logf) return;
    va_start(ap, fmt);
    vfprintf(logf, fmt, ap);
    va_end(ap);
    fputc('\n', logf);
    fflush(logf);
}

static void RETRO_CALLCONV h_video(const void *data, unsigned width,
      unsigned height, size_t pitch)
{
    (void)data; (void)width; (void)height; (void)pitch;
    video_frames++;
}

static void RETRO_CALLCONV h_audio_sample(int16_t left, int16_t right)
{
    (void)left; (void)right;
}

static size_t RETRO_CALLCONV h_audio_batch(const int16_t *data, size_t frames)
{
    (void)data;
    audio_frames += frames;
    return frames;
}

static void RETRO_CALLCONV h_poll(void) {}
static int16_t RETRO_CALLCONV h_input(unsigned port, unsigned device,
      unsigned index, unsigned id)
{
    (void)port; (void)device; (void)index; (void)id;
    return 0;
}

static bool RETRO_CALLCONV h_env(unsigned cmd, void *data)
{
    switch (cmd) {
        case RETRO_ENVIRONMENT_GET_LOG_INTERFACE:
            if (data) ((struct retro_log_callback *)data)->log = h_log;
            return true;
        case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:
            if (data) *(const char **)data = sys_dir;
            return true;
        case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
            if (data) *(const char **)data = save_dir;
            return true;
        case RETRO_ENVIRONMENT_GET_CORE_ASSETS_DIRECTORY:
            if (data) *(const char **)data = core_dir;
            return true;
        case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT:
            return data && (*(const enum retro_pixel_format *)data == RETRO_PIXEL_FORMAT_RGB565 ||
                            *(const enum retro_pixel_format *)data == RETRO_PIXEL_FORMAT_XRGB8888);
        case RETRO_ENVIRONMENT_GET_CORE_OPTIONS_VERSION:
            if (data) *(unsigned *)data = 0;
            return true;
        case RETRO_ENVIRONMENT_GET_LANGUAGE:
            if (data) *(unsigned *)data = RETRO_LANGUAGE_ENGLISH;
            return true;
        case RETRO_ENVIRONMENT_GET_INPUT_BITMASKS:
        case RETRO_ENVIRONMENT_GET_PREFERRED_HW_RENDER:
        case RETRO_ENVIRONMENT_GET_RUMBLE_INTERFACE:
        case RETRO_ENVIRONMENT_GET_VARIABLE:
            return false;
        case RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE:
            if (data) *(bool *)data = false;
            return true;
        case RETRO_ENVIRONMENT_SET_VARIABLES:
        case RETRO_ENVIRONMENT_SET_CORE_OPTIONS:
        case RETRO_ENVIRONMENT_SET_CORE_OPTIONS_INTL:
        case RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2:
        case RETRO_ENVIRONMENT_SET_CORE_OPTIONS_V2_INTL:
        case RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME:
        case RETRO_ENVIRONMENT_SET_PERFORMANCE_LEVEL:
        case RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS:
        case RETRO_ENVIRONMENT_SET_KEYBOARD_CALLBACK:
        case RETRO_ENVIRONMENT_SET_SERIALIZATION_QUIRKS:
        case RETRO_ENVIRONMENT_SET_MEMORY_MAPS:
        case RETRO_ENVIRONMENT_SET_GEOMETRY:
        case RETRO_ENVIRONMENT_SET_SYSTEM_AV_INFO:
        case RETRO_ENVIRONMENT_SET_MESSAGE:
        case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO:
            return true;
        case RETRO_ENVIRONMENT_GET_AUDIO_VIDEO_ENABLE:
            if (data) *(unsigned *)data = 3;
            return true;
        case RETRO_ENVIRONMENT_GET_TARGET_REFRESH_RATE:
            if (data) *(float *)data = 60.0f;
            return true;
        case RETRO_ENVIRONMENT_SHUTDOWN:
            return true;
        default:
            return false;
    }
}

static void *sym(void *h, const char *n)
{
    void *p = dlsym(h, n);
    if (!p) { plog("ERROR missing_symbol=%s", n); exit(3); }
    return p;
}

int main(int argc, char **argv)
{
    const char *core_path = NULL, *content = NULL, *log_path = NULL;
    void *h;
    void **active_backend_ptr;
    void (*retro_init_fn)(void);
    void (*set_env)(retro_environment_t);
    void (*set_video)(retro_video_refresh_t);
    void (*set_sample)(retro_audio_sample_t);
    void (*set_batch)(retro_audio_sample_batch_t);
    void (*set_poll)(retro_input_poll_t);
    void (*set_state)(retro_input_state_t);
    void (*retro_deinit_fn)(void);
    bool (*retro_load_fn)(const struct retro_game_info *);
    void (*retro_unload_fn)(void);
    void (*retro_run_fn)(void);
    int i, cycle, cycles = 3;
    struct retro_game_info game;

    for (i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--core") && i + 1 < argc) core_path = argv[++i];
        else if (!strcmp(argv[i], "--content") && i + 1 < argc) content = argv[++i];
        else if (!strcmp(argv[i], "--log") && i + 1 < argc) log_path = argv[++i];
        else if (!strcmp(argv[i], "--cycles") && i + 1 < argc) cycles = atoi(argv[++i]);
    }
    if (!core_path || !content) {
        fprintf(stderr, "usage: %s --core SO --content MRP [--log FILE] [--cycles N]\n", argv[0]);
        return 2;
    }
    logf = fopen(log_path ? log_path : "m9_mrp_lifecycle.log", "a");
    if (!logf) return 2;
    sys_dir[0] = save_dir[0] = core_dir[0] = 0;
    { const char *e = getenv("M9_SYSTEM_DIR"); if (e) snprintf(sys_dir, sizeof sys_dir, "%s", e);
      e = getenv("M9_SAVE_DIR"); if (e) snprintf(save_dir, sizeof save_dir, "%s", e);
      e = getenv("M9_CORE_ASSETS_DIR"); if (e) snprintf(core_dir, sizeof core_dir, "%s", e); }
    h = dlopen(core_path, RTLD_NOW);
    if (!h) { plog("ERROR dlopen %s", dlerror()); return 5; }
    active_backend_ptr = (void **)sym(h, "active_backend");
    retro_init_fn = (void (*)(void))sym(h, "retro_init");
    set_env = (void (*)(retro_environment_t))sym(h, "retro_set_environment");
    set_video = (void (*)(retro_video_refresh_t))sym(h, "retro_set_video_refresh");
    set_sample = (void (*)(retro_audio_sample_t))NULL;
    { void *p = dlsym(h, "retro_set_audio_sample"); if (p) memcpy(&set_sample, &p, sizeof(p)); }
    set_batch = (void (*)(retro_audio_sample_batch_t))sym(h, "retro_set_audio_sample_batch");
    set_poll = (void (*)(retro_input_poll_t))sym(h, "retro_set_input_poll");
    set_state = (void (*)(retro_input_state_t))sym(h, "retro_set_input_state");
    retro_deinit_fn = (void (*)(void))sym(h, "retro_deinit");
    retro_load_fn = (bool (*)(const struct retro_game_info *))sym(h, "retro_load_game");
    retro_unload_fn = (void (*)(void))sym(h, "retro_unload_game");
    retro_run_fn = (void (*)(void))sym(h, "retro_run");

    plog("LIFECYCLE_START core=%s content=%s cycles=%d active_backend_initial=%p",
         core_path, content, cycles, *active_backend_ptr);
    for (cycle = 1; cycle <= cycles; ++cycle) {
        memset(&game, 0, sizeof game);
        game.path = content;
        set_env(h_env);
        set_video(h_video);
        if (set_sample) set_sample(h_audio_sample);
        set_batch(h_audio_batch);
        set_poll(h_poll);
        set_state(h_input);
        retro_init_fn();
        plog("CYCLE %d INIT active_backend=%p", cycle, *active_backend_ptr);
        if (!retro_load_fn(&game)) { plog("CYCLE %d LOAD_FAIL", cycle); return 6; }
        plog("CYCLE %d LOADED active_backend=%p", cycle, *active_backend_ptr);
        if (*active_backend_ptr == NULL) { plog("CYCLE %d ERROR active_backend_null_after_load", cycle); return 7; }
        frames_run = 0; video_frames = 0; audio_frames = 0;
        for (i = 0; i < 120; ++i) { retro_run_fn(); frames_run++; }
        plog("CYCLE %d RUN frames=%u video_frames=%u audio_frames=%llu active_backend=%p",
             cycle, frames_run, video_frames, audio_frames, *active_backend_ptr);
        retro_unload_fn();
        plog("CYCLE %d UNLOAD active_backend=%p", cycle, *active_backend_ptr);
        retro_deinit_fn();
        if (*active_backend_ptr != NULL) { plog("CYCLE %d ERROR active_backend_not_cleared=%p", cycle, *active_backend_ptr); return 8; }
        plog("CYCLE %d DEINIT active_backend_cleared=1", cycle);
    }
    dlclose(h);
    plog("LIFECYCLE_DONE cycles=%d", cycles);
    if (logf) fclose(logf);
    return 0;
}
