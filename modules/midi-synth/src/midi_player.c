/*
 * midi_player.c - small SMF player + oscillator/ADSR synthesizer.
 *
 * C port of vmrp/wasm/dist/midi.js (itself based on
 * https://github.com/chenx/MidiPlayer by Xin Chen, BSD-3-Clause).
 *
 * Behaviour kept from the reference:
 *   - SMF format 0/1, multi-track merged by absolute tick
 *   - running status, note on/off, program change, tempo
 *   - sine/square oscillators with ADSR envelopes
 *   - loop and stop
 *
 * Changes for this port:
 *   - events are parsed once into a merged array and sample times are
 *     precomputed from the tempo map (the JS player did this per event)
 *   - CC7 (channel volume) and CC10 (pan) are honoured
 *   - program numbers select one of a few simple timbre presets instead of
 *     only the piano/string pair in the reference
 *   - s16 stereo output with soft clipping, bounds-checked parser
 *
 * This file is independent of libretro and VMRP.
 */
#include "midi_player.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MJ_PI 3.14159265358979323846

enum {
    EV_NOTE_ON = 0,
    EV_NOTE_OFF,
    EV_PROGRAM,
    EV_CC,
    EV_TEMPO
};

typedef struct {
    uint32_t tick;     /* absolute tick in the song */
    int64_t  sample;   /* absolute sample position (filled after parsing) */
    uint32_t seq;      /* insertion order, tie-breaker */
    uint16_t track;
    uint8_t  kind;
    uint8_t  ch;
    uint8_t  a;        /* note / program / controller */
    uint8_t  b;        /* velocity / controller value */
    uint32_t tempo;    /* microseconds per quarter note (EV_TEMPO) */
} mj_event;

enum { ST_ATTACK = 0, ST_DECAY, ST_SUSTAIN, ST_RELEASE, ST_DEAD };

typedef struct {
    int      active;
    int      released;
    int      channel;
    int      note;
    int      wave;       /* 0 sine, 1 square, 2 triangle */
    double   phase;      /* 0..1 */
    double   phase_inc;  /* cycles per sample */
    double   base_amp;   /* velocity-scaled amplitude */
    double   env;        /* current envelope value 0..1 */
    int      stage;
    double   stage_t;    /* seconds inside the current stage */
    double   rel_start;  /* envelope at note-off */
    double   a, d, s, r; /* preset ADSR, seconds and sustain level */
    double   pan_l, pan_r;
    uint64_t age;
} mj_voice;

struct mj_player {
    mj_config cfg;

    int      loaded;
    int      playing;
    int      loop;
    int      finished;

    mj_event *events;
    size_t    nevents;
    size_t    evcap;
    uint32_t  seq;

    uint32_t  division;
    uint32_t  score_end_tick;
    int64_t   score_samples;

    size_t    next_event;
    int64_t   pos;

    mj_voice  voices[MJ_MAX_VOICES];
    uint32_t  nvoices;
    uint64_t  age_counter;

    double    chan_gain[16];   /* 0..1, from CC7 */
    double    chan_pan[16];    /* 0..1, from CC10 */
    int       chan_program[16];

    mj_info   info;
    char      err[192];
    char      errbuf[192];
};

/* ------------------------------------------------------------------ */
/* diagnostics                                                        */
/* ------------------------------------------------------------------ */

static void set_error(mj_player *p, const char *msg)
{
    snprintf(p->err, sizeof(p->err), "%s", msg);
}

const char *mj_error(const mj_player *p)
{
    if (!p)
        return "no player";
    if (p->err[0])
        return p->err;
    return NULL;
}

/* ------------------------------------------------------------------ */
/* bounded big-endian reader                                          */
/* ------------------------------------------------------------------ */

typedef struct {
    const uint8_t *data;
    size_t         len;
    size_t         pos;
    int            err;
} mj_rd;

static uint8_t rd8(mj_rd *r)
{
    if (r->pos >= r->len) {
        r->err = 1;
        return 0;
    }
    return r->data[r->pos++];
}

static uint16_t rd16(mj_rd *r)
{
    uint16_t hi = rd8(r);
    uint16_t lo = rd8(r);
    return (uint16_t)((hi << 8) | lo);
}

