#!/usr/bin/env python3
"""Regenerate the plan-A offline validation evidence for the formal patch.

Requires the independent host build (default /tmp/opencode/java-hd-impl):
  build-host/libretro/nano_j2me_libretro.so       formal implementation
  build-logical/libretro/nano_j2me_libretro.so    validation-only logical dump core
  build-fallback/libretro/nano_j2me_libretro.so   validation-only HD_BYTE_LIMIT=1 core
and the pre-change baseline core built from the formal source:
  ra136-adapt/experiments/java-font/build/nano-linux/libretro/nano_j2me_libretro.so

No Q10 access, no BAR, no formal source writes.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[5]
E = ROOT / "ra136-adapt" / "experiments" / "java-font"
IMPL = Path(os.environ.get("IMPL_ROOT", "/tmp/opencode/java-hd-impl"))
EV = E / "impl" / "evidence"
H = E / "impl" / "tools" / "harness_impl"
SYS = E / "fixtures" / "system"
OUT = Path("/tmp/opencode/impl-validation")
CORE = IMPL / "build-host" / "libretro" / "nano_j2me_libretro.so"
VLOG = IMPL / "build-logical" / "libretro" / "nano_j2me_libretro.so"
VFB = IMPL / "build-fallback" / "libretro" / "nano_j2me_libretro.so"
BASE = E / "build" / "nano-linux" / "libretro" / "nano_j2me_libretro.so"
PROTO = E / "proto" / "build" / "libretro" / "nano_j2me_libretro.so"
FIX = E / "fixtures"

EV.mkdir(parents=True, exist_ok=True)
shutil.rmtree(OUT, ignore_errors=True)
OUT.mkdir(parents=True)


def run(core, jar, frames, ppm, env_extra=None, save_name="save"):
    save = OUT / save_name
    if save.exists():
        shutil.rmtree(save)
    save.mkdir(parents=True)
    env = os.environ.copy()
    env.update(dict(nano_j2me_font="auto", nano_j2me_deterministic="enabled",
                    nano_j2me_device="nokia6230", nano_j2me_letterbox="enabled"))
    if env_extra:
        env.update(env_extra)
    p = subprocess.run([str(H), str(core), str(SYS), str(save), str(jar),
                        str(frames), str(ppm)], env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    shutil.rmtree(save, ignore_errors=True)
    if p.returncode:
        raise RuntimeError(f"harness failed rc={p.returncode}: {p.stderr[-500:]}")
    return p.stderr


def image(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)


def verify_geometry():
    screens = [(240, 320), (176, 208), (128, 160), (320, 240)]
    rots = [0, 90, 180, 270]
    rows, ok = [], True
    # LoopDemo fills the whole canvas, so its non-black bbox proves the exact
    # game-area boundary (not just "content lies within the expected box").
    jar = IMPL / "src/tests/fixtures/loopdemo.jar"
    for sw, sh in screens:
        for rot in rots:
            for lb in ("enabled", "disabled"):
                tag = f"{sw}x{sh}-r{rot}-{lb}"
                ppm = OUT / f"geom-{tag}.ppm"
                log = run(CORE, jar, 60, ppm,
                          dict(nano_j2me_screen=f"{sw}x{sh}",
                               nano_j2me_rotation=str(rot),
                               nano_j2me_letterbox=lb),
                          f"geom-{tag}")
                m = re.search(r"av after load: (\d+)x(\d+)", log)
                aw, ah = map(int, m.groups()) if m else (None, None)
                swap = rot in (90, 270)
                nw, nh = (sh, sw) if swap else (sw, sh)
                if lb == "enabled":
                    side = max(nw, nh)
                    ew = eh = side * 2
                    gx = (side - nw) // 2 * 2
                    gy = (side - nh) // 2 * 2
                else:
                    ew, eh = nw * 2, nh * 2
                    gx = gy = 0
                a = image(ppm)
                nz = a.max(axis=2) > 0
                ys, xs = np.where(nz)
                bbox = [int(xs.min()), int(ys.min()),
                        int(xs.max()), int(ys.max())] if len(xs) else None
                exp_box = [gx, gy, gx + nw * 2 - 1, gy + nh * 2 - 1]
                passed = (aw == ew and ah == eh and list(a.shape) == [eh, ew, 3]
                          and bbox == exp_box)
                ok = ok and passed
                rows.append(dict(tag=tag, av=[aw, ah], expected=[ew, eh],
                                 image=list(a.shape[:2]), bbox=bbox,
                                 expected_box=exp_box, pass_=passed))
    (EV / "geometry_matrix.json").write_text(
        json.dumps({"all_pass": ok, "cases": rows}, indent=2))
    print("geometry_matrix", ok, len(rows))
    return ok


def verify_xrgb():
    rows, ok = [], True
    jar = FIX / "fontmatrix.jar"
    for sw, sh in ((240, 320), (176, 208)):
        for rot in (0, 90, 180, 270):
            for lb in ("enabled", "disabled"):
                tag = f"{sw}x{sh}-r{rot}-{lb}"
                ppm = OUT / f"xrgb-{tag}.ppm"
                log = run(CORE, jar, 60, ppm,
                          dict(HARNESS_PIXFMT="xrgb8888",
                               nano_j2me_screen=f"{sw}x{sh}",
                               nano_j2me_rotation=str(rot),
                               nano_j2me_letterbox=lb),
                          f"xrgb-{tag}")
                m = re.search(r"av after load: (\d+)x(\d+)", log)
                aw, ah = map(int, m.groups()) if m else (None, None)
                swap = rot in (90, 270)
                nw, nh = (sh, sw) if swap else (sw, sh)
                if lb == "enabled":
                    side = max(nw, nh)
                    ew = eh = side * 2
                else:
                    ew, eh = nw * 2, nh * 2
                a = image(ppm)
                nb = int((a.max(axis=2) > 0).sum())
                passed = (aw == ew and ah == eh and
                          list(a.shape) == [eh, ew, 3] and nb > 0)
                ok = ok and passed
                rows.append(dict(tag=tag, av=[aw, ah], expected=[ew, eh],
                                 shape=list(a.shape), nonblack=nb,
                                 pass_=passed))
    (EV / "xrgb_bpp4_matrix.json").write_text(
        json.dumps({"all_pass": ok, "cases": rows}, indent=2))
    print("xrgb_bpp4_matrix", ok, len(rows))
    return ok


def verify_pointer_formula():
    screens = [(240, 320), (176, 208), (128, 160), (320, 240)]
    rots = [0, 90, 180, 270]
    letters = [True, False]

    def old(px, py, sw, sh, rot, lb):
        nw, nh = (sh, sw) if rot in (90, 270) else (sw, sh)
        if lb:
            side = max(nw, nh)
            out_w = out_h = side
            gx, gy = (side - nw) // 2, (side - nh) // 2
        else:
            out_w, out_h, gx, gy = nw, nh, 0, 0
        dx = ((px + 0x8000) * out_w) >> 16
        dy = ((py + 0x8000) * out_h) >> 16
        if lb:
            dx -= gx
            dy -= gy
        dx = max(dx, 0)
        dy = max(dy, 0)
        dx = min(dx, nw - 1)
        dy = min(dy, nh - 1)
        if rot == 90:
            lx, ly = dy, sh - 1 - dx
        elif rot == 180:
            lx, ly = sw - 1 - dx, sh - 1 - dy
        elif rot == 270:
            lx, ly = sw - 1 - dy, dx
        else:
            lx, ly = dx, dy
        return max(0, min(sw - 1, lx)), max(0, min(sh - 1, ly))

    def new(px, py, sw, sh, rot, lb, k=2):
        nw, nh = (sh, sw) if rot in (90, 270) else (sw, sh)
        if lb:
            side = max(nw, nh)
            out_w = out_h = side * k
            gx, gy = (side - nw) // 2, (side - nh) // 2
        else:
            out_w, out_h, gx, gy = nw * k, nh * k, 0, 0
        dx = ((px + 0x8000) * out_w) >> 16
        dy = ((py + 0x8000) * out_h) >> 16
        if lb:
            dx -= gx * k
            dy -= gy * k
        dx = max(dx, 0)
        dy = max(dy, 0)
        dx //= k
        dy //= k
        dx = min(dx, nw - 1)
        dy = min(dy, nh - 1)
        if rot == 90:
            lx, ly = dy, sh - 1 - dx
        elif rot == 180:
            lx, ly = sw - 1 - dx, sh - 1 - dy
        elif rot == 270:
            lx, ly = sw - 1 - dy, dx
        else:
            lx, ly = dx, dy
        return max(0, min(sw - 1, lx)), max(0, min(sh - 1, ly))

    vals = [-32768 + int(i * 65535 / 64) for i in range(65)] + [-1, 0, 1]
    total = mism = 0
    bad = []
    for sw, sh in screens:
        for rot in rots:
            for lb in letters:
                for px in vals:
                    for py in vals:
                        total += 1
                        a = old(px, py, sw, sh, rot, lb)
                        b = new(px, py, sw, sh, rot, lb)
                        if a != b:
                            mism += 1
                            if len(bad) < 3:
                                bad.append([sw, sh, rot, lb, px, py, a, b])
    (EV / "pointer_formula_check.json").write_text(json.dumps(
        dict(samples_per_combo=len(vals) ** 2,
             combos=len(screens) * len(rots) * len(letters),
             total=total, mismatches=mism, examples=bad), indent=2))
    print("pointer_formula_check", mism == 0, total)
    return mism == 0


def verify_logical_invariance():
    cases = [
        ("fontmatrix", FIX / "fontmatrix.jar", 30),
        ("textdemo", FIX / "textdemo.jar", 20),
        ("transformfontdemo", FIX / "transformfontdemo.jar", 20),
        ("m3gstill", FIX / "m3gstilldemo.jar", 20),
        ("perf_statictext", FIX / "PerfStaticText.jar", 200),
        ("perf_m3g", FIX / "PerfM3G.jar", 200),
        ("star600", ROOT / "Games/Java/角色扮演/星辰变-四九天劫.jar", 600),
    ]
    rows, ok = [], True
    for name, jar, frames in cases:
        bp = OUT / f"logical-{name}-base.ppm"
        vp = OUT / f"logical-{name}-hd.ppm"
        vlog = OUT / f"logical-{name}-raw.ppm"
        run(BASE, jar, frames, bp, None, f"logical-{name}-base")
        run(VLOG, jar, frames, vp, {"NJ_IMPL_LOGICAL_PPM": str(vlog)},
            f"logical-{name}-val")
        b = image(bp)
        v = image(vp)
        l = image(vlog)
        base_log = b[:, 40:280, :]
        diff = int((l != base_log).any(axis=2).sum())
        nb = int((v.max(axis=2) > 0).sum())
        ys, xs = np.where(v.max(axis=2) > 0)
        bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None
        passed = (list(l.shape) == [320, 240, 3] and
                  list(v.shape) == [640, 640, 3] and diff == 0 and nb > 0)
        ok = ok and passed
        rows.append(dict(case=name, frames=frames, logical_shape=list(l.shape),
                         logical_diff_px=diff, hd_shape=list(v.shape),
                         hd_nonblack=nb, hd_bbox=bbox, pass_=passed))
    (EV / "logical_invariance.json").write_text(
        json.dumps({"all_pass": ok, "cases": rows}, indent=2))
    print("logical_invariance", ok, len(rows))
    return ok


def verify_fallback():
    rows, ok = [], True
    jar = FIX / "fontmatrix.jar"
    for fmt in ("rgb565", "xrgb8888"):
        for rot in (0, 90, 180, 270):
            tag = f"{fmt}-r{rot}"
            bp = OUT / f"fb-base-{tag}.ppm"
            fp = OUT / f"fb-fallback-{tag}.ppm"
            env = dict(HARNESS_PIXFMT=fmt, nano_j2me_rotation=str(rot))
            run(BASE, jar, 30, bp, env, f"fb-base-{tag}")
            flog = run(VFB, jar, 30, fp, env, f"fb-fallback-{tag}")
            b = image(bp)
            f = image(fp)
            up = np.repeat(np.repeat(b, 2, axis=0), 2, axis=1)
            diff = int((f != up).any(axis=2).sum())
            passed = (list(f.shape) == [640, 640, 3] and diff == 0 and
                      "SSAA=1 -> 1x SSAA=1" in flog)
            ok = ok and passed
            rows.append(dict(tag=tag, base_shape=list(b.shape),
                             fallback_shape=list(f.shape),
                             diff_px_vs_2x_baseline=diff,
                             downgraded="SSAA=1 -> 1x SSAA=1" in flog,
                             pass_=passed))
    (EV / "fallback_matrix.json").write_text(
        json.dumps({"all_pass": ok, "cases": rows}, indent=2))
    print("fallback_matrix", ok, len(rows))
    return ok


def verify_output_paths():
    cases = [
        ("moviedemo", IMPL / "src/tests/fixtures/moviedemo.jar", 60),
        ("imagesdemo", IMPL / "src/tests/fixtures/imagesdemo.jar", 60),
        ("gamedemo", IMPL / "src/tests/fixtures/gamedemo.jar", 60),
        ("loopdemo", IMPL / "src/tests/fixtures/loopdemo.jar", 60),
        ("cvdemo", IMPL / "src/tests/fixtures/cvdemo.jar", 60),
        ("clipdemo", IMPL / "src/tests/fixtures/clipdemo.jar", 60),
        ("m3gstilldemo", FIX / "m3gstilldemo.jar", 20),
        ("transformfontdemo", FIX / "transformfontdemo.jar", 20),
    ]
    rows, ok = [], True
    for name, jar, frames in cases:
        if not jar.exists():
            rows.append(dict(case=name, skipped="missing " + str(jar)))
            continue
        ppm = OUT / f"path-{name}.ppm"
        run(CORE, jar, frames, ppm, None, f"path-{name}")
        a = image(ppm)
        nz = a.max(axis=2) > 0
        nb = int(nz.sum())
        ys, xs = np.where(nz)
        bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None
        passed = (list(a.shape) == [640, 640, 3] and nb > 0 and bbox is not None
                  and bbox[0] >= 80 and bbox[2] <= 559)
        ok = ok and passed
        rows.append(dict(case=name, frames=frames, shape=list(a.shape),
                         nonblack=nb, bbox=bbox, pass_=passed))
    (EV / "output_paths.json").write_text(
        json.dumps({"all_pass": ok, "cases": rows}, indent=2))
    print("output_paths", ok, len(rows))
    return ok


if __name__ == "__main__":
    checks = {
        "geometry": verify_geometry,
        "xrgb": verify_xrgb,
        "pointer": verify_pointer_formula,
        "logical": verify_logical_invariance,
        "fallback": verify_fallback,
        "paths": verify_output_paths,
    }
    wanted = sys.argv[1:] or list(checks)
    results = {name: checks[name]() for name in wanted}
    print(json.dumps(results, indent=2))
    sys.exit(0 if all(results.values()) else 1)
