/*
 * midi_render - host-side validation tool for the midi_player module.
 *
 * Reads a Standard MIDI File and writes 44100 Hz, 16-bit, stereo PCM WAV.
 * This tool is intentionally independent of VMRP/libretro; it exists to
 * validate parsing, timing, pitch and mixing before the synth is wired into
 * the emulator core.
 */
#include "midi_player.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void usage(const char *argv0)
{
    fprintf(stderr,
            "usage: %s [options] input.mid output.wav\n"
            "  --rate HZ      sample rate (default 44100)\n"
            "  --gain G       master gain (default 0.35)\n"
            "  --tail SEC     max release tail after score (default 0.50)\n"
            "  --exact        stop exactly at the end of the score\n"
            "  --loop         render two passes (seam check)\n",
            argv0);
}

static uint8_t *read_file(const char *path, size_t *out_len)
{
    FILE *f = fopen(path, "rb");
    if (!f) {
        perror(path);
        return NULL;
    }
    if (fseek(f, 0, SEEK_END) != 0) {
        fclose(f);
        return NULL;
    }
    long n = ftell(f);
    if (n < 0) {
        fclose(f);
        return NULL;
    }
    if (fseek(f, 0, SEEK_SET) != 0) {
        fclose(f);
        return NULL;
    }
    uint8_t *buf = (uint8_t *)malloc((size_t)n ? (size_t)n : 1);
    if (!buf) {
        fclose(f);
        return NULL;
    }
    size_t got = fread(buf, 1, (size_t)n, f);
    fclose(f);
    if (got != (size_t)n) {
        free(buf);
        return NULL;
    }
    *out_len = (size_t)n;
    return buf;
}

static void put_u16le(uint8_t *p, uint16_t v)
{
    p[0] = (uint8_t)(v & 0xff);
    p[1] = (uint8_t)((v >> 8) & 0xff);
}

static void put_u32le(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)(v & 0xff);
    p[1] = (uint8_t)((v >> 8) & 0xff);
    p[2] = (uint8_t)((v >> 16) & 0xff);
    p[3] = (uint8_t)((v >> 24) & 0xff);
}

static int write_wav(const char *path, const int16_t *pcm, uint32_t frames,
                     uint32_t rate)
{
    FILE *f = fopen(path, "wb");
    if (!f) {
        perror(path);
        return -1;
    }

    uint32_t data_bytes = frames * 2u * 2u;
    uint8_t hdr[44];
    memcpy(hdr + 0, "RIFF", 4);
    put_u32le(hdr + 4, 36u + data_bytes);
    memcpy(hdr + 8, "WAVE", 4);
    memcpy(hdr + 12, "fmt ", 4);
    put_u32le(hdr + 16, 16);
    put_u16le(hdr + 20, 1);            /* PCM */
    put_u16le(hdr + 22, 2);            /* stereo */
    put_u32le(hdr + 24, rate);
    put_u32le(hdr + 28, rate * 2u * 2u);
    put_u16le(hdr + 32, 4);            /* block align */
    put_u16le(hdr + 34, 16);           /* bits */
    memcpy(hdr + 36, "data", 4);
    put_u32le(hdr + 40, data_bytes);

    int ok = fwrite(hdr, 1, sizeof(hdr), f) == sizeof(hdr);
    if (ok && frames)
        ok = fwrite(pcm, 2 * sizeof(int16_t), frames, f) == frames;
    if (fclose(f) != 0)
        ok = 0;
    return ok ? 0 : -1;
}