static uint32_t rd32(mj_rd *r)
{
    uint32_t v = 0;
    for (int i = 0; i < 4; ++i)
        v = (v << 8) | rd8(r);
    return v;
}

/* MIDI variable-length quantity, at most 4 bytes (28 bits). */
static uint32_t rdvar(mj_rd *r)
{
    uint32_t v = 0;
    for (int i = 0; i < 4; ++i) {
        uint8_t c = rd8(r);
        v = (v << 7) | (uint32_t)(c & 0x7f);
        if (!(c & 0x80))
            return v;
    }
    r->err = 1;
    return v;
}

static int rd_skip(mj_rd *r, uint32_t n)
{
    if (n > r->len - r->pos) {
        r->err = 1;
        return -1;
    }
    r->pos += n;
    return 0;
}

/* ------------------------------------------------------------------ */
/* event array                                                        */
/* ------------------------------------------------------------------ */

static mj_event *push_event(mj_player *p)
{
    if (p->nevents == p->evcap) {
        size_t cap = p->evcap ? p->evcap * 2 : 256;
        mj_event *e = (mj_event *)realloc(p->events, cap * sizeof(*e));
        if (!e)
            return NULL;
        p->events = e;
        p->evcap = cap;
    }
    mj_event *e = &p->events[p->nevents++];
    memset(e, 0, sizeof(*e));
    e->seq = p->seq++;
    return e;
}

static int ev_cmp(const void *va, const void *vb)
{
    const mj_event *a = (const mj_event *)va;
    const mj_event *b = (const mj_event *)vb;
    if (a->tick != b->tick)
        return a->tick < b->tick ? -1 : 1;
    if (a->track != b->track)
        return a->track < b->track ? -1 : 1;
    if (a->seq != b->seq)
        return a->seq < b->seq ? -1 : 1;
    return 0;
}

/* ------------------------------------------------------------------ */
/* SMF parsing                                                        */
/* ------------------------------------------------------------------ */

