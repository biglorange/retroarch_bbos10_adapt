#!/usr/bin/env python3
"""Offline VMRP/MRP font-pipeline verification and Java-vs-MRP comparison.

Inputs are:
  * the actual deployed `cfunction.ext` text output captured through the host
    Linux VMRP libretro core (240x320 RGB565 output, converted to PPM);
  * the deployed `gb16.uc2` bitmap font;
  * the existing Java FontMatrix Q10 simulation results from
    ../java-font/outputs/sim/metrics.json and ../java-font/proto/.

No Q10 device access, no formal source/build changes, no BAR changes.

The Q10 VMRP QNX core output path (verified from
ra136-adapt/work/src/vmrp-miyooflip/frontends/libretro/libretro.c and the
binary ra136-adapt/cores/vmrp_libretro_qnx.so) is:
  guest 240x320 RGB565 -> QNX core 320x320 letterbox (xoff 40)
  -> RetroArch 1.3.6 GLES2 -> 720x720 panel, 2.25x GL_NEAREST.
This is the same frontend scaling path as the Java core's current default
320x320 output.  The host Linux VMRP core used for capture outputs the native
240x320 guest frame; this script applies the QNX core's documented 320x320
letterbox before simulating the frontend 2.25x nearest upscale.
"""
import csv
import json
import os
import numpy as np
from PIL import Image

