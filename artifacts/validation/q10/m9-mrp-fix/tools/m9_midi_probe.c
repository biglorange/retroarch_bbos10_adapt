#define _QNX_SOURCE 1
#include <dlfcn.h>
#include <stdarg.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "libretro.h"
#include "midi_player.h"

typedef int32_t (*audio_play_fn)(int32_t type, const void *data, uint32_t data_len, int32_t loop);
typedef int32_t (*audio_stop_fn)(int32_t type);
typedef mj_player *(*mj_create_fn)(const mj_config *cfg);
typedef void (*mj_destroy_fn)(mj_player *p);
typedef int (*mj_load_fn)(mj_player *p, const void *data, size_t len);
typedef void (*mj_start_fn)(mj_player *p, int loop);
typedef void (*mj_stop_fn)(mj_player *p);
typedef void (*mj_resume_fn)(mj_player *p);
typedef void (*mj_unload_fn)(mj_player *p);
typedef void (*mj_render_fn)(mj_player *p, int16_t *out, size_t frames);
typedef void (*mj_get_info_fn)(const mj_player *p, mj_info *out);
typedef int (*mj_playing_fn)(const mj_player *p);
typedef int (*mj_active_fn)(const mj_player *p);
typedef double (*mj_score_ms_fn)(const mj_player *p);
typedef const char *(*mj_error_fn)(const mj_player *p);

static FILE *logf;
static FILE *wavf;
static char sys_dir[1024];
static char save_dir[1024];
static char core_dir[1024];

static unsigned long long stat_frames, stat_nonzero, stat_peak, stat_sum;
static unsigned long long wav_total_frames;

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

static void stats_reset(void)
{
    stat_frames = stat_nonzero = stat_peak = stat_sum = 0;
}

static void stats_add(const int16_t *data, size_t frames)
{
    size_t i;
    stat_frames += frames;
    for (i = 0; i < frames * 2; ++i) {
        int v = data[i];
        unsigned a = (unsigned)(v < 0 ? -v : v);
        if (v != 0) stat_nonzero++;
        if (a > stat_peak) stat_peak = a;
        stat_sum += a;
    }
}

static void stats_log(const char *phase)
{
    unsigned long long samples = stat_frames * 2;
    double mean = samples ? (double)stat_sum / (double)samples : 0.0;
    plog("PHASE %s frames=%llu samples=%llu nonzero=%llu peak=%llu mean_abs=%.3f",
         phase, stat_frames, samples, stat_nonzero, stat_peak, mean);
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
}

static void RETRO_CALLCONV h_audio_sample(int16_t left, int16_t right)
{
    int16_t s[2] = { left, right };
    stats_add(s, 1);
}

