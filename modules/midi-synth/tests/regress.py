#!/usr/bin/env python3
"""Regression checks for the host MIDI player.

Generates small SMF files, renders them through ./midi_render and checks
pitch, note timing, format-1 multi-track merging, running status and
note-on-velocity-0.  Uses only the Python standard library.
"""
import math
import os
import struct
import subprocess
import sys
import tempfile
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BIN = os.path.join(ROOT, "midi_render")
SR = 44100
DIV = 480
TEMPO_US = 500000  # default 120 BPM


def vint(v):
    out = [v & 0x7f]
    v >>= 7
    while v:
        out.append((v & 0x7f) | 0x80)
        v >>= 7
    return bytes(reversed(out))


def smf0(events, div=DIV):
    """events: list of (tick, message bytes)."""
    events = sorted(events, key=lambda e: (e[0], 0 if e[1][0] & 0xF0 == 0x90 else 1))
    track = b""
    last = 0
    for tick, msg in events:
        track += vint(tick - last) + msg
        last = tick
    track += vint(0) + b"\xff\x2f\x00"
    return (b"MThd" + struct.pack(">IHHH", 6, 0, 1, div) +
            b"MTrk" + struct.pack(">I", len(track)) + track)


def smf1(tracks, div=DIV):
    """tracks: list of event lists, one per MTrk."""
    out = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), div)
    for events in tracks:
        events = sorted(events, key=lambda e: (e[0], 0 if e[1][0] & 0xF0 == 0x90 else 1))
        track = b""
        last = 0
        for tick, msg in events:
            track += vint(tick - last) + msg
            last = tick
        track += vint(0) + b"\xff\x2f\x00"
        out += b"MTrk" + struct.pack(">I", len(track)) + track
    return out


def render(midi_bytes, exact=True, tail=0.5):
    fd, mid = tempfile.mkstemp(suffix=".mid")
    os.close(fd)
    wav = mid + ".wav"
    with open(mid, "wb") as f:
        f.write(midi_bytes)
    cmd = [BIN]
    if exact:
        cmd.append("--exact")
    else:
        cmd += ["--tail", str(tail)]
    cmd += [mid, wav]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    w = wave.open(wav, "rb")
    sr = w.getframerate()
    n = w.getnframes()
    ch = w.getnchannels()
    data = struct.unpack("<%dh" % (n * ch), w.readframes(n))
    w.close()
    os.unlink(mid)
    os.unlink(wav)
    left = list(data[0::ch])
    return sr, left


def rms(samples, sr, t0, t1):
    a = max(0, int(t0 * sr))
    b = min(len(samples), int(t1 * sr))
    if b <= a:
        return 0.0
    return math.sqrt(sum(x * x for x in samples[a:b]) / (b - a))


def freq(samples, sr, t0, t1):
    a = max(0, int(t0 * sr))
    b = min(len(samples), int(t1 * sr))
    xs = samples[a:b]
    if len(xs) < 2:
        return 0.0
    z = 0
    prev = xs[0]
    for v in xs[1:]:
        if prev <= 0 < v:
            z += 1
        prev = v
    return z / ((b - a) / sr)


def expect(cond, msg):
    if not cond:
        print("FAIL:", msg)
        return False
    print("ok:", msg)
    return True


def score_seconds(ticks):
    return ticks * TEMPO_US / DIV / 1e6


def main():
    ok = True
    if not os.path.exists(BIN):
        print("build ./midi_render first")
        return 1

    # 1. single notes: pitch and exact score duration
    for note, want in ((69, 440.0), (72, 523.251)):
        sr, s = render(smf0([(0, bytes([0x90, note, 100])),
                             (480, bytes([0x80, note, 0x40]))]))
        ok &= expect(len(s) == int(score_seconds(480) * sr),
                     f"note {note} exact duration {len(s)}/{sr:.0f}s")
        got = freq(s, sr, 0.05, 0.40)
        ok &= expect(abs(got - want) < 5.0,
                     f"note {note} pitch {got:.1f} Hz (want {want:.1f})")

    # 2. sequential notes: both appear in their own window
    sr, s = render(smf0([(0, bytes([0x90, 69, 100])),
                         (480, bytes([0x80, 69, 0x40])),
                         (480, bytes([0x90, 72, 100])),
                         (960, bytes([0x80, 72, 0x40]))]))
    ok &= expect(abs(freq(s, sr, 0.1, 0.35) - 440.0) < 5.0,
                 "sequential: first note is 440 Hz")
    ok &= expect(abs(freq(s, sr, 0.6, 0.85) - 523.251) < 5.0,
                 "sequential: second note is 523 Hz")

    # 3. format 1, two tracks, events merged by tick
    sr, s = render(smf1([
        [(0, bytes([0x90, 69, 100])), (480, bytes([0x80, 69, 0x40]))],
        [(480, bytes([0x90, 72, 100])), (960, bytes([0x80, 72, 0x40]))],
    ]))
    ok &= expect(abs(freq(s, sr, 0.1, 0.35) - 440.0) < 5.0,
                 "format 1: track 0 note in first half")
    ok &= expect(abs(freq(s, sr, 0.6, 0.85) - 523.251) < 5.0,
                 "format 1: track 1 note in second half")

    # 4. running status: second note-on omits the status byte
    track = (vint(0) + bytes([0x90, 69, 100]) +
             vint(480) + bytes([72, 100]) +      # running status 0x90
             vint(0) + bytes([69, 0]) +          # running status note-off
             vint(480) + bytes([72, 0]))
    track += vint(0) + b"\xff\x2f\x00"
    raw = (b"MThd" + struct.pack(">IHHH", 6, 0, 1, DIV) +
           b"MTrk" + struct.pack(">I", len(track)) + track)
    sr, s = render(raw)
    ok &= expect(abs(freq(s, sr, 0.1, 0.35) - 440.0) < 5.0,
                 "running status: first note 440 Hz")
    ok &= expect(abs(freq(s, sr, 0.6, 0.85) - 523.251) < 5.0,
                 "running status: second note 523 Hz")

    # 5. note on velocity 0 is a note off
    sr, s = render(smf0([(0, bytes([0x90, 69, 100])),
                         (240, bytes([0x90, 69, 0]))]), exact=False, tail=0.5)
    early = rms(s, sr, 0.05, 0.20)
    late = rms(s, sr, 0.55, 0.75)
    ok &= expect(early > 100.0, f"vel0: note sounds early (rms {early:.0f})")
    ok &= expect(late < 1.0, f"vel0: note is released (rms {late:.0f})")

    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