static int parse_track(mj_player *p, mj_rd *r, uint32_t end, int track)
{
    (void)p;
    uint32_t tick = 0;
    uint8_t running = 0;

    while (r->pos < end && !r->err) {
        uint32_t delta = rdvar(r);
        if (r->err)
            return -1;
        tick += delta;
        if (r->pos >= end)
            return -1;

        uint8_t c = r->data[r->pos];
        if (c < 0x80) {
            if (!running)
                return -1;
            c = running;
        } else {
            ++r->pos;
            if (c < 0xf0)
                running = c;
        }

        if (c == 0xff) {
            uint8_t sub = rd8(r);
            uint32_t len = rdvar(r);
            if (r->err)
                return -1;
            if (sub == 0x51 && len == 3) {
                uint32_t tempo = ((uint32_t)rd8(r) << 16) |
                                 ((uint32_t)rd8(r) << 8) |
                                 (uint32_t)rd8(r);
                if (r->err)
                    return -1;
                mj_event *e = push_event(p);
                if (!e)
                    return -1;
                e->tick = tick;
                e->track = (uint16_t)track;
                e->kind = EV_TEMPO;
                e->tempo = tempo;
                p->info.tempo_changes++;
                if (tempo == 0)
                    return -1;
            } else {
                if (rd_skip(r, len) < 0)
                    return -1;
            }
            /* endOfTrack and other meta events do not end parsing early:
             * the chunk length is authoritative, and some writers put
             * padding after endOfTrack. */
        } else if (c == 0xf0 || c == 0xf7) {
            uint32_t len = rdvar(r);
            if (r->err || rd_skip(r, len) < 0)
                return -1;
        } else if (c >= 0xf0) {
            /* System common/realtime messages should not appear in SMF. */
            return -1;
        } else {
            uint8_t hi = (uint8_t)(c & 0xf0);
            uint8_t ch = (uint8_t)(c & 0x0f);

            switch (hi) {
            case 0x80: { /* note off */
                uint8_t note = rd8(r);
                uint8_t vel = rd8(r);
                if (r->err)
                    return -1;
                mj_event *e = push_event(p);
                if (!e)
                    return -1;
                e->tick = tick;
                e->track = (uint16_t)track;
                e->kind = EV_NOTE_OFF;
                e->ch = ch;
                e->a = note;
                e->b = vel;
                p->info.note_off++;
                break;
            }
            case 0x90: { /* note on (velocity 0 == note off) */
                uint8_t note = rd8(r);
                uint8_t vel = rd8(r);
                if (r->err)
                    return -1;
                mj_event *e = push_event(p);
                if (!e)
                    return -1;
                e->tick = tick;
                e->track = (uint16_t)track;
                e->kind = vel ? EV_NOTE_ON : EV_NOTE_OFF;
                e->ch = ch;
                e->a = note;
                e->b = vel;
                if (vel)
                    p->info.note_on++;
                else
                    p->info.note_off++;
                break;
            }
            case 0xa0: { /* poly aftertouch: ignored */
                (void)rd8(r);
                (void)rd8(r);
                break;
            }
            case 0xb0: { /* controller */
                uint8_t cc = rd8(r);
                uint8_t val = rd8(r);
                if (r->err)
                    return -1;
                if (cc == 7 || cc == 10) {
                    mj_event *e = push_event(p);
                    if (!e)
                        return -1;
                    e->tick = tick;
                    e->track = (uint16_t)track;
                    e->kind = EV_CC;
                    e->ch = ch;
                    e->a = cc;
                    e->b = val;
                    p->info.controllers++;
                }
                break;
            }
            case 0xc0: { /* program change */
                uint8_t prog = rd8(r);
                if (r->err)
                    return -1;
                mj_event *e = push_event(p);
                if (!e)
                    return -1;
                e->tick = tick;
                e->track = (uint16_t)track;
                e->kind = EV_PROGRAM;
                e->ch = ch;
                e->a = prog;
                p->info.programs++;
                break;
            }
            case 0xd0: /* channel aftertouch: ignored */
                (void)rd8(r);
                break;
            case 0xe0: /* pitch bend: ignored in v1 */
                (void)rd8(r);
                (void)rd8(r);
                break;
            default:
                return -1;
            }
            if (r->err)
                return -1;
        }
    }

    if (r->pos > end)
        return -1;
    r->pos = end;
    if (tick > p->score_end_tick)
        p->score_end_tick = tick;
    return r->err ? -1 : 0;
}

static int parse_smf(mj_player *p, const uint8_t *data, size_t len)
{
    mj_rd r;
    r.data = data;
    r.len = len;
    r.pos = 0;
    r.err = 0;

    if (rd32(&r) != 0x4d546864u) { /* "MThd" */
        set_error(p, "not an SMF file (missing MThd)");
        return -1;
    }
    uint32_t hlen = rd32(&r);
    if (r.err || hlen < 6) {
        set_error(p, "bad MThd length");
        return -1;
    }
    size_t hend = r.pos + hlen;
    if (hend > len) {
        set_error(p, "MThd runs past end of file");
        return -1;
    }
    uint16_t format = rd16(&r);
    uint16_t ntracks = rd16(&r);
    uint16_t division = rd16(&r);
    r.pos = hend;

    if (format > 1) {
        set_error(p, "SMF format 2 is not supported");
        return -1;
    }
    if (division & 0x8000) {
        set_error(p, "SMPTE time division is not supported");
        return -1;
    }
    if (division == 0) {
        set_error(p, "invalid zero time division");
        return -1;
    }

    p->division = division;
    p->info.format = format;
    p->info.tracks = ntracks;
    p->info.division = division;

    for (uint16_t t = 0; t < ntracks; ++t) {
        if (rd32(&r) != 0x4d54726bu) { /* "MTrk" */
            set_error(p, "missing MTrk chunk");
            return -1;
        }
        uint32_t tlen = rd32(&r);
        if (r.err || tlen > len - r.pos) {
            set_error(p, "MTrk runs past end of file");
            return -1;
        }
        uint32_t tend = (uint32_t)(r.pos + tlen);
        if (parse_track(p, &r, tend, t) < 0) {
            set_error(p, "malformed MIDI track");
            return -1;
        }
        r.pos = tend;
    }

    p->info.events = p->nevents;
    return 0;
}

