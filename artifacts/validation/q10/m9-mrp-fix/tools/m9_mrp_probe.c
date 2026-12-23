#define _QNX_SOURCE
#include <stdint.h>
#include <stdbool.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <dlfcn.h>
#include "libretro.h"

typedef struct {
   void *handle;
   void (*set_environment)(retro_environment_t);
   void (*set_video_refresh)(retro_video_refresh_t);
   void (*set_audio_sample)(retro_audio_sample_t);
   void (*set_audio_sample_batch)(retro_audio_sample_batch_t);
   void (*set_input_poll)(retro_input_poll_t);
   void (*set_input_state)(retro_input_state_t);
   void (*init)(void);
   void (*deinit)(void);
   unsigned (*api_version)(void);
   void (*get_system_info)(struct retro_system_info *);
   void (*get_system_av_info)(struct retro_system_av_info *);
   void (*set_controller_port_device)(unsigned, unsigned);
   void (*reset)(void);
   void (*run)(void);
   bool (*load_game)(const struct retro_game_info *);
   void (*unload_game)(void);
   bool (*load_game_special)(unsigned, const struct retro_game_info *, size_t);
   size_t (*serialize_size)(void);
   bool (*serialize)(void *, size_t);
   bool (*unserialize)(const void *, size_t);
   void (*cheat_reset)(void);
   void (*cheat_set)(unsigned, bool, const char *);
   void *(*get_memory_data)(unsigned);
   size_t (*get_memory_size)(unsigned);
} libretro_api_t;

static libretro_api_t api;
static FILE *logf;
static int ff_supported = 1;
static unsigned long long ff_calls;
static unsigned frame_no;
static unsigned target_frames = 180;
static int state_test = 0;
static int write_wav = 0;
static FILE *wavf;
static unsigned long long wav_frames;
static long long audio_nonzero;
static unsigned long long audio_frames_total;
static unsigned long long video_frames;
static unsigned video_first_w, video_first_h, video_first_pitch;
static unsigned long long input_hits;
static unsigned long long frame_hash;
static unsigned char *last_fb;
static unsigned last_w, last_h, last_pitch;
static char dump_path[1024];
static char save_dir[1024];
static char sys_dir[1024];
static char core_dir[1024];
static char state_path[1024];
static char wav_path[1024];
static char input_script[1024];
static int key_ranges[64][3];
static int key_range_count;
static int reenv_frame = 0;
static int reenv_done = 0;
static const char *log_path_arg;

static void plog(const char *fmt, ...)
{
   va_list ap;
   if (!logf)
      return;
   va_start(ap, fmt);
   vfprintf(logf, fmt, ap);
   va_end(ap);
   fputc('\n', logf);
   fflush(logf);
}

static double now_ms(void)
{
   struct timespec ts;
   if (clock_gettime(CLOCK_MONOTONIC, &ts) != 0)
      return 0.0;
   return (double)ts.tv_sec * 1000.0 + (double)ts.tv_nsec / 1e6;
}

static void RETRO_CALLCONV h_log(enum retro_log_level level, const char *fmt, ...)
{
   va_list ap;
   (void)level;
   if (logf) {
      va_start(ap, fmt);
      vfprintf(logf, fmt, ap);
      va_end(ap);
      fputc('\n', logf);
      fflush(logf);
   }
}

static void RETRO_CALLCONV h_video(const void *data, unsigned width,
      unsigned height, size_t pitch)
{
   const uint8_t *p = (const uint8_t *)data;
   unsigned y;
   uint64_t h = 1469598103934665603ULL;
   video_frames++;
   if (data && width && height && dump_path[0]) {
      size_t need = (size_t)height * pitch;
      if (!last_fb || last_w != width || last_h != height || last_pitch != pitch) {
         free(last_fb);
         last_fb = (unsigned char *)malloc(need);
         last_w = width; last_h = height; last_pitch = (unsigned)pitch;
      }
      if (last_fb) memcpy(last_fb, data, need);
   }
   if (!video_first_w && width && height) {
      video_first_w = width;
      video_first_h = height;
      video_first_pitch = (unsigned)pitch;
      plog("VIDEO_FIRST frame=%u width=%u height=%u pitch=%u", frame_no, width, height, (unsigned)pitch);
   }
   if (!p) {
      frame_hash = 0;
      return;
   }
   for (y = 0; y < height; ++y) {
      const uint8_t *row = p + (size_t)y * pitch;
      unsigned x;
      for (x = 0; x < width; ++x) {
         h ^= row[x * 2];
         h *= 1099511628211ULL;
         h ^= row[x * 2 + 1];
         h *= 1099511628211ULL;
      }
   }
   frame_hash = (unsigned long long)h;
}

