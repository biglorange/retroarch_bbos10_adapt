/*
 * midi_player.h - small SMF (Standard MIDI File) player with a simple
 * oscillator/ADSR synthesizer.
 *
 * This is a C port of vmrp/wasm/dist/midi.js, which in turn is based on
 * https://github.com/chenx/MidiPlayer by Xin Chen (BSD-3-Clause).
 * See LICENSE and README.md for attribution and the list of changes.
 *
 * The module is deliberately independent of the libretro frontend and of
 * VMRP: it only needs a block of SMF bytes and produces interleaved stereo
 * s16 samples.  The caller owns the output buffer.
 */
#ifndef MIDI_PLAYER_H
#define MIDI_PLAYER_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define MJ_MAX_VOICES 32

typedef struct {
    uint32_t sample_rate;   /* output rate, e.g. 44100 */
    uint32_t max_voices;    /* 1..MJ_MAX_VOICES, 0 = default */
    float    gain;          /* master gain, 0.0 = default (0.35) */
} mj_config;

typedef struct mj_player mj_player;

/* Create/destroy.  Returns NULL on allocation failure. */
mj_player *mj_create(const mj_config *cfg);
void       mj_destroy(mj_player *p);

/*
 * Parse an SMF image.  Accepts format 0 and 1.  Returns 0 on success, a
 * negative value on error (mj_error() then holds a human-readable message).
 * Any previous song is replaced.
 */
int  mj_load(mj_player *p, const void *data, size_t len);

/* Start playback from the beginning.  loop != 0 repeats at end of score. */
void mj_start(mj_player *p, int loop);
void mj_stop(mj_player *p);

/* Stop and release the currently loaded song, keeping the player instance
 * for reuse.  Safe to call on a player with no song. */
void mj_unload(mj_player *p);

/* Resume playback from the current position (does not reset). */
void mj_resume(mj_player *p);

/* Non-zero while a song is loaded and playback has not run past the end. */
int  mj_playing(const mj_player *p);

/* Non-zero while any voice is still producing sound (release tails). */
int  mj_active(const mj_player *p);

/*
 * Render `frames` interleaved stereo s16 frames.  Always writes exactly
 * frames*2 samples; after the score ends (and no loop) the rest is silence
 * unless voices are still in their release phase.
 */
void mj_render(mj_player *p, int16_t *out, size_t frames);

/* Score length in samples (time of the last event, release tails excluded). */
int64_t mj_score_samples(const mj_player *p);
double  mj_score_ms(const mj_player *p);

/* Parsed song information, for diagnostics. */
typedef struct {
    int      format;
    int      tracks;
    uint32_t division;
    size_t   events;
    size_t   note_on;
    size_t   note_off;
    size_t   programs;
    size_t   controllers;
    size_t   tempo_changes;
    int64_t  score_samples;
} mj_info;

void mj_get_info(const mj_player *p, mj_info *out);

/* Last error, or NULL. */
const char *mj_error(const mj_player *p);

#ifdef __cplusplus
}
#endif

#endif /* MIDI_PLAYER_H */