/* ------------------------------------------------------------------ */
/* presets                                                            */
/* ------------------------------------------------------------------ */

typedef struct {
    int    wave;
    double a, d, s, r;
} mj_preset;

static mj_preset preset_for_program(int prog)
{
    /* Coarse GM family mapping.  Timbre accuracy is not a goal for v1;
     * these presets only need to distinguish common roles. */
    static const mj_preset table[16] = {
        { 0, 0.005, 0.45, 0.30, 0.18 }, /* 0-7   piano */
        { 0, 0.001, 0.70, 0.00, 0.35 }, /* 8-15  chromatic / bell */
        { 1, 0.010, 0.05, 0.85, 0.10 }, /* 16-23 organ */
        { 2, 0.004, 0.35, 0.15, 0.18 }, /* 24-31 guitar */
        { 2, 0.005, 0.20, 0.55, 0.12 }, /* 32-39 bass */
        { 0, 0.150, 0.30, 0.80, 0.35 }, /* 40-47 strings */
        { 0, 0.200, 0.40, 0.80, 0.45 }, /* 48-55 ensemble/pad */
        { 1, 0.030, 0.20, 0.70, 0.18 }, /* 56-63 brass */
        { 1, 0.030, 0.20, 0.70, 0.18 }, /* 64-71 reed */
        { 0, 0.020, 0.10, 0.80, 0.20 }, /* 72-79 pipe */
        { 1, 0.010, 0.10, 0.80, 0.12 }, /* 80-87 synth lead */
        { 0, 0.300, 0.50, 0.80, 0.60 }, /* 88-95 synth pad */
        { 0, 0.005, 0.50, 0.10, 0.30 }, /* 96-103 fx */
        { 2, 0.004, 0.30, 0.20, 0.15 }, /* 104-111 ethnic */
        { 0, 0.001, 0.60, 0.00, 0.30 }, /* 112-119 percussive */
        { 1, 0.002, 0.10, 0.40, 0.10 }  /* 120-127 sound fx */
    };
    if (prog < 0)
        prog = 0;
    if (prog > 127)
        prog = 127;
    return table[prog >> 3];
}

/* ------------------------------------------------------------------ */
/* voices                                                             */
/* ------------------------------------------------------------------ */

static double midi_to_freq(int note)
{
    return 440.0 * pow(2.0, ((double)note - 69.0) / 12.0);
}

static void update_channel_pan(mj_player *p, int ch)
{
    double v = p->chan_gain[ch];
    double pan = p->chan_pan[ch];
    double th = pan * (MJ_PI * 0.5);
    double l = v * cos(th);
    double r = v * sin(th);

    for (uint32_t i = 0; i < p->nvoices; ++i) {
        mj_voice *vo = &p->voices[i];
        if (vo->active && vo->channel == ch) {
            vo->pan_l = l;
            vo->pan_r = r;
        }
    }
}

static void voice_release(mj_player *p, mj_voice *vo)
{
    (void)p;
    if (vo->stage == ST_RELEASE || vo->stage == ST_DEAD)
        return;
    vo->released = 1;
    vo->stage = ST_RELEASE;
    vo->stage_t = 0.0;
    vo->rel_start = vo->env;
}

static void voice_kill(mj_voice *vo)
{
    memset(vo, 0, sizeof(*vo));
    vo->stage = ST_DEAD;
}

static mj_voice *alloc_voice(mj_player *p)
{
    /* free slot first */
    for (uint32_t i = 0; i < p->nvoices; ++i)
        if (!p->voices[i].active)
            return &p->voices[i];

    /* then the quietest released voice */
    mj_voice *best = NULL;
    for (uint32_t i = 0; i < p->nvoices; ++i) {
        mj_voice *vo = &p->voices[i];
        if (!vo->released)
            continue;
        if (!best || vo->env < best->env)
            best = vo;
    }
    if (best)
        return best;

    /* finally the oldest active voice */
    best = &p->voices[0];
    for (uint32_t i = 1; i < p->nvoices; ++i)
        if (p->voices[i].age < best->age)
            best = &p->voices[i];
    return best;
}