static void RETRO_CALLCONV h_audio_sample(int16_t left, int16_t right)
{
   (void)left; (void)right;
}

static size_t RETRO_CALLCONV h_audio_batch(const int16_t *data, size_t frames)
{
   size_t i;
   if (write_wav && wavf) {
      uint32_t n = (uint32_t)(frames * 2);
      fwrite(&n, 4, 1, wavf);
      fwrite(data, 2, frames * 2, wavf);
      wav_frames += frames;
   }
   audio_frames_total += frames;
   for (i = 0; i < frames * 2; ++i)
      if (data[i] != 0)
         audio_nonzero++;
   return frames;
}

static void RETRO_CALLCONV h_poll(void) {}
static int16_t RETRO_CALLCONV h_input(unsigned port, unsigned device,
      unsigned index, unsigned id)
{
   int i;
   int want;
   if (port != 0)
      return 0;
   if (device == RETRO_DEVICE_JOYPAD)
      want = (int)id;
   else if (device == RETRO_DEVICE_KEYBOARD)
      want = 1000 + (int)id;
   else
      return 0;
   (void)index;
   for (i = 0; i < key_range_count; ++i) {
      if (key_ranges[i][2] == want &&
          (int)frame_no >= key_ranges[i][0] &&
          (int)frame_no <= key_ranges[i][1]) {
         input_hits++;
         return 1;
      }
   }
   return 0;
}

static bool RETRO_CALLCONV h_env(unsigned cmd, void *data)
{
   switch (cmd) {
      case RETRO_ENVIRONMENT_GET_LOG_INTERFACE: {
         struct retro_log_callback *cb = (struct retro_log_callback *)data;
         if (cb) cb->log = h_log;
         return true;
      }
      case RETRO_ENVIRONMENT_GET_FASTFORWARDING:
         ff_calls++;
         if (data) *(bool *)data = false;
         return ff_supported ? true : false;
      case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:
         if (data) *(const char **)data = sys_dir[0] ? sys_dir : ".";
         return true;
      case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
         if (data) *(const char **)data = save_dir[0] ? save_dir : ".";
         return true;
      case RETRO_ENVIRONMENT_GET_CORE_ASSETS_DIRECTORY:
         if (data) *(const char **)data = core_dir[0] ? core_dir : ".";
         return true;
      case RETRO_ENVIRONMENT_GET_LIBRETRO_PATH:
         if (data) *(const char **)data = "/accounts/1000/shared/m8-core";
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
         return false;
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
         return true;
      case RETRO_ENVIRONMENT_SET_GEOMETRY:
         if (data) {
            const struct retro_game_geometry *g = (const struct retro_game_geometry *)data;
            plog("ENV_GEOMETRY base=%ux%u max=%ux%u aspect=%.3f",
                 g->base_width, g->base_height, g->max_width, g->max_height,
                 g->aspect_ratio);
         }
         return true;
      case RETRO_ENVIRONMENT_SET_SYSTEM_AV_INFO:
         if (data) {
            const struct retro_system_av_info *av = (const struct retro_system_av_info *)data;
            plog("ENV_SYSTEM_AV_INFO base=%ux%u max=%ux%u fps=%.2f rate=%.2f",
                 av->geometry.base_width, av->geometry.base_height,
                 av->geometry.max_width, av->geometry.max_height,
                 av->timing.fps, av->timing.sample_rate);
         }
         return true;
      case RETRO_ENVIRONMENT_SET_MESSAGE:
      case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO:
      case RETRO_ENVIRONMENT_GET_AUDIO_VIDEO_ENABLE:
         if (data) *(unsigned *)data = 3;
         return true;
      case RETRO_ENVIRONMENT_GET_TARGET_REFRESH_RATE:
         if (data) *(float *)data = 60.0f;
         return true;
      case RETRO_ENVIRONMENT_SHUTDOWN:
         plog("ENV_SHUTDOWN frame=%u", frame_no);
         return true;
      default:
         return false;
   }
}