int main(int argc, char **argv)
{
    const char *in_path = NULL;
    const char *out_path = NULL;
    uint32_t rate = 44100;
    double gain = 0.35;
    double tail_s = 0.50;
    int exact = 0;
    int loop = 0;

    for (int i = 1; i < argc; ++i) {
        if (!strcmp(argv[i], "--rate") && i + 1 < argc) {
            rate = (uint32_t)strtoul(argv[++i], NULL, 10);
        } else if (!strcmp(argv[i], "--gain") && i + 1 < argc) {
            gain = strtod(argv[++i], NULL);
        } else if (!strcmp(argv[i], "--tail") && i + 1 < argc) {
            tail_s = strtod(argv[++i], NULL);
        } else if (!strcmp(argv[i], "--exact")) {
            exact = 1;
        } else if (!strcmp(argv[i], "--loop")) {
            loop = 1;
        } else if (!strcmp(argv[i], "--help") || !strcmp(argv[i], "-h")) {
            usage(argv[0]);
            return 0;
        } else if (!in_path) {
            in_path = argv[i];
        } else if (!out_path) {
            out_path = argv[i];
        } else {
            usage(argv[0]);
            return 2;
        }
    }

    if (!in_path || !out_path) {
        usage(argv[0]);
        return 2;
    }
    if (rate < 8000 || rate > 192000) {
        fprintf(stderr, "invalid sample rate %u\n", rate);
        return 2;
    }

    size_t midi_len = 0;
    uint8_t *midi = read_file(in_path, &midi_len);
    if (!midi)
        return 1;

    mj_config cfg;
    cfg.sample_rate = rate;
    cfg.max_voices = 0;
    cfg.gain = (float)gain;

    mj_player *p = mj_create(&cfg);
    if (!p) {
        fprintf(stderr, "out of memory\n");
        free(midi);
        return 1;
    }

    if (mj_load(p, midi, midi_len) != 0) {
        fprintf(stderr, "%s: %s\n", in_path,
                mj_error(p) ? mj_error(p) : "parse failed");
        mj_destroy(p);
        free(midi);
        return 1;
    }

    mj_info info;
    mj_get_info(p, &info);
    printf("%s\n", in_path);
    printf("  format=%d tracks=%d division=%u\n",
           info.format, info.tracks, info.division);
    printf("  events=%zu note_on=%zu note_off=%zu programs=%zu cc=%zu tempo=%zu\n",
           info.events, info.note_on, info.note_off, info.programs,
           info.controllers, info.tempo_changes);
    printf("  score: %.3f s (%lld samples)\n",
           mj_score_ms(p) / 1000.0, (long long)info.score_samples);

    int64_t score = mj_score_samples(p);
    int64_t tail_frames = (int64_t)llround(tail_s * (double)rate);
    if (tail_frames < 0)
        tail_frames = 0;
    int64_t cap = score + (exact ? 0 : tail_frames);
    if (loop)
        cap += score;
    if (cap <= 0)
        cap = 1;

    int16_t *pcm = (int16_t *)calloc((size_t)cap * 2u, sizeof(int16_t));
    if (!pcm) {
        fprintf(stderr, "out of memory (%lld frames)\n", (long long)cap);
        mj_destroy(p);
        free(midi);
        return 1;
    }

    mj_start(p, loop);

    int64_t done = 0;
    const size_t block = 1024;
    while (done < cap) {
        size_t n = block;
        if ((int64_t)n > cap - done)
            n = (size_t)(cap - done);
        if (exact && !loop && done < score && (int64_t)n > score - done)
            n = (size_t)(score - done);
        mj_render(p, pcm + done * 2, n);
        done += (int64_t)n;

        if (!loop && done >= score && !mj_active(p))
            break;
        if (exact && !loop && done >= score)
            break;
    }

    /* Trim trailing all-zero frames when not running exactly to the score:
     * release tails are kept, but the unused remainder of the cap is not. */
    if (!loop && !exact) {
        while (done > score) {
            int16_t l = pcm[(done - 1) * 2 + 0];
            int16_t r = pcm[(done - 1) * 2 + 1];
            if (l != 0 || r != 0)
                break;
            --done;
        }
    }

    double peak = 0.0;
    double sumsq = 0.0;
    int32_t max_delta = 0;
    int16_t prev_l = 0, prev_r = 0;
    for (int64_t i = 0; i < done; ++i) {
        int32_t l = pcm[i * 2 + 0];
        int32_t r = pcm[i * 2 + 1];
        double a = fabs((double)l);
        if (a > peak)
            peak = a;
        a = fabs((double)r);
        if (a > peak)
            peak = a;
        sumsq += (double)l * (double)l + (double)r * (double)r;

        int32_t dl = l - prev_l;
        int32_t dr = r - prev_r;
        if (dl < 0)
            dl = -dl;
        if (dr < 0)
            dr = -dr;
        if (dl > max_delta)
            max_delta = dl;
        if (dr > max_delta)
            max_delta = dr;
        prev_l = (int16_t)l;
        prev_r = (int16_t)r;
    }
    double rms = done > 0 ? sqrt(sumsq / ((double)done * 2.0)) : 0.0;

    printf("  rendered: %.3f s (%lld frames)\n",
           (double)done / (double)rate, (long long)done);
    printf("  peak=%.4f (%.0f/32767) rms=%.1f max_delta=%d\n",
           peak / 32767.0, peak, rms, (int)max_delta);
    if (done < score / 2) {
        fprintf(stderr, "warning: render is much shorter than the score\n");
    }
    if (peak < 32.0) {
        fprintf(stderr, "warning: output looks silent\n");
    }

    if (write_wav(out_path, pcm, (uint32_t)done, rate) != 0) {
        fprintf(stderr, "failed to write %s\n", out_path);
        free(pcm);
        mj_destroy(p);
        free(midi);
        return 1;
    }
    printf("  wrote %s\n", out_path);

    free(pcm);
    mj_destroy(p);
    free(midi);
    return 0;
}