static void note_on(mj_player *p, int ch, int note, int vel)
{
    if (vel <= 0)
        return;

    /* reference behaviour: retrigger the same note after releasing the old
     * voice */
    for (uint32_t i = 0; i < p->nvoices; ++i) {
        mj_voice *vo = &p->voices[i];
        if (vo->active && !vo->released &&
            vo->channel == ch && vo->note == note)
            voice_release(p, vo);
    }

    mj_voice *vo = alloc_voice(p);
    mj_preset pr = preset_for_program(p->chan_program[ch]);
    double freq = midi_to_freq(note);

    voice_kill(vo);
    vo->active = 1;
    vo->released = 0;
    vo->channel = ch;
    vo->note = note;
    vo->wave = pr.wave;
    vo->a = pr.a;
    vo->d = pr.d;
    vo->s = pr.s;
    vo->r = pr.r;
    vo->phase = 0.0;
    vo->phase_inc = freq / (double)p->cfg.sample_rate;
    vo->base_amp = (double)vel / 127.0;
    vo->env = 0.0;
    vo->stage = ST_ATTACK;
    vo->stage_t = 0.0;
    vo->rel_start = 0.0;
    vo->age = ++p->age_counter;
    {
        double v = p->chan_gain[ch];
        double th = p->chan_pan[ch] * (MJ_PI * 0.5);
        vo->pan_l = v * cos(th);
        vo->pan_r = v * sin(th);
    }
}

static void note_off(mj_player *p, int ch, int note)
{
    for (uint32_t i = 0; i < p->nvoices; ++i) {
        mj_voice *vo = &p->voices[i];
        if (vo->active && !vo->released &&
            vo->channel == ch && vo->note == note)
            voice_release(p, vo);
    }
}

static double env_step(mj_voice *vo, double dt)
{
    switch (vo->stage) {
    case ST_ATTACK:
        if (vo->a <= 0.0) {
            vo->env = 1.0;
            vo->stage = ST_DECAY;
            vo->stage_t = 0.0;
            break;
        }
        vo->stage_t += dt;
        if (vo->stage_t >= vo->a) {
            vo->env = 1.0;
            vo->stage = ST_DECAY;
            vo->stage_t = 0.0;
        } else {
            vo->env = vo->stage_t / vo->a;
        }
        break;

    case ST_DECAY:
        if (vo->d <= 0.0) {
            vo->env = vo->s;
            vo->stage = ST_SUSTAIN;
            break;
        }
        vo->stage_t += dt;
        if (vo->stage_t >= vo->d) {
            vo->env = vo->s;
            vo->stage = ST_SUSTAIN;
        } else {
            double k = vo->stage_t / vo->d;
            vo->env = 1.0 - (1.0 - vo->s) * k;
        }
        break;

    case ST_SUSTAIN:
        vo->env = vo->s;
        break;

    case ST_RELEASE:
        if (vo->r <= 0.0) {
            vo->env = 0.0;
            vo->stage = ST_DEAD;
        } else {
            vo->stage_t += dt;
            if (vo->stage_t >= vo->r) {
                vo->env = 0.0;
                vo->stage = ST_DEAD;
            } else {
                vo->env = vo->rel_start * (1.0 - vo->stage_t / vo->r);
            }
        }
        break;

    default:
        vo->env = 0.0;
        break;
    }
    return vo->env;
}

static double osc_sample(int wave, double phase)
{
    switch (wave) {
    case 1:
        return phase < 0.5 ? 1.0 : -1.0;
    case 2:
        return 4.0 * fabs(phase - 0.5) - 1.0;
    default:
        return sin(phase * 2.0 * MJ_PI);
    }
}

/* ------------------------------------------------------------------ */
/* public API                                                         */
/* ------------------------------------------------------------------ */