HERE = os.path.abspath(os.path.dirname(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
OUT = os.path.join(HERE, "outputs")
GB16_PATH = os.path.join(ROOT, "ra136-adapt", "runtime", "mythroad", "system", "gb16.uc2")
JAVA_METRICS = os.path.join(ROOT, "ra136-adapt", "experiments", "java-font", "outputs", "sim", "metrics.json")
JAVA_PROTO = os.path.join(ROOT, "ra136-adapt", "experiments", "java-font", "proto", "prototype_q10_metrics.json")
JAVA_SIM_IMG = os.path.join(ROOT, "ra136-adapt", "experiments", "java-font", "outputs", "sim", "fontmatrix_ttf_q10_nearest720.png")
JAVA_PROTO_640 = os.path.join(ROOT, "ra136-adapt", "experiments", "java-font", "proto", "outputs", "fontmatrix_hd640.ppm")
JAVA_PROTO_METRICS = os.path.join(ROOT, "ra136-adapt", "experiments", "java-font", "proto", "prototype_q10_metrics.json")


# ---------------------------------------------------------------------------
# Image helpers (metric definitions copied verbatim from java-font/tools/simulate.py)
# ---------------------------------------------------------------------------
def load_rgb(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)


def save_rgb(arr, path):
    Image.fromarray(np.clip(np.rint(arr), 0, 255).astype(np.uint8), "RGB").save(path)


def gray(rgb):
    a = rgb.astype(np.float64)
    return 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]


def resize_nearest(src, W, H):
    h, w = src.shape[:2]
    xs = np.minimum((((np.arange(W) + 0.5) * w / W).astype(np.int64)), w - 1)
    ys = np.minimum((((np.arange(H) + 0.5) * h / H).astype(np.int64)), h - 1)
    return src[ys[:, None], xs[None, :]]


def run_lengths(mask):
    out = []
    n = len(mask)
    i = 0
    while i < n:
        if mask[i]:
            j = i + 1
            while j < n and mask[j]:
                j += 1
            out.append(j - i)
            i = j
        else:
            i += 1
    return out


def metrics(crop, bg=255.0, fg=0.0):
    """Same coverage/edge-ramp metrics as the Java investigation."""
    lum = gray(crop)
    contrast = abs(fg - bg)
    cover = np.clip(np.abs(lum - bg) / contrast, 0.0, 1.0)
    ink = cover > 0.03
    n_ink = int(ink.sum())
    if n_ink == 0:
        return {"ink_px": 0}
    mid = (cover >= 0.10) & (cover <= 0.90)
    core = cover >= 0.90
    runs = []
    for arr in (cover, cover.T):
        for row in arr:
            m = (row > 0.12) & (row < 0.88)
            runs.extend(run_lengths(m))
    gy, gx = np.gradient(lum)
    grad = np.sqrt(gx * gx + gy * gy) / contrast
    ramp = []
    for arr in (cover, cover.T):
        for row in arr:
            run = []
            for v in row:
                if v > 0.03:
                    run.append(float(v))
                elif run:
                    idx = next((i for i, x in enumerate(run) if x >= 0.90), len(run))
                    ramp.append(idx + 1)
                    ridx = next((i for i, x in enumerate(reversed(run)) if x >= 0.90), len(run))
                    ramp.append(ridx + 1)
                    run = []
            if run:
                idx = next((i for i, x in enumerate(run) if x >= 0.90), len(run))
                ramp.append(idx + 1)
                ridx = next((i for i, x in enumerate(reversed(run)) if x >= 0.90), len(run))
                ramp.append(ridx + 1)
    return {
        "ink_px": n_ink,
        "ink_frac": round(n_ink / ink.size, 5),
        "mean_cover_ink": round(float(cover[ink].mean()), 4),
        "core_frac_ink": round(float(core[ink].sum() / n_ink), 4),
        "mid_frac_ink": round(float(mid[ink].sum() / n_ink), 4),
        "grad_rms": round(float(np.sqrt((grad[ink] ** 2).mean())) if n_ink else 0.0, 4),
        "mid_run_px_mean": round(float(np.mean(runs)) if runs else 0.0, 3),
        "mid_run_px_p90": round(float(np.percentile(runs, 90)) if runs else 0.0, 3),
        "edge_ramp_px_mean": round(float(np.mean(ramp)) if ramp else 0.0, 2),
        "edge_ramp_px_p90": round(float(np.percentile(ramp, 90)) if ramp else 0.0, 2),
    }


def roi_screen(rect, game_x, game_y, scale_x, scale_y):
    import math
    x0, y0, x1, y1 = rect
    return (int(math.floor(game_x + x0 * scale_x)),
            int(math.floor(game_y + y0 * scale_y)),
            int(math.ceil(game_x + x1 * scale_x)),
            int(math.ceil(game_y + y1 * scale_y)))


# ---------------------------------------------------------------------------
# MRP gb16.uc2 renderer: exact copy of the runtime's 16x16 1bpp path
# ---------------------------------------------------------------------------
def load_gb16(path=GB16_PATH):
    data = open(path, "rb").read()
    assert len(data) == 65536 * 32, len(data)
    return data


def glyph16(data, ch):
    code = ord(ch) if isinstance(ch, str) else int(ch)
    off = code * 32
    rows = [int.from_bytes(data[off + i * 2:off + i * 2 + 2], "big") for i in range(16)]
    return np.array([[1 if r & (1 << (15 - c)) else 0 for c in range(16)] for r in rows], dtype=np.uint8)


def char_advance(ch):
    return 8 if ord(ch) < 128 else 16


def draw_mrp_text(frame, data, text, x, y, rgb):
    """Draw 1-bit glyphs with _DrawPoint semantics: opaque foreground only."""
    for ch in text:
        g = glyph16(data, ch)
        adv = char_advance(ch)
        for iy in range(16):
            for ix in range(adv):
                if g[iy, ix]:
                    yy, xx = y + iy, x + ix
                    if 0 <= yy < frame.shape[0] and 0 <= xx < frame.shape[1]:
                        frame[yy, xx] = rgb
        x += adv


def make_mrp_fontmatrix_240(data):
    """Same MEDIUM-line strings/positions as FontMatrix.java, drawn with the
    MRP runtime's fixed 16px gb16.uc2 1bpp font on white background."""
    frame = np.full((320, 240, 3), 255, dtype=np.uint8)
    draw_mrp_text(frame, data, "字体清晰Ab12,.", 8, 50, (0, 0, 0))
    draw_mrp_text(frame, data, "开启音乐?是否", 8, 70, (0, 0, 0))
    return frame


def letterbox_320_from_240(game240):
    src = np.zeros((320, 320, 3), dtype=np.uint8)
    src[:, 40:280, :] = game240
    return src


def verify_text_exact(frame, data, text, x, y, ink_mask_fn, advance_map=None):
    mismatches = 0
    total_bits = 0
    cx = x
    for ch in text:
        adv = char_advance(ch) if advance_map is None else advance_map(ch)
        g = glyph16(data, ch)[:, :adv]
        sub = ink_mask_fn(frame[y:y + 16, cx:cx + adv]).astype(np.uint8)
        mismatches += int((sub != g).sum())
        total_bits += int(sub.size)
        cx += adv
    return {"text": text, "x": x, "y": y, "glyph_bits": total_bits, "mismatched_bits": mismatches, "exact": mismatches == 0}


def main():
    data = load_gb16()
    report = {"verification": {}, "metrics": {}, "captures": {}}

    # 1. Controlled MRP gb16 fixture with the same MEDIUM strings as FontMatrix.
    mrp240 = make_mrp_fontmatrix_240(data)
    save_rgb(mrp240, os.path.join(OUT, "mrp_fontmatrix_hard_240.png"))
    mrp320 = letterbox_320_from_240(mrp240)
    save_rgb(mrp320, os.path.join(OUT, "mrp_fontmatrix_hard_320.png"))
    mrp720 = resize_nearest(mrp320, 720, 720)
    save_rgb(mrp720, os.path.join(OUT, "mrp_fontmatrix_hard_q10_720.png"))
    for name, rect in [("med_dark", (6, 48, 130, 68)), ("med_line2", (6, 68, 130, 88))]:
        x0, y0, x1, y1 = roi_screen(rect, 40 * 720 / 320.0, 0, 2.25, 2.25)
        m = metrics(mrp720[y0:y1, x0:x1], bg=255.0, fg=0.0)
        m["roi"] = [x0, y0, x1, y1]
        m["scheme"] = "gb16.uc2 16x16 1bpp hard pixels, 320x320 letterbox -> 720x720 GL_NEAREST 2.25x"
        report["metrics"]["mrp_gb16_hard__" + name] = m

    # 2. Verify captured real MRP frames against gb16.uc2 bitmaps.
    asm = load_rgb(os.path.join(OUT, "asm_320.ppm"))
    asm_on = lambda crop: (crop.sum(axis=2) > 0)
    asm_checks = [
        verify_text_exact(asm, data, "hello LittleEndian!", 0, 0, asm_on),
        verify_text_exact(asm, data, "65539 * 65539 = 65542", 0, 22, asm_on),
        verify_text_exact(asm, data, "hello cLittleEndian!", 0, 100, asm_on),
    ]
    red_on = lambda crop: ((crop[..., 0] == 255) & (crop[..., 1] == 0) & (crop[..., 2] == 0))
    asm_checks.append(verify_text_exact(asm, data, "code=5001, p0=2808188, p1=0", 0, 50, red_on))
    report["verification"]["asm_mrp_lines"] = asm_checks
    report["verification"]["asm_unique_colors"] = len(set(map(tuple, asm.reshape(-1, 3).tolist())))

    prompt = load_rgb(os.path.join(OUT, "gs2_prompt_320.ppm"))
    white_on = lambda crop: (crop.max(axis=2) > 0)
    prompt_checks = [
        verify_text_exact(prompt, data, "是否开启声音?", 68, 152, white_on),
        verify_text_exact(prompt, data, "开启", 5, 299, white_on),
        verify_text_exact(prompt, data, "关闭", 203, 299, white_on),
    ]
    report["verification"]["gs2_prompt_lines"] = prompt_checks
    report["verification"]["gs2_prompt_unique_colors"] = len(set(map(tuple, prompt.reshape(-1, 3).tolist())))

    prompt320 = letterbox_320_from_240(prompt)
    prompt720 = resize_nearest(prompt320, 720, 720)
    save_rgb(prompt720, os.path.join(OUT, "gs2_prompt_q10_720.png"))
    x0, y0, x1, y1 = roi_screen((68, 152, 196, 168), 40 * 720 / 320.0, 0, 2.25, 2.25)
    m = metrics(prompt720[y0:y1, x0:x1], bg=0.0, fg=255.0)
    m["roi"] = [x0, y0, x1, y1]
    m["scheme"] = "real gs2_prompt_320 capture, 320x320 letterbox -> 720x720 GL_NEAREST 2.25x"
    report["metrics"]["mrp_actual_gs2_prompt"] = m

    # 3. Load Java comparison metrics.
    jd = json.load(open(JAVA_METRICS))
    jt = jd["roi_metrics"]["fontmatrix_ttf__q10_nearest720"]["metrics"]
    jm = jd["roi_metrics"]["fontmatrix_mono__q10_nearest720"]["metrics"]
    jb = jd["roi_metrics"]["fontmatrix_builtin__q10_nearest720"]["metrics"] \
        if "fontmatrix_builtin__q10_nearest720" in jd["roi_metrics"] else None
    proto = json.load(open(JAVA_PROTO))["fontmatrix"]

    # 4. Flatten comparison table.
    rows = []
    def add_row(variant, family, roi, m, note):
        rows.append({
            "variant": variant, "family": family, "roi": roi,
            "ink_px": m.get("ink_px"), "core_frac_ink": m.get("core_frac_ink"),
            "mid_frac_ink": m.get("mid_frac_ink"), "mean_cover_ink": m.get("mean_cover_ink"),
            "grad_rms": m.get("grad_rms"), "mid_run_px_mean": m.get("mid_run_px_mean"),
            "mid_run_px_p90": m.get("mid_run_px_p90"),
            "edge_ramp_px_mean": m.get("edge_ramp_px_mean"),
            "edge_ramp_px_p90": m.get("edge_ramp_px_p90"), "note": note,
        })

    add_row("java_ttf_medium_default", "Java TTF auto (8bpp AA, em=12)", "med_dark", jt["med_dark"],
            "actual default Q10 path: core 320x320 -> 720x720 2.25x nearest")
    add_row("java_ttf_medium_default", "Java TTF auto (8bpp AA, em=12)", "med_line2", jt["med_line2"],
            "same string as MRP fixture line2: 开启音乐?是否")
    add_row("java_ttf_small_default", "Java TTF auto (8bpp AA, em=10)", "small_dark", jt["small_dark"],
            "actual default Q10 path")
    add_row("java_ttf_large_default", "Java TTF auto (8bpp AA, em=16)", "large_dark", jt["large_dark"],
            "actual default Q10 path")
    if jb is not None:
        add_row("java_builtin_aa_medium_ref", "Java builtin 2bpp AA", "med_dark", jb["med_dark"],
                "reference only, not default Q10 path")
    add_row("java_builtin_1bpp_mono_ref", "Java builtin 1bpp mono", "med_dark", jm["med_dark"],
            "reference only: proves 1bpp has core=1, ramp=1 under same 2.25x nearest")
    add_row("java_schemeA_proto", "Java TTF 2x HD prototype (em=24)", "med_dark", proto["med_dark"],
            "host HD prototype, 640x640 -> 720x720 1.125x nearest")
    add_row("mrp_gb16_hard", "MRP gb16.uc2 16x16 1bpp", "med_dark",
            report["metrics"]["mrp_gb16_hard__med_dark"],
            "controlled MRP fixture, same string/ROI as FontMatrix MEDIUM line1")
    add_row("mrp_gb16_hard", "MRP gb16.uc2 16x16 1bpp", "med_line2",
            report["metrics"]["mrp_gb16_hard__med_line2"],
            "controlled MRP fixture, same string/ROI as FontMatrix MEDIUM line2")
    add_row("mrp_actual_gs2_prompt", "MRP gb16.uc2 16x16 1bpp", "prompt",
            report["metrics"]["mrp_actual_gs2_prompt"],
            "real captured game frame 是否开启声音?; white on black")

    report["comparison_rows"] = rows
    with open(os.path.join(OUT, "mrp_runtime_verification.json"), "w") as f:
        json.dump(report["verification"], f, ensure_ascii=False, indent=2)
    with open(os.path.join(OUT, "mrp_metrics.json"), "w") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    keys = ["variant", "family", "roi", "ink_px", "core_frac_ink", "mid_frac_ink",
            "mean_cover_ink", "grad_rms", "mid_run_px_mean", "mid_run_px_p90",
            "edge_ramp_px_mean", "edge_ramp_px_p90", "note"]
    with open(os.path.join(OUT, "mrp_metrics.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k) for k in keys})

    # 5. Side-by-side visual crop (720-space, med_dark ROI) if inputs exist.
    crops = []
    labels = []
    try:
        jt_img = load_rgb(JAVA_SIM_IMG)
        x0, y0, x1, y1 = roi_screen((6, 48, 130, 68), 40 * 720 / 320.0, 0, 2.25, 2.25)
        crops.append(jt_img[y0:y1, x0:x1])
        labels.append("Java TTF MEDIUM default (AA, 320->720 2.25x)")
        if os.path.exists(JAVA_PROTO_640):
            p640 = load_rgb(JAVA_PROTO_640)
            p720 = resize_nearest(p640, 720, 720)
            rx = proto["med_dark"]["roi"]
            crops.append(p720[rx[1]:rx[3], rx[0]:rx[2]])
            labels.append("Java scheme A prototype (2x HD, 640->720 1.125x)")
        else:
            labels.append("Java scheme A prototype image unavailable")
        x0, y0, x1, y1 = roi_screen((6, 48, 130, 68), 40 * 720 / 320.0, 0, 2.25, 2.25)
        crops.append(mrp720[y0:y1, x0:x1])
        labels.append("MRP gb16.uc2 16x16 1bpp hard (320->720 2.25x)")
        # Pad all crops to same width/height and stack with 8px separators.
        w = max(c.shape[1] for c in crops)
        h = max(c.shape[0] for c in crops)
        sep = np.zeros((8, w, 3), dtype=np.uint8)
        sep[2:6, :, :] = 200
        panels = []
        for c in crops:
            p = np.zeros((h, w, 3), dtype=np.uint8)
            p[:c.shape[0], :c.shape[1], :] = c
            panels.append(p)
        fig = panels[0]
        for p in panels[1:]:
            fig = np.vstack([fig, sep, p])
        save_rgb(fig, os.path.join(OUT, "java_vs_mrp_med_dark_720.png"))
        report["figure_labels_top_to_bottom"] = labels
        with open(os.path.join(OUT, "mrp_metrics.json"), "w") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
    except Exception as e:
        report["figure_error"] = repr(e)
        with open(os.path.join(OUT, "mrp_metrics.json"), "w") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    # Print a compact summary.
    print("Verification:")
    for c in report["verification"].get("asm_mrp_lines", []) + report["verification"].get("gs2_prompt_lines", []):
        print("  exact=%s mism=%d text=%r at (%d,%d)" % (c["exact"], c["mismatched_bits"], c["text"], c["x"], c["y"]))
    print("  unique colors asm=%s gs2_prompt=%s" % (
        report["verification"].get("asm_unique_colors"), report["verification"].get("gs2_prompt_unique_colors")))
    print("Metrics:")
    for r in rows:
        print("  %-26s %-11s core=%-6s mid=%-6s mean=%-6s ramp=%-5s grad=%s" % (
            r["variant"], r["roi"], r["core_frac_ink"], r["mid_frac_ink"],
            r["mean_cover_ink"], r["edge_ramp_px_mean"], r["grad_rms"]))


if __name__ == "__main__":
    main()