static size_t RETRO_CALLCONV h_audio_batch(const int16_t *data, size_t frames)
{
    stats_add(data, frames);
    if (wavf) {
        fwrite(data, sizeof(int16_t), frames * 2, wavf);
        wav_total_frames += frames;
    }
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
        case RETRO_ENVIRONMENT_GET_LIBRETRO_PATH:
            if (data) *(const char **)data = ".";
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

static void *sym(void *h, const char *name, int required)
{
    void *p = dlsym(h, name);
    if (!p && required) {
        fprintf(stderr, "missing symbol %s\n", name);
        exit(3);
    }
    return p;
}

static unsigned char *read_all(const char *path, size_t *out_len)
{
    FILE *f = fopen(path, "rb");
    long n;
    unsigned char *buf;
    if (!f) return NULL;
    fseek(f, 0, SEEK_END);
    n = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (n <= 0) { fclose(f); return NULL; }
    buf = (unsigned char *)malloc((size_t)n);
    if (!buf) { fclose(f); return NULL; }
    if (fread(buf, 1, (size_t)n, f) != (size_t)n) {
        free(buf); fclose(f); return NULL;
    }
    fclose(f);
    *out_len = (size_t)n;
    return buf;
}

static void write_wav_header(FILE *f, unsigned long long frames)
{
    uint32_t data_len = (uint32_t)(frames * 4);
    uint32_t riff_len = 36 + data_len, fmt_len = 16, rate = 44100, byte_rate = 44100 * 4;
    uint16_t fmt = 1, channels = 2, align = 4, bits = 16;
    fseek(f, 0, SEEK_SET);
    fwrite("RIFF", 1, 4, f); fwrite(&riff_len, 4, 1, f);
    fwrite("WAVEfmt ", 1, 8, f); fwrite(&fmt_len, 4, 1, f);
    fwrite(&fmt, 2, 1, f); fwrite(&channels, 2, 1, f);
    fwrite(&rate, 4, 1, f); fwrite(&byte_rate, 4, 1, f);
    fwrite(&align, 2, 1, f); fwrite(&bits, 2, 1, f);
    fwrite("data", 1, 4, f); fwrite(&data_len, 4, 1, f);
    fflush(f);
}

int main(int argc, char **argv)
{
    const char *core_path = NULL, *content = NULL, *midi_path = NULL;
    const char *log_path = NULL, *wav_path = NULL;
    int i;
    void *h;
    unsigned char *midi;
    size_t midi_len = 0;
    void (*fn_set_environment)(retro_environment_t);
    void (*fn_set_video_refresh)(retro_video_refresh_t);
    void (*fn_set_audio_sample)(retro_audio_sample_t);
    void (*fn_set_audio_sample_batch)(retro_audio_sample_batch_t);
    void (*fn_set_input_poll)(retro_input_poll_t);
    void (*fn_set_input_state)(retro_input_state_t);
    void (*retro_init_fn)(void);
    void (*retro_deinit_fn)(void);
    void (*retro_get_system_info_fn)(struct retro_system_info *);
    bool (*retro_load_game_fn)(const struct retro_game_info *);
    void (*retro_unload_game_fn)(void);
    void (*retro_run_fn)(void);
    audio_play_fn play_fn;
    audio_stop_fn stop_fn;
    mj_create_fn create_fn;
    mj_destroy_fn destroy_fn;
    mj_load_fn mj_load_fn_p;
    mj_start_fn start_fn;
    mj_stop_fn stop_fn_p;
    mj_resume_fn resume_fn;
    mj_unload_fn unload_fn;
    mj_render_fn render_fn;
    mj_get_info_fn get_info_fn;
    mj_playing_fn playing_fn;
    mj_active_fn active_fn;
    mj_score_ms_fn score_fn;
    mj_error_fn error_fn;
    int16_t *render_buf;
    struct retro_game_info game;
    struct retro_system_info si;

    for (i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--core") && i + 1 < argc) core_path = argv[++i];
        else if (!strcmp(argv[i], "--content") && i + 1 < argc) content = argv[++i];
        else if (!strcmp(argv[i], "--midi") && i + 1 < argc) midi_path = argv[++i];
        else if (!strcmp(argv[i], "--log") && i + 1 < argc) log_path = argv[++i];
        else if (!strcmp(argv[i], "--wav") && i + 1 < argc) wav_path = argv[++i];
    }
    if (!core_path || !content || !midi_path) {
        fprintf(stderr, "usage: %s --core SO --content MRP --midi FILE [--log FILE] [--wav FILE]\n", argv[0]);
        return 2;
    }
    logf = fopen(log_path ? log_path : "m9_midi_probe.log", "a");
    if (!logf) return 2;
    sys_dir[0] = save_dir[0] = core_dir[0] = 0;
    { const char *e = getenv("M9_SYSTEM_DIR"); if (e) snprintf(sys_dir, sizeof sys_dir, "%s", e);
      e = getenv("M9_SAVE_DIR"); if (e) snprintf(save_dir, sizeof save_dir, "%s", e);
      e = getenv("M9_CORE_ASSETS_DIR"); if (e) snprintf(core_dir, sizeof core_dir, "%s", e); }
    midi = read_all(midi_path, &midi_len);
    if (!midi) { plog("ERROR cannot read midi %s", midi_path); return 4; }
    plog("MIDI_FIXTURE path=%s bytes=%u", midi_path, (unsigned)midi_len);

    h = dlopen(core_path, RTLD_NOW);
    if (!h) { plog("ERROR dlopen %s", dlerror()); return 5; }
    fn_set_environment = (void (*)(retro_environment_t))sym(h, "retro_set_environment", 1);
    fn_set_video_refresh = (void (*)(retro_video_refresh_t))sym(h, "retro_set_video_refresh", 1);
    fn_set_audio_sample = (void (*)(retro_audio_sample_t))sym(h, "retro_set_audio_sample", 0);
    fn_set_audio_sample_batch = (void (*)(retro_audio_sample_batch_t))sym(h, "retro_set_audio_sample_batch", 1);
    fn_set_input_poll = (void (*)(retro_input_poll_t))sym(h, "retro_set_input_poll", 1);
    fn_set_input_state = (void (*)(retro_input_state_t))sym(h, "retro_set_input_state", 1);
    retro_init_fn = (void (*)(void))sym(h, "retro_init", 1);
    retro_deinit_fn = (void (*)(void))sym(h, "retro_deinit", 1);
    retro_get_system_info_fn = (void (*)(struct retro_system_info *))sym(h, "retro_get_system_info", 1);
    retro_load_game_fn = (bool (*)(const struct retro_game_info *))sym(h, "retro_load_game", 1);
    retro_unload_game_fn = (void (*)(void))sym(h, "retro_unload_game", 1);
    retro_run_fn = (void (*)(void))sym(h, "retro_run", 1);
    play_fn = (audio_play_fn)sym(h, "vmrp_audio_play", 1);
    stop_fn = (audio_stop_fn)sym(h, "vmrp_audio_stop", 1);
    create_fn = (mj_create_fn)sym(h, "mj_create", 1);
    destroy_fn = (mj_destroy_fn)sym(h, "mj_destroy", 1);
    mj_load_fn_p = (mj_load_fn)sym(h, "mj_load", 1);
    start_fn = (mj_start_fn)sym(h, "mj_start", 1);
    stop_fn_p = (mj_stop_fn)sym(h, "mj_stop", 1);
    resume_fn = (mj_resume_fn)sym(h, "mj_resume", 1);
    unload_fn = (mj_unload_fn)sym(h, "mj_unload", 1);
    render_fn = (mj_render_fn)sym(h, "mj_render", 1);
    get_info_fn = (mj_get_info_fn)sym(h, "mj_get_info", 1);
    playing_fn = (mj_playing_fn)sym(h, "mj_playing", 1);
    active_fn = (mj_active_fn)sym(h, "mj_active", 1);
    score_fn = (mj_score_ms_fn)sym(h, "mj_score_ms", 1);
    error_fn = (mj_error_fn)sym(h, "mj_error", 1);

    /* -------- Direct MIDI module lifecycle inside the candidate core -------- */
    {
        mj_config cfg;
        mj_player *p;
        mj_info info;
        int rc;
        cfg.sample_rate = 44100; cfg.max_voices = 0; cfg.gain = 0.35f;
        p = create_fn(&cfg);
        plog("MJ_CREATE ok=%d", p ? 1 : 0);
        if (!p) return 6;
        rc = mj_load_fn_p(p, midi, midi_len);
        plog("MJ_LOAD rc=%d err=%s", rc, error_fn(p) ? error_fn(p) : "(none)");
        if (rc != 0) return 7;
        get_info_fn(p, &info);
        plog("MJ_INFO format=%d tracks=%d division=%u events=%u note_on=%u note_off=%u score_ms=%.1f",
             info.format, info.tracks, (unsigned)info.division, (unsigned)info.events,
             (unsigned)info.note_on, (unsigned)info.note_off, score_fn(p));
        render_buf = (int16_t *)malloc(735 * 2 * sizeof(int16_t));
        if (!render_buf) return 8;
        start_fn(p, 0);
        plog("MJ_START playing=%d active=%d", playing_fn(p), active_fn(p));
        stats_reset();
        for (i = 0; i < 60; ++i) { render_fn(p, render_buf, 735); stats_add(render_buf, 735); }
        stats_log("MJ_START_RENDER");
        stop_fn_p(p);
        plog("MJ_STOP playing=%d active=%d", playing_fn(p), active_fn(p));
        stats_reset();
        for (i = 0; i < 30; ++i) { render_fn(p, render_buf, 735); stats_add(render_buf, 735); }
        stats_log("MJ_STOP_RENDER");
        resume_fn(p);
        plog("MJ_RESUME playing=%d active=%d", playing_fn(p), active_fn(p));
        stats_reset();
        for (i = 0; i < 60; ++i) { render_fn(p, render_buf, 735); stats_add(render_buf, 735); }
        stats_log("MJ_RESUME_RENDER");
        unload_fn(p);
        plog("MJ_UNLOAD playing=%d active=%d", playing_fn(p), active_fn(p));
        stats_reset();
        for (i = 0; i < 30; ++i) { render_fn(p, render_buf, 735); stats_add(render_buf, 735); }
        stats_log("MJ_UNLOAD_RENDER");
        destroy_fn(p);
        plog("MJ_DESTROY done");
        free(render_buf);
    }

    /* -------- Integrated libretro core audio path with content loaded -------- */
    if (wav_path) {
        wavf = fopen(wav_path, "w+b");
        if (wavf) {
            unsigned char hdr[44] = {0};
            fwrite(hdr, 1, sizeof hdr, wavf);
        }
    }
    fn_set_environment(h_env);
    fn_set_video_refresh(h_video);
    if (fn_set_audio_sample) fn_set_audio_sample(h_audio_sample);
    fn_set_audio_sample_batch(h_audio_batch);
    fn_set_input_poll(h_poll);
    fn_set_input_state(h_input);
    retro_init_fn();
    memset(&si, 0, sizeof si);
    retro_get_system_info_fn(&si);
    plog("RETRO_INIT name=%s version=%s", si.library_name ? si.library_name : "",
         si.library_version ? si.library_version : "");
    memset(&game, 0, sizeof game);
    game.path = content;
    if (!retro_load_game_fn(&game)) { plog("ERROR retro_load_game failed"); return 9; }
    plog("RETRO_LOADED content=%s", content);
    for (i = 0; i < 20; ++i) retro_run_fn();
    stats_reset();
    plog("CORE_PLAY rc=%d", play_fn(0 /* VMRP_AUDIO_MIDI */, midi, (uint32_t)midi_len, 0));
    for (i = 0; i < 90; ++i) retro_run_fn();
    stats_log("CORE_MIDI_PLAY_PCM");
    stop_fn(0);
    stats_reset();
    for (i = 0; i < 30; ++i) retro_run_fn();
    stats_log("CORE_MIDI_STOP_PCM");
    plog("CORE_REPLAY_RC=%d", play_fn(0, midi, (uint32_t)midi_len, 0));
    stats_reset();
    for (i = 0; i < 90; ++i) retro_run_fn();
    stats_log("CORE_MIDI_REPLAY_PCM");
    stop_fn(0);
    stats_reset();
    for (i = 0; i < 30; ++i) retro_run_fn();
    stats_log("CORE_MIDI_STOP2_PCM");
    retro_unload_game_fn();
    retro_deinit_fn();
    dlclose(h);
    if (wavf) { write_wav_header(wavf, wav_total_frames); fclose(wavf); }
    free(midi);
    plog("MIDI_PROBE_DONE");
    if (logf) fclose(logf);
    return 0;
}