static void *sym(void *h, const char *n, int required)
{
   void *p = dlsym(h, n);
   if (!p && required) {
      fprintf(stderr, "missing symbol %s\n", n);
      plog("ERROR missing_symbol=%s", n);
      exit(3);
   }
   return p;
}

static void write_wav_header(FILE *f, unsigned long long frames)
{
   uint32_t data_len = (uint32_t)(frames * 4);
   uint32_t riff_len = 36 + data_len;
   uint32_t fmt_len = 16, rate = 44100, byte_rate = 44100 * 4;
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

static unsigned long long hash_bytes(const uint8_t *p, size_t n)
{
   uint64_t h = 1469598103934665603ULL;
   size_t i;
   for (i = 0; i < n; ++i) { h ^= p[i]; h *= 1099511628211ULL; }
   return (unsigned long long)h;
}

int main(int argc, char **argv)
{
   const char *core_path = NULL, *content_path = NULL;
   int i;
   unsigned long long api_ver;
   struct retro_game_info game;
   unsigned char *state_buf = NULL;
   size_t state_size = 0, state_size2;
   const char *e;
   for (i = 1; i < argc; ++i) {
      if (!strcmp(argv[i], "--core") && i + 1 < argc) core_path = argv[++i];
      else if (!strcmp(argv[i], "--content") && i + 1 < argc) content_path = argv[++i];
      else if (!strcmp(argv[i], "--log") && i + 1 < argc) log_path_arg = argv[++i];
   }
   if (!core_path || !content_path) {
      fprintf(stderr, "usage: %s --core SO --content FILE [--log FILE]\n", argv[0]);
      return 2;
   }
   logf = fopen(log_path_arg ? log_path_arg : "m8_frontend.log", "a");
   e = getenv("M8_FRAMES"); if (e && atoi(e) > 0) target_frames = (unsigned)atoi(e);
   e = getenv("M8_FF_SUPPORTED"); if (e) ff_supported = atoi(e);
   e = getenv("M8_STATE_TEST"); if (e) state_test = atoi(e);
   e = getenv("M8_REENV_FRAME"); if (e) reenv_frame = atoi(e);
   e = getenv("M8_SAVE_DIR"); if (e) snprintf(save_dir, sizeof(save_dir), "%s", e);
   e = getenv("M8_SYSTEM_DIR"); if (e) snprintf(sys_dir, sizeof(sys_dir), "%s", e);
   e = getenv("M8_CORE_ASSETS_DIR"); if (e) snprintf(core_dir, sizeof(core_dir), "%s", e);
   e = getenv("M8_STATE_FILE"); if (e) snprintf(state_path, sizeof(state_path), "%s", e);
   e = getenv("M8_WAV_FILE"); if (e) { snprintf(wav_path, sizeof(wav_path), "%s", e); write_wav = 1; }
   e = getenv("M8_INPUT_SCRIPT"); if (e) snprintf(input_script, sizeof(input_script), "%s", e);
   e = getenv("M9_DUMP_PPM"); if (e) snprintf(dump_path, sizeof(dump_path), "%s", e);
   if (input_script[0]) {
      FILE *sf = fopen(input_script, "r");
      if (sf) {
         while (key_range_count < 64 && fscanf(sf, "%d %d %d",
                  &key_ranges[key_range_count][0],
                  &key_ranges[key_range_count][1],
                  &key_ranges[key_range_count][2]) == 3)
            key_range_count++;
         fclose(sf);
         plog("INPUT_SCRIPT entries=%d", key_range_count);
      }
   }
   plog("FRONTEND_START core=%s content=%s frames=%u ff_supported=%d state_test=%d",
        core_path, content_path, target_frames, ff_supported, state_test);
   api.handle = dlopen(core_path, RTLD_NOW);
   if (!api.handle) {
      plog("ERROR dlopen_failed=%s", dlerror());
      fprintf(stderr, "dlopen failed: %s\n", dlerror());
      return 4;
   }
   api.set_environment = (void (*)(retro_environment_t))sym(api.handle, "retro_set_environment", 1);
   api.set_video_refresh = (void (*)(retro_video_refresh_t))sym(api.handle, "retro_set_video_refresh", 1);
   api.set_audio_sample = (void (*)(retro_audio_sample_t))sym(api.handle, "retro_set_audio_sample", 0);
   api.set_audio_sample_batch = (void (*)(retro_audio_sample_batch_t))sym(api.handle, "retro_set_audio_sample_batch", 1);
   api.set_input_poll = (void (*)(retro_input_poll_t))sym(api.handle, "retro_set_input_poll", 1);
   api.set_input_state = (void (*)(retro_input_state_t))sym(api.handle, "retro_set_input_state", 1);
   api.init = (void (*)(void))sym(api.handle, "retro_init", 1);
   api.deinit = (void (*)(void))sym(api.handle, "retro_deinit", 1);
   api.api_version = (unsigned (*)(void))sym(api.handle, "retro_api_version", 1);
   api.get_system_info = (void (*)(struct retro_system_info *))sym(api.handle, "retro_get_system_info", 1);
   api.get_system_av_info = (void (*)(struct retro_system_av_info *))sym(api.handle, "retro_get_system_av_info", 1);
   api.set_controller_port_device = (void (*)(unsigned, unsigned))sym(api.handle, "retro_set_controller_port_device", 0);
   api.reset = (void (*)(void))sym(api.handle, "retro_reset", 1);
   api.run = (void (*)(void))sym(api.handle, "retro_run", 1);
   api.load_game = (bool (*)(const struct retro_game_info *))sym(api.handle, "retro_load_game", 1);
   api.unload_game = (void (*)(void))sym(api.handle, "retro_unload_game", 1);
   api.load_game_special = (bool (*)(unsigned, const struct retro_game_info *, size_t))sym(api.handle, "retro_load_game_special", 0);
   api.serialize_size = (size_t (*)(void))sym(api.handle, "retro_serialize_size", 1);
   api.serialize = (bool (*)(void *, size_t))sym(api.handle, "retro_serialize", 1);
   api.unserialize = (bool (*)(const void *, size_t))sym(api.handle, "retro_unserialize", 1);
   api.cheat_reset = (void (*)(void))sym(api.handle, "retro_cheat_reset", 0);
   api.cheat_set = (void (*)(unsigned, bool, const char *))sym(api.handle, "retro_cheat_set", 0);
   api.get_memory_data = (void *(*)(unsigned))sym(api.handle, "retro_get_memory_data", 0);
   api.get_memory_size = (size_t (*)(unsigned))sym(api.handle, "retro_get_memory_size", 0);
   api.set_environment(h_env);
   api.set_video_refresh(h_video);
   api.set_audio_sample_batch(h_audio_batch);
   api.set_input_poll(h_poll);
   api.set_input_state(h_input);
   if (api.set_audio_sample) api.set_audio_sample(h_audio_sample);
   api.init();
   api_ver = api.api_version();
   {
      struct retro_system_av_info av;
      struct retro_system_info si;
      memset(&av, 0, sizeof(av)); memset(&si, 0, sizeof(si));
      api.get_system_av_info(&av);
      api.get_system_info(&si);
      plog("INIT api=%llu name=%s version=%s av=%ux%u fps=%.2f rate=%.2f",
           api_ver, si.library_name ? si.library_name : "", si.library_version ? si.library_version : "",
           av.geometry.base_width, av.geometry.base_height, av.timing.fps, av.timing.sample_rate);
   }
   if (write_wav) {
      wavf = fopen(wav_path, "w+b");
      if (wavf) { uint8_t hdr[44]; memset(hdr, 0, sizeof(hdr)); fwrite(hdr, 1, 44, wavf); }
   }
   memset(&game, 0, sizeof(game));
   game.path = content_path;
   if (!api.load_game(&game)) {
      plog("ERROR load_game_failed");
      fprintf(stderr, "load_game failed\n");
      return 5;
   }
   plog("LOADED");
   if (state_test) {
      state_size = api.serialize_size();
      plog("STATE_SIZE %u", (unsigned)state_size);
      state_buf = (unsigned char *)malloc(state_size ? state_size : 1);
      if (!state_buf) return 6;
      /* run initial frames to establish state */
      for (i = 0; i < (int)target_frames / 3; ++i) { frame_no++; api.run(); }
      {
         double t0 = now_ms();
         bool ok = api.serialize(state_buf, state_size);
         double t1 = now_ms();
         unsigned long long sh = hash_bytes(state_buf, state_size);
         plog("STATE_SAVE ok=%d size=%u ms=%.2f hash=%llu frame_hash=%llu",
              ok ? 1 : 0, (unsigned)state_size, t1 - t0, sh, frame_hash);
         if (state_path[0]) {
            FILE *sf = fopen(state_path, "wb");
            if (sf) { fwrite(state_buf, 1, state_size, sf); fclose(sf);
               plog("STATE_FILE %s size=%u", state_path, (unsigned)state_size);
            } else plog("STATE_FILE_ERROR %s", state_path);
         }
      }
      for (i = 0; i < (int)target_frames / 3; ++i) { frame_no++; api.run(); }
      plog("STATE_AFTER_CHANGE frame_hash=%llu", frame_hash);
      {
         size_t n = state_size;
         unsigned char *buf2 = state_buf;
         if (state_path[0]) {
            FILE *sf = fopen(state_path, "rb");
            if (sf) { n = fread(state_buf, 1, state_size, sf); fclose(sf); }
         }
         {
            double t0 = now_ms();
            bool ok = api.unserialize(buf2, n);
            double t1 = now_ms();
            plog("STATE_LOAD ok=%d size=%u ms=%.2f", ok ? 1 : 0, (unsigned)n, t1 - t0);
         }
      }
      for (i = 0; i < 2; ++i) { frame_no++; api.run(); }
      plog("STATE_RESTORED_FRAME frame_hash=%llu", frame_hash);
      /* second save/restore cycle */
      {
         bool ok = api.serialize(state_buf, state_size);
         unsigned long long sh = hash_bytes(state_buf, state_size);
         (void)ok;
         plog("STATE_SAVE_2 size=%u hash=%llu", (unsigned)state_size, sh);
         frame_no++; api.run();
         {
            bool ok2 = api.unserialize(state_buf, state_size);
            frame_no++; api.run();
            plog("STATE_LOAD_2 ok=%d frame_hash=%llu", ok2 ? 1 : 0, frame_hash);
         }
         state_size2 = api.serialize_size();
         plog("STATE_SIZE_2 %u", (unsigned)state_size2);
      }
   } else {
      unsigned i;
      for (i = 0; i < target_frames; ++i) {
         frame_no++;
         api.run();
         if (reenv_frame && !reenv_done && (int)frame_no == reenv_frame) {
            plog("REENV before_frame=%u ff_calls=%llu", frame_no, ff_calls);
            api.set_environment(h_env);
            reenv_done = 1;
            plog("REENV after_call ff_calls=%llu", ff_calls);
         }
      }
   }
   plog("RUN_END frames=%u ff_calls=%llu frame_hash=%llu audio_nonzero=%lld audio_frames=%llu video_frames=%llu video_first=%ux%u pitch=%u input_hits=%llu",
        frame_no, ff_calls, frame_hash, audio_nonzero, audio_frames_total,
        video_frames, video_first_w, video_first_h, video_first_pitch, input_hits);
   if (wavf) { write_wav_header(wavf, wav_frames); fclose(wavf);
      plog("WAV_FILE %s frames=%llu", wav_path, wav_frames); }
   api.unload_game();
   api.deinit();
   dlclose(api.handle);
   plog("FRONTEND_DONE");
   if (dump_path[0] && last_fb) {
      FILE *pf = fopen(dump_path, "wb");
      if (pf) {
         unsigned y, x;
         fprintf(pf, "P6\n%u %u\n255\n", last_w, last_h);
         for (y = 0; y < last_h; ++y) {
            const unsigned char *row = last_fb + (size_t)y * last_pitch;
            for (x = 0; x < last_w; ++x) {
               unsigned v = (unsigned)row[x*2] | ((unsigned)row[x*2+1] << 8);
               unsigned r = ((v >> 11) & 0x1f) * 255 / 31;
               unsigned g = ((v >> 5) & 0x3f) * 255 / 63;
               unsigned b = (v & 0x1f) * 255 / 31;
               unsigned char rgb[3] = { (unsigned char)r, (unsigned char)g, (unsigned char)b };
               fwrite(rgb, 1, 3, pf);
            }
         }
         fclose(pf);
         plog("DUMP_PPM path=%s %ux%u", dump_path, last_w, last_h);
      } else plog("DUMP_PPM_ERROR %s", dump_path);
   }
   free(last_fb);
   if (logf) fclose(logf);
   free(state_buf);
   return 0;
}
