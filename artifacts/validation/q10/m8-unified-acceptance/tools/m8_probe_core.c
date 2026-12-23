#include <stdint.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <math.h>
#include "libretro.h"

static retro_environment_t env_cb;
static retro_video_refresh_t video_cb;
static retro_audio_sample_batch_t audio_batch_cb;
static retro_input_poll_t input_poll_cb;
static retro_input_state_t input_state_cb;
static unsigned target_frames = 600;
static int want_shutdown = 1;
static unsigned frame_no;
static int loaded;
static uint16_t fb[320 * 240];
static int prev_pressed[16];
static int prev_x[16], prev_y[16];
static FILE *evlog;
static double phase;

static void plog(const char *fmt, ...)
{
   va_list ap;
   if (!evlog)
      return;
   va_start(ap, fmt);
   vfprintf(evlog, fmt, ap);
   va_end(ap);
   fputc('\n', evlog);
   fflush(evlog);
}

static void RETRO_CALLCONV probe_keyboard(bool down, unsigned keycode,
      uint32_t character, uint16_t mod)
{
   (void)character; (void)mod;
   plog("KEY frame=%u down=%d code=%u", frame_no, down ? 1 : 0, keycode);
}

static void RETRO_CALLCONV probe_video(const void *data, unsigned width,
      unsigned height, size_t pitch)
{
   (void)data; (void)width; (void)height; (void)pitch;
}

static void RETRO_CALLCONV probe_audio_sample(int16_t left, int16_t right)
{
   (void)left; (void)right;
}

static size_t RETRO_CALLCONV probe_audio_batch(const int16_t *data, size_t frames)
{
   (void)data; (void)frames;
   return frames;
}

static void RETRO_CALLCONV probe_poll(void)
{
}

static bool RETRO_CALLCONV probe_state(unsigned port, unsigned device,
      unsigned index, unsigned id)
{
   (void)port; (void)device; (void)index; (void)id;
   return false;
}

RETRO_API void retro_set_environment(retro_environment_t cb)
{
   env_cb = cb;
   if (cb) {
      bool no_game = false;
      struct retro_keyboard_callback kc;
      kc.callback = probe_keyboard;
      cb(RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME, &no_game);
      cb(RETRO_ENVIRONMENT_SET_KEYBOARD_CALLBACK, &kc);
   }
}

RETRO_API void retro_set_video_refresh(retro_video_refresh_t cb) { video_cb = cb; }
RETRO_API void retro_set_audio_sample(retro_audio_sample_t cb) { (void)cb; }
RETRO_API void retro_set_audio_sample_batch(retro_audio_sample_batch_t cb) { audio_batch_cb = cb; }
RETRO_API void retro_set_input_poll(retro_input_poll_t cb) { input_poll_cb = cb; }
RETRO_API void retro_set_input_state(retro_input_state_t cb) { input_state_cb = cb; }

RETRO_API unsigned retro_api_version(void) { return RETRO_API_VERSION; }

RETRO_API void retro_get_system_info(struct retro_system_info *info)
{
   memset(info, 0, sizeof(*info));
   info->library_name = "M8Probe";
   info->library_version = "1.0";
   info->valid_extensions = "bin";
   info->need_fullpath = true;
   info->block_extract = false;
}

RETRO_API void retro_get_system_av_info(struct retro_system_av_info *info)
{
   memset(info, 0, sizeof(*info));
   info->geometry.base_width = 320;
   info->geometry.base_height = 240;
   info->geometry.max_width = 320;
   info->geometry.max_height = 240;
   info->geometry.aspect_ratio = 4.0f / 3.0f;
   info->timing.fps = 60.0;
   info->timing.sample_rate = 44100.0;
}

RETRO_API void retro_set_controller_port_device(unsigned port, unsigned device)
{
   (void)port; (void)device;
}

RETRO_API void retro_init(void)
{
   const char *p;
   int i;
   p = getenv("M8_PROBE_LOG");
   evlog = fopen(p ? p : "m8_core_events.log", "a");
   p = getenv("M8_PROBE_FRAMES");
   if (p && atoi(p) > 0)
      target_frames = (unsigned)atoi(p);
   p = getenv("M8_PROBE_SHUTDOWN");
   if (p)
      want_shutdown = atoi(p);
   for (i = 0; i < 16; ++i) {
      prev_pressed[i] = 0;
      prev_x[i] = prev_y[i] = -32768;
   }
   frame_no = 0;
   loaded = 0;
   phase = 0.0;
   plog("INIT target_frames=%u shutdown=%d", target_frames, want_shutdown);
}