mj_player *mj_create(const mj_config *cfg)
{
    mj_player *p = (mj_player *)calloc(1, sizeof(*p));
    if (!p)
        return NULL;

    p->cfg.sample_rate = 44100;
    p->cfg.max_voices = MJ_MAX_VOICES;
    p->cfg.gain = 0.35f;
    if (cfg) {
        if (cfg->sample_rate)
            p->cfg.sample_rate = cfg->sample_rate;
        if (cfg->max_voices)
            p->cfg.max_voices = cfg->max_voices;
        if (cfg->gain > 0.0f)
            p->cfg.gain = cfg->gain;
    }
    if (p->cfg.max_voices > MJ_MAX_VOICES)
        p->cfg.max_voices = MJ_MAX_VOICES;
    if (p->cfg.max_voices < 1)
        p->cfg.max_voices = 1;

    p->nvoices = p->cfg.max_voices;
    for (uint32_t i = 0; i < p->nvoices; ++i)
        p->voices[i].stage = ST_DEAD;
    for (int ch = 0; ch < 16; ++ch) {
        p->chan_gain[ch] = 100.0 / 127.0;
        p->chan_pan[ch] = 64.0 / 127.0;
        p->chan_program[ch] = 0;
    }
    return p;
}

void mj_destroy(mj_player *p)
{
    if (!p)
        return;
    free(p->events);
    free(p);
}

static void reset_playback(mj_player *p)
{
    p->next_event = 0;
    p->pos = 0;
    p->finished = 0;
    p->playing = 0;
    for (uint32_t i = 0; i < p->nvoices; ++i)
        voice_kill(&p->voices[i]);
    for (int ch = 0; ch < 16; ++ch) {
        p->chan_gain[ch] = 100.0 / 127.0;
        p->chan_pan[ch] = 64.0 / 127.0;
        p->chan_program[ch] = 0;
    }
}

static void free_song(mj_player *p)
{
    free(p->events);
    p->events = NULL;
    p->nevents = 0;
    p->evcap = 0;
    p->seq = 0;
    p->loaded = 0;
    p->score_end_tick = 0;
    p->score_samples = 0;
    memset(&p->info, 0, sizeof(p->info));
}

int mj_load(mj_player *p, const void *data, size_t len)
{
    if (!p)
        return -1;
    p->err[0] = '\0';

    free_song(p);
    reset_playback(p);

    if (!data || len < 14) {
        set_error(p, "file too small");
        return -1;
    }

    if (parse_smf(p, (const uint8_t *)data, len) < 0) {
        /* Do not leave a partially parsed song behind, and do not keep
         * sample positions that refer to it. */
        free_song(p);
        return -1;
    }

    qsort(p->events, p->nevents, sizeof(*p->events), ev_cmp);

    /* Precompute sample positions from the tempo map. */
    {
        double t_us = 0.0;
        uint32_t last_tick = 0;
        uint32_t tempo = 500000; /* 120 BPM default */
        double sr = (double)p->cfg.sample_rate;

        for (size_t i = 0; i < p->nevents; ++i) {
            mj_event *e = &p->events[i];
            if (e->tick > last_tick) {
                t_us += (double)(e->tick - last_tick) *
                        (double)tempo / (double)p->division;
                last_tick = e->tick;
            }
            e->sample = (int64_t)llround(t_us * sr / 1e6);
            if (e->kind == EV_TEMPO)
                tempo = e->tempo;
        }
        if (p->score_end_tick > last_tick)
            t_us += (double)(p->score_end_tick - last_tick) *
                    (double)tempo / (double)p->division;
        p->score_samples = (int64_t)llround(t_us * sr / 1e6);
    }

    p->info.score_samples = p->score_samples;
    p->info.events = p->nevents;
    p->loaded = 1;
    return 0;
}

void mj_start(mj_player *p, int loop)
{
    if (!p || !p->loaded)
        return;
    reset_playback(p);
    p->loop = loop != 0;
    p->playing = 1;
}

void mj_stop(mj_player *p)
{
    if (!p)
        return;
    p->playing = 0;
    for (uint32_t i = 0; i < p->nvoices; ++i)
        voice_kill(&p->voices[i]);
}

void mj_unload(mj_player *p)
{
    if (!p)
        return;
    mj_stop(p);
    free_song(p);
    p->err[0] = '\0';
}

void mj_resume(mj_player *p)
{
    if (!p || !p->loaded)
        return;
    if (!p->finished)
        p->playing = 1;
}

int mj_playing(const mj_player *p)
{
    return p && p->loaded && p->playing && !p->finished;
}

