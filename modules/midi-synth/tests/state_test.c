/*
 * state_test.c - state-transition checks for the standalone MIDI player.
 *
 * Covers the requirements for the VMRP integration:
 *   - load/start/stop, immediate silence on stop
 *   - loop and natural end
 *   - replacing a song while one is playing
 *   - parse failure cleans up and the player remains reusable
 *   - unload releases the song and the instance can be reused
 */
#include "midi_player.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int failures;

static void check(int cond, const char *msg)
{
    if (cond) {
        printf("ok: %s\n", msg);
    } else {
        printf("FAIL: %s\n", msg);
        failures++;
    }
}

static unsigned char *read_file(const char *path, size_t *len)
{
    FILE *f = fopen(path, "rb");
    if (!f) {
        perror(path);
        return NULL;
    }
    fseek(f, 0, SEEK_END);
    long n = ftell(f);
    fseek(f, 0, SEEK_SET);
    unsigned char *buf = malloc((size_t)n);
    if (buf && fread(buf, 1, (size_t)n, f) != (size_t)n) {
        free(buf);
        buf = NULL;
    }
    fclose(f);
    *len = (size_t)n;
    return buf;
}

/* Render in chunks and return the peak sample.  If require_silence is set,
 * also fail when any non-zero sample is produced. */
static int render_peak(mj_player *p, int64_t frames, int require_silence,
                       const char *label)
{
    enum { CHUNK = 4096 };
    int16_t buf[CHUNK * 2];
    int peak = 0;
    int64_t left = frames;
    while (left > 0) {
        size_t n = left > CHUNK ? CHUNK : (size_t)left;
        mj_render(p, buf, n);
        for (size_t i = 0; i < n * 2; ++i) {
            int v = buf[i] < 0 ? -buf[i] : buf[i];
            if (v > peak)
                peak = v;
        }
        left -= (int64_t)n;
    }
    if (require_silence && peak != 0) {
        printf("FAIL: %s produced non-silence (peak %d)\n", label, peak);
        failures++;
    }
    return peak;
}

int main(int argc, char **argv)
{
    if (argc < 3) {
        fprintf(stderr, "usage: %s song1.mid song2.mid\n", argv[0]);
        return 2;
    }

    size_t len1 = 0, len2 = 0;
    unsigned char *midi1 = read_file(argv[1], &len1);
    unsigned char *midi2 = read_file(argv[2], &len2);
    if (!midi1 || !midi2) {
        free(midi1);
        free(midi2);
        return 2;
    }

    mj_config cfg;
    cfg.sample_rate = 44100;
    cfg.max_voices = 0;
    cfg.gain = 0.35f;
    mj_player *p = mj_create(&cfg);
    if (!p) {
        free(midi1);
        free(midi2);
        return 2;
    }

    check(mj_load(p, midi1, len1) == 0, "load song 1");
    int64_t score1 = mj_score_samples(p);
    check(score1 > 44100, "song 1 has a non-trivial score");

    mj_start(p, 1);
    check(mj_playing(p), "loop start reports playing");
    int peak = render_peak(p, 44100, 0, "song 1 first second");
    check(peak > 0, "song 1 produces sound");

    /* Two full loops plus a margin must keep playing. */
    render_peak(p, score1 * 2 + 44100, 0, "song 1 loops");
    check(mj_playing(p), "loop keeps playing past the score");

    /* STOP must be immediate: no release tail may survive. */
    mj_stop(p);
    check(!mj_playing(p), "stop clears playing");
    check(!mj_active(p), "stop clears all voices");
    render_peak(p, 4410, 1, "after stop");

    /* Natural end: render past the score, then past any release tail. */
    mj_start(p, 0);
    render_peak(p, score1 + 44100, 0, "song 1 natural end");
    check(!mj_playing(p), "non-looping song stops at the score");
    check(!mj_active(p), "release tails have finished");
    render_peak(p, 4410, 1, "after natural end");

    /* Replacing a playing song must stop the old one and reset state. */
    mj_start(p, 1);
    render_peak(p, 44100, 0, "song 1 before replacement");
    check(mj_load(p, midi2, len2) == 0, "replace with song 2");
    check(!mj_playing(p), "replacement stops playback");
    check(!mj_active(p), "replacement kills old voices");
    int64_t score2 = mj_score_samples(p);
    check(score2 > score1, "song 2 has its own score length");

    mj_start(p, 0);
    peak = render_peak(p, 44100, 0, "song 2 first second");
    check(peak > 0, "song 2 produces sound");

    /* A bad image must fail, clean up, and leave the player reusable. */
    {
        static const unsigned char junk[32] = "not a midi file at all";
        check(mj_load(p, junk, sizeof(junk)) < 0, "bad MIDI is rejected");
        check(!mj_playing(p), "failed load is not playing");
        check(!mj_active(p), "failed load has no voices");
        check(mj_error(p) != NULL, "failed load records an error");
        check(mj_load(p, midi1, len1) == 0, "player recovers after a bad load");
        mj_start(p, 0);
        peak = render_peak(p, 44100, 0, "recovered song");
        check(peak > 0, "recovered song produces sound");
    }

    /* Unload releases the song and the instance stays usable. */
    mj_unload(p);
    check(!mj_playing(p), "unload stops playback");
    check(!mj_active(p), "unload clears voices");
    check(mj_score_samples(p) == 0, "unload clears the score");
    check(mj_load(p, midi2, len2) == 0, "load after unload");

    mj_stop(p);
    mj_destroy(p);
    free(midi1);
    free(midi2);

    printf("RESULT: %s\n", failures ? "FAIL" : "PASS");
    return failures ? 1 : 0;
}