RETRO_API void retro_deinit(void)
{
   plog("DEINIT frame=%u", frame_no);
   if (evlog) { fclose(evlog); evlog = NULL; }
}

RETRO_API bool retro_load_game(const struct retro_game_info *info)
{
   plog("LOAD_GAME path=%s", info && info->path ? info->path : "(null)");
   loaded = 1;
   frame_no = 0;
   return true;
}

RETRO_API void retro_unload_game(void)
{
   plog("UNLOAD_GAME frame=%u", frame_no);
   loaded = 0;
}

RETRO_API void retro_reset(void) { plog("RESET"); }
RETRO_API unsigned retro_get_region(void) { return RETRO_REGION_NTSC; }
RETRO_API void retro_run(void)
{
   unsigned i;
   int16_t audio[735 * 2];
   if (!loaded)
      return;
   frame_no++;
   if (input_poll_cb)
      input_poll_cb();
   for (i = 0; i < 16; ++i) {
      unsigned id = 0;
      int x = input_state_cb ? input_state_cb(0, RETRO_DEVICE_POINTER, i, RETRO_DEVICE_ID_POINTER_X) : 0;
      int y = input_state_cb ? input_state_cb(0, RETRO_DEVICE_POINTER, i, RETRO_DEVICE_ID_POINTER_Y) : 0;
      int pr = input_state_cb ? input_state_cb(0, RETRO_DEVICE_POINTER, i, RETRO_DEVICE_ID_POINTER_PRESSED) : 0;
      if (pr != prev_pressed[i] || x != prev_x[i] || y != prev_y[i]) {
         plog("PTR frame=%u idx=%u pressed=%d x=%d y=%d", frame_no, i, pr, x, y);
         prev_pressed[i] = pr;
         prev_x[i] = x;
         prev_y[i] = y;
      }
      (void)id;
   }
   /* Fill a deterministic changing RGB565 frame. */
   for (i = 0; i < 320u * 240u; ++i) {
      unsigned v = (unsigned)(i + frame_no * 17u);
      fb[i] = (uint16_t)(((v & 0x1f) << 11) | ((v & 0x3f) << 5) | (v & 0x1f));
   }
   if (video_cb)
      video_cb(fb, 320, 240, 320 * sizeof(uint16_t));
   for (i = 0; i < 735; ++i) {
      int16_t s = (int16_t)(sin(phase) * 8000.0);
      phase += 2.0 * 3.14159265358979323846 * 440.0 / 44100.0;
      if (phase > 2.0 * 3.14159265358979323846)
         phase -= 2.0 * 3.14159265358979323846;
      audio[i * 2] = s;
      audio[i * 2 + 1] = s;
   }
   if (audio_batch_cb)
      audio_batch_cb(audio, 735);
   if (target_frames && frame_no >= target_frames) {
      plog("TARGET frame=%u", frame_no);
      if (want_shutdown && env_cb)
         env_cb(RETRO_ENVIRONMENT_SHUTDOWN, NULL);
      target_frames = 0;
   }
}

RETRO_API size_t retro_serialize_size(void) { return 0; }
RETRO_API bool retro_serialize(void *data, size_t size) { (void)data; (void)size; return false; }
RETRO_API bool retro_unserialize(const void *data, size_t size) { (void)data; (void)size; return false; }
RETRO_API void retro_cheat_reset(void) {}
RETRO_API void retro_cheat_set(unsigned index, bool enabled, const char *code)
{ (void)index; (void)enabled; (void)code; }
RETRO_API bool retro_load_game_special(unsigned game_type,
      const struct retro_game_info *info, size_t num_info)
{ (void)game_type; (void)info; (void)num_info; return false; }
RETRO_API void *retro_get_memory_data(unsigned id) { (void)id; return NULL; }
RETRO_API size_t retro_get_memory_size(unsigned id) { (void)id; return 0; }