int mj_active(const mj_player *p)
{
    if (!p)
        return 0;
    for (uint32_t i = 0; i < p->nvoices; ++i)
        if (p->voices[i].active)
            return 1;
    return 0;
}

int64_t mj_score_samples(const mj_player *p)
{
    return p ? p->score_samples : 0;
}

double mj_score_ms(const mj_player *p)
{
    if (!p || !p->cfg.sample_rate)
        return 0.0;
    return (double)p->score_samples * 1000.0 / (double)p->cfg.sample_rate;
}

void mj_get_info(const mj_player *p, mj_info *out)
{
    if (!p || !out)
        return;
    *out = p->info;
}

static void handle_event(mj_player *p, const mj_event *e)
{
    switch (e->kind) {
    case EV_NOTE_ON:
        note_on(p, e->ch, e->a, e->b);
        break;
    case EV_NOTE_OFF:
        note_off(p, e->ch, e->a);
        break;
    case EV_PROGRAM:
        p->chan_program[e->ch] = e->a;
        break;
    case EV_CC:
        if (e->a == 7) {
            p->chan_gain[e->ch] = (double)e->b / 127.0;
            p->chan_gain[e->ch] *= p->chan_gain[e->ch];
            update_channel_pan(p, e->ch);
        } else if (e->a == 10) {
            p->chan_pan[e->ch] = (double)e->b / 127.0;
            update_channel_pan(p, e->ch);
        }
        break;
    case EV_TEMPO:
        break; /* already baked into sample positions */
    default:
        break;
    }
}

static void loop_restart(mj_player *p)
{
    p->pos = 0;
    p->next_event = 0;
    /* Release sounding voices instead of hard-cutting them: the score
     * normally ends with note-offs, so this is mostly a safety net. */
    for (uint32_t i = 0; i < p->nvoices; ++i)
        if (p->voices[i].active)
            voice_release(p, &p->voices[i]);
    for (int ch = 0; ch < 16; ++ch) {
        p->chan_gain[ch] = 100.0 / 127.0;
        p->chan_pan[ch] = 64.0 / 127.0;
        p->chan_program[ch] = 0;
    }
}

void mj_render(mj_player *p, int16_t *out, size_t frames)
{
    if (!p || !out)
        return;

    double dt = 1.0 / (double)p->cfg.sample_rate;
    double gain = (double)p->cfg.gain;

    for (size_t f = 0; f < frames; ++f) {
        if (p->playing) {
            while (p->next_event < p->nevents &&
                   p->events[p->next_event].sample <= p->pos) {
                handle_event(p, &p->events[p->next_event]);
                p->next_event++;
            }
            if (p->pos >= p->score_samples) {
                if (p->loop) {
                    loop_restart(p);
                } else {
                    p->playing = 0;
                }
            }
        }

        double l = 0.0, r = 0.0;
        for (uint32_t i = 0; i < p->nvoices; ++i) {
            mj_voice *vo = &p->voices[i];
            if (!vo->active)
                continue;

            double env = env_step(vo, dt);
            if (vo->stage == ST_DEAD) {
                vo->active = 0;
                continue;
            }

            double s = osc_sample(vo->wave, vo->phase) * env *
                       vo->base_amp;
            l += s * vo->pan_l;
            r += s * vo->pan_r;

            vo->phase += vo->phase_inc;
            if (vo->phase >= 1.0)
                vo->phase -= floor(vo->phase);
        }

        l *= gain;
        r *= gain;

        /* Soft clip so summed polyphony cannot hard-clip the s16 output. */
        l = tanh(l);
        r = tanh(r);

        int32_t li = (int32_t)llround(l * 32767.0);
        int32_t ri = (int32_t)llround(r * 32767.0);
        if (li > 32767) li = 32767;
        if (li < -32768) li = -32768;
        if (ri > 32767) ri = 32767;
        if (ri < -32768) ri = -32768;

        out[f * 2 + 0] = (int16_t)li;
        out[f * 2 + 1] = (int16_t)ri;

        p->pos++;
    }

    if (!p->loop && p->pos >= p->score_samples && !mj_active(p))
        p->finished = 1;
}
