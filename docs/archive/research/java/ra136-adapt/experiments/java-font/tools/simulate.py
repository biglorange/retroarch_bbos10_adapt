#!/usr/bin/env python3
"""Offline Q10 display simulation and font-clarity comparison.

All inputs are offline captures from the same nano_j2me source as the Q10
core.  No device connection, no source modification, no formal build dir is
touched.  The Q10 frontend path modelled here is:
  320x320 RGB565 libretro frame -> RetroArch 1.3.6 GLES2 -> 720x720 panel,
  aspect 1:1, GL_NEAREST (video_smooth=false, no shader), scale = 2.25x.
"""
import os, json, math, csv
import numpy as np
from PIL import Image

E = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BASE = os.path.join(E, "outputs", "base320")
HD = os.path.join(E, "outputs", "hd")
OUT = os.path.join(E, "outputs", "sim")
os.makedirs(OUT, exist_ok=True)

def load_rgb(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.uint8)

def save_rgb(arr, path):
    Image.fromarray(np.clip(np.rint(arr), 0, 255).astype(np.uint8), "RGB").save(path)

def gray(rgb):
    a = rgb.astype(np.float64)
    return 0.299*a[...,0] + 0.587*a[...,1] + 0.114*a[...,2]

def resize_nearest(src, W, H):
    h, w = src.shape[:2]
    xs = np.minimum((((np.arange(W) + 0.5) * w / W).astype(np.int64)), w - 1)
    ys = np.minimum((((np.arange(H) + 0.5) * h / H).astype(np.int64)), h - 1)
    return src[ys[:, None], xs[None, :]]

def resize_linear(src, W, H):
    """OpenGL-style bilinear sampling with clamp-to-edge; pixel centres at i+0.5."""
    a = src.astype(np.float64)
    h, w = a.shape[:2]
    fx = (np.arange(W) + 0.5) * w / W - 0.5
    fy = (np.arange(H) + 0.5) * h / H - 0.5
    x0 = np.floor(fx).astype(np.int64); y0 = np.floor(fy).astype(np.int64)
    tx = (fx - x0)[None, :, None]
    ty = (fy - y0)[:, None, None]
    def cl(v, n): return np.clip(v, 0, n - 1)
    x1 = cl(x0 + 1, w); y1 = cl(y0 + 1, h); x0 = cl(x0, w); y0 = cl(y0, h)
    top = (1-tx)*a[y0[:,None], x0[None,:]] + tx*a[y0[:,None], x1[None,:]]
    bot = (1-tx)*a[y1[:,None], x0[None,:]] + tx*a[y1[:,None], x1[None,:]]
    return np.clip((1-ty)*top + ty*bot, 0, 255)

def resize_lanczos(src, W, H):
    im = Image.fromarray(src, "RGB")
    return np.asarray(im.resize((W, H), Image.Resampling.LANCZOS), dtype=np.uint8)

def crop_game_320(src320):
    # libretro letterbox: 240x320 game area centred in 320x320 (x=40..279)
    return src320[:, 40:280, :]

def place_game_on_q10(game, out_w=720, out_h=720, filt="nearest", out=None):
    """Scale a 240x320 (or any game aspect) image to full-height 3:4 area,
    centred in an out_w x out_h panel, black elsewhere (RetroArch 1:1 viewport)."""
    if out is None:
        out = np.zeros((out_h, out_w, 3), dtype=np.uint8)
    # 3:4 content fitting the panel height: width = out_h*3/4
    gw = int(round(out_h * 3.0 / 4.0))
    x0 = (out_w - gw) // 2
    if filt == "nearest":
        r = resize_nearest(game, gw, out_h)
    elif filt == "linear":
        r = resize_linear(game, gw, out_h)
    else:
        r = resize_lanczos(game, gw, out_h)
    out[:, x0:x0+gw, :] = r.astype(np.uint8)
    return out, x0, gw, out_h

# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------
def run_lengths(mask):
    out = []
    n = len(mask); i = 0
    while i < n:
        if mask[i]:
            j = i + 1
            while j < n and mask[j]: j += 1
            out.append(j - i); i = j
        else:
            i += 1
    return out

def metrics(crop, bg=255.0, fg=0.0):
    """Clarity metrics for a text ROI.  `cover` is 0 at background, 1 at full ink."""
    lum = gray(crop)
    contrast = abs(fg - bg)
    cover = np.clip(np.abs(lum - bg) / contrast, 0.0, 1.0)
    ink = cover > 0.03
    n_ink = int(ink.sum())
    if n_ink == 0:
        return {"ink_px": 0}
    mid = (cover >= 0.10) & (cover <= 0.90)
    core = cover >= 0.90
    # intermediate run lengths across rows and columns (physical pixels)
    runs = []
    for arr in (cover, cover.T):
        for row in arr:
            m = (row > 0.12) & (row < 0.88)
            runs.extend(run_lengths(m))
    # gradient RMS (normalised to full contrast), central difference
    gy, gx = np.gradient(lum)
    grad = np.sqrt(gx*gx + gy*gy) / contrast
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
        "core_frac_ink": round(float(core[ink].mean()), 4),
        "mid_frac_ink": round(float(mid[ink].sum() / n_ink), 4),
        "grad_rms": round(float(np.sqrt((grad[ink] ** 2).mean())) if n_ink else 0.0, 4),
        "mid_run_px_mean": round(float(np.mean(runs)) if runs else 0.0, 3),
        "mid_run_px_p90": round(float(np.percentile(runs, 90)) if runs else 0.0, 3),
        "edge_ramp_px_mean": round(float(np.mean(ramp)) if ramp else 0.0, 2),
        "edge_ramp_px_p90": round(float(np.percentile(ramp, 90)) if ramp else 0.0, 2),
    }

def roi_screen(rect, game_x, game_y, scale_x, scale_y):
    x0, y0, x1, y1 = rect
    return (int(math.floor(game_x + x0*scale_x)),
            int(math.floor(game_y + y0*scale_y)),
            int(math.ceil(game_x + x1*scale_x)),
            int(math.ceil(game_y + y1*scale_y)))

FM_ROIS = [
    ("small_dark", (6, 8, 120, 24), True),
    ("small_line2", (6, 25, 120, 42), True),
    ("med_dark", (6, 48, 130, 68), True),
    ("med_line2", (6, 68, 130, 88), True),
    ("large_dark", (6, 94, 170, 118), True),
    ("large_line2", (6, 118, 170, 142), True),
    ("small_light", (6, 156, 120, 173), False),
    ("med_light", (6, 173, 130, 192), False),
]

def measure_fontmatrix(img, game_x, game_y, sx, sy):
    res = {}
    for name, rect, dark_on_light in FM_ROIS:
        x0, y0, x1, y1 = roi_screen(rect, game_x, game_y, sx, sy)
        crop = img[y0:y1, x0:x1]
        m = metrics(crop, bg=255.0 if dark_on_light else 0.0,
                    fg=0.0 if dark_on_light else 255.0)
        m["roi"] = [x0, y0, x1, y1]
        res[name] = m
    return res

def measure_star(img, game_x, game_y, sx, sy):
    # Star frame 600 has text on black: white/grey/colored text, bg=black.
    x0 = int(round(game_x)); x1 = int(round(game_x + 240*sx))
    y0 = int(round(game_y)); y1 = int(round(game_y + 320*sy))
    crop = img[y0:y1, x0:x1]
    # game area only; black bars excluded; bg=0.  Coloured text is measured by
    # max-channel luminance distance, still a valid edge/coverage proxy.
    rgb = crop.astype(np.float64)
    lum = rgb.max(axis=2)
    cover = np.clip(lum / 255.0, 0, 1)
    ink = cover > 0.03
    if not ink.any():
        return {"ink_px": 0}
    mid = (cover >= 0.10) & (cover <= 0.90); core = cover >= 0.90
    runs = []
    for arr in (cover, cover.T):
        for row in arr:
            runs.extend(run_lengths((row > 0.12) & (row < 0.88)))
    gy, gx = np.gradient(lum)
    grad = np.sqrt(gx*gx + gy*gy) / 255.0
    ramp = []
    for arr in (cover, cover.T):
        for row in arr:
            run = []
            for v in row:
                if v > 0.03:
                    run.append(float(v))
                elif run:
                    ramp.append(next((i for i, x in enumerate(run) if x >= 0.90), len(run)) + 1)
                    ramp.append(next((i for i, x in enumerate(reversed(run)) if x >= 0.90), len(run)) + 1)
                    run = []
            if run:
                ramp.append(next((i for i, x in enumerate(run) if x >= 0.90), len(run)) + 1)
                ramp.append(next((i for i, x in enumerate(reversed(run)) if x >= 0.90), len(run)) + 1)
    return {
        "ink_px": int(ink.sum()),
        "mean_cover_ink": round(float(cover[ink].mean()), 4),
        "core_frac_ink": round(float(core[ink].sum() / ink.sum()), 4),
        "mid_frac_ink": round(float(mid[ink].sum() / ink.sum()), 4),
        "grad_rms": round(float(np.sqrt((grad[ink]**2).mean())), 4),
        "mid_run_px_mean": round(float(np.mean(runs)) if runs else 0.0, 3),
        "edge_ramp_px_mean": round(float(np.mean(ramp)) if ramp else 0.0, 2),
    }

# ---------------------------------------------------------------------------
# Build variants and compare
# ---------------------------------------------------------------------------
results = {}

def record(tag, data, extra=None):
    results[tag] = {"metrics": data}
    if extra: results[tag].update(extra)

# 1. Fixture base images in 320x320 letterboxed libretro output.
for base_name in ["fontmatrix_ttf", "fontmatrix_builtin", "fontmatrix_mono"]:
    src = load_rgb(os.path.join(BASE, base_name + "_320.ppm"))
    save_rgb(src, os.path.join(OUT, base_name + "_source320.png"))
    record(base_name + "__source320",
           measure_fontmatrix(src, 40, 0, 1.0, 1.0),
           {"scheme": "core 320x320 output (240x320 game area at x=40), native pixels",
            "game_x": 40, "scale": 1.0})
    # Q10 actual path: full 320x320 -> 720x720 GL_NEAREST, scale 2.25.
    q_near = resize_nearest(src, 720, 720)
    save_rgb(q_near, os.path.join(OUT, base_name + "_q10_nearest720.png"))
    record(base_name + "__q10_nearest720",
           measure_fontmatrix(q_near, 40*720/320.0, 0, 720/320.0, 720/320.0),
           {"scheme": "320x320 -> 720x720 GL_NEAREST (2.25x, actual Q10 path)",
            "game_x": 0, "scale": 2.25})
    q_lin = resize_linear(src, 720, 720)
    save_rgb(q_lin, os.path.join(OUT, base_name + "_q10_linear720.png"))
    record(base_name + "__q10_linear720",
           measure_fontmatrix(q_lin, 40*720/320.0, 0, 720/320.0, 720/320.0),
           {"scheme": "320x320 -> 720x720 GL_LINEAR (counterfactual video_smooth=true)",
            "game_x": 0, "scale": 2.25})
    # Integer 2x: 320x320 -> 640x640 centred in 720x720 (video_scale_integer=true).
    i2 = np.zeros((720, 720, 3), dtype=np.uint8)
    i2[40:680, 40:680, :] = resize_nearest(src, 640, 640)
    save_rgb(i2, os.path.join(OUT, base_name + "_q10_int2x720.png"))
    record(base_name + "__q10_int2x720",
           measure_fontmatrix(i2, 40 + 40*2.0, 40, 640/320.0, 640/320.0),
           {"scheme": "320x320 -> 640x640 GL_NEAREST (2x integer), centred in 720x720",
            "game_x": 0, "scale": 2.0})
    # Multi-step: 320 -> 480 (1.5x) -> 720 (1.5x) GL_NEAREST.
    m1 = resize_nearest(src, 480, 480)
    m2 = resize_nearest(m1, 720, 720)
    save_rgb(m2, os.path.join(OUT, base_name + "_q10_multistep720.png"))
    record(base_name + "__q10_multistep720",
           measure_fontmatrix(m2, 40*720/320.0, 0, 720/320.0, 720/320.0),
           {"scheme": "320 -> 480 -> 720 GL_NEAREST (two 1.5x scales)",
            "game_x": 0, "scale": 2.25})
    # Output resolution sweep from the same 320x320 source (nearest).
    for W in (720, 1080, 1440):
        out = resize_nearest(src, W, W)
        tag = base_name + f"__res{W}"
        save_rgb(out, os.path.join(OUT, tag + ".png"))
        record(tag, measure_fontmatrix(out, 40*W/320.0, 0, W/320.0, W/320.0),
               {"scheme": f"320x320 -> {W}x{W} GL_NEAREST (scale {W/320.0:.4g}x)",
                "game_x": 0, "scale": W/320.0})
    # Game-only 2x / 3x output (no square letterbox).
    game = crop_game_320(src)
    for W, H in ((480, 640), (720, 960)):
        out = resize_nearest(game, W, H)
        tag = base_name + f"__game{W}x{H}"
        save_rgb(out, os.path.join(OUT, tag + ".png"))
        record(tag, measure_fontmatrix(out, 0, 0, W/240.0, H/320.0),
               {"scheme": f"240x320 game -> {W}x{H} GL_NEAREST ({W/240.0:.4g}x)",
                "game_x": 0, "scale": W/240.0})

# 2. HD rasterization references (CLI --render-scale 1/2/3).
for font in ("ttf", "builtin"):
    for rs in (1, 2, 3):
        p = os.path.join(HD, f"fontmatrix_{font}_{rs}.ppm")
        src = load_rgb(p)
        if rs == 1:
            # native 1x is 240x320 game-only; place in 720x720 at 2.25x (Q10 geometry)
            out, gx, gw, gh = place_game_on_q10(src, 720, 720, "nearest")
            tag = f"hd_{font}_1x_to_q10"
            save_rgb(out, os.path.join(OUT, tag + ".png"))
            record(tag, measure_fontmatrix(out, gx, 0, 720/320.0, 720/320.0),
                   {"scheme": "CLI render-scale 1 (1x raster) -> Q10 720x720 nearest 2.25x",
                    "game_x": gx, "scale": 2.25})
        else:
            # Same target size as source scale: native HD frame vs 1x frame upscaled.
            # 2x target = 480x640 game-only; 3x = 720x960 game-only.
            tag_native = f"hd_{font}_{rs}x_native"
            save_rgb(src, os.path.join(OUT, tag_native + ".png"))
            record(tag_native, measure_fontmatrix(src, 0, 0, rs, rs),
                   {"scheme": f"CLI render-scale {rs} native {240*rs}x{320*rs} (1:1)",
                    "game_x": 0, "scale": rs})
            # Also scale the HD frame into Q10 720x720 geometry (game 540x720).
            if rs == 2:
                scaled = resize_nearest(src, 540, 720)  # 1.125x nearest (real frontend config)
                tag = f"hd_{font}_2x_to_q10_nearest"
            else:
                scaled = resize_lanczos(src, 540, 720)  # 0.75x proxy for direct 2.25x HD
                tag = f"hd_{font}_3x_to_q10_downsample"
            out = np.zeros((720, 720, 3), dtype=np.uint8)
            out[:, 90:630, :] = scaled
            save_rgb(out, os.path.join(OUT, tag + ".png"))
            record(tag, measure_fontmatrix(out, 90, 0, 2.25, 2.25),
                   {"scheme": f"CLI render-scale {rs} -> Q10 540x720 " +
                              ("1.125x nearest" if rs == 2 else "0.75x Lanczos proxy"),
                    "game_x": 90, "scale": 2.25})
            # Low-res 1x scaled to the same target dimensions (isolates raster res only).
            src1 = load_rgb(os.path.join(HD, f"fontmatrix_{font}_1.ppm"))
            low = resize_nearest(src1, 240*rs, 320*rs)
            tag_low = f"hd_{font}_{rs}x_target_lowraster"
            save_rgb(low, os.path.join(OUT, tag_low + ".png"))
            record(tag_low, measure_fontmatrix(low, 0, 0, rs, rs),
                   {"scheme": f"1x raster upscaled {rs}x nearest to same {240*rs}x{320*rs} target",
                    "game_x": 0, "scale": rs})

# 3. Real game (星辰变-四九天劫, frame 600) actual path.
for base_name in ("star600_ttf", "star600_builtin"):
    src = load_rgb(os.path.join(BASE, base_name + "_320.ppm"))
    save_rgb(src, os.path.join(OUT, base_name + "_source320.png"))
    q_near = resize_nearest(src, 720, 720)
    save_rgb(q_near, os.path.join(OUT, base_name + "_q10_nearest720.png"))
    record(base_name + "__q10_nearest720",
           measure_star(q_near, 40*720/320.0, 0, 720/320.0, 720/320.0),
           {"scheme": "actual Q10 path (320x320 -> 720x720 GL_NEAREST 2.25x)"})
    q_lin = resize_linear(src, 720, 720)
    save_rgb(q_lin, os.path.join(OUT, base_name + "_q10_linear720.png"))
    record(base_name + "__q10_linear720",
           measure_star(q_lin, 40*720/320.0, 0, 720/320.0, 720/320.0),
           {"scheme": "counterfactual GL_LINEAR 2.25x"})
    i2 = np.zeros((720, 720, 3), dtype=np.uint8)
    i2[40:680, 40:680, :] = resize_nearest(src, 640, 640)
    record(base_name + "__q10_int2x720",
           measure_star(i2, 40 + 40*2.0, 40, 640/320.0, 640/320.0),
           {"scheme": "integer 2x centred in 720x720"})

# 4. Synthetic 1-px stem, AA stem and stripe (MTF-like) tests.
def make_stems(aa=False):
    src = np.full((320, 320, 3), 255, dtype=np.uint8)
    # game area x logical 0..239 maps to src x=40..279
    # 1-px black stems at logical x=10..13 (four phases mod 4)
    for i, x in enumerate((10, 17, 24, 31)):
        sx = 40 + x
        if aa:
            src[20:120, sx-1, :] = 128
            src[20:120, sx, :] = 0
            src[20:120, sx+1, :] = 128
        else:
            src[20:120, sx, :] = 0
    # 2-px stems at logical x=20,30,40, separate vertical band (not in the
    # 1-px stem analysis rows).
    for x in (20, 30, 40):
        src[130:170, 40+x:40+x+2, :] = 0
    # stripes in a lower band: periods 2,3,4 source px, 40 px wide each
    y0, y1 = 180, 240
    for k, period in enumerate((2, 3, 4)):
        xbase = 40 + 20 + k*60
        for xx in range(60):
            if (xx % period) < max(1, period//2):
                src[y0:y1, xbase+xx, :] = 0
    return src

synth_results = {}
for aa in (False, True):
    kind = "aa" if aa else "binary"
    src = make_stems(aa)
    save_rgb(src, os.path.join(OUT, f"synthetic_{kind}_source320.png"))
    for filt in ("nearest", "linear"):
        out = resize_nearest(src, 720, 720) if filt == "nearest" else resize_linear(src, 720, 720)
        save_rgb(out, os.path.join(OUT, f"synthetic_{kind}_q10_{filt}.png"))
        rgb = out.astype(np.float64)
        lum = rgb.max(axis=2)
        cover = np.clip((255.0 - lum) / 255.0, 0, 1)
        # analyse stems y=20..120 logical => output y=45..270, sample middle rows
        rows = slice(int(25*2.25), int(110*2.25))
        prof = cover[rows, :].mean(axis=0)
        stems = []
        for x in (10, 17, 24, 31):
            cx = (40 + x + 0.5) * 2.25  # output centre
            lo, hi = int(cx-6), int(cx+7)
            seg = prof[lo:hi]
            active = seg > 0.02
            cols = np.where(active)[0]
            if len(cols):
                seg2 = seg[cols[0]:cols[-1]+1]
                stems.append({
                    "src_x": x,
                    "width_gt002": int(len(cols)),
                    "width_gt050": int((seg > 0.5).sum()),
                    "width_gt090": int((seg > 0.9).sum()),
                    "peak": round(float(seg.max()), 3),
                    "integral": round(float(seg.sum()), 3),
                    "profile": [round(float(v),2) for v in seg2],
                })
            else:
                stems.append({"src_x": x, "width_gt002": 0})
        # stripe contrast: measure modulation in each stripe band (period 2/3/4)
        stripes = {}
        for k, period in enumerate((2, 3, 4)):
            xbase = int(round((40 + 20 + k*60) * 2.25))
            seg = lum[int(190*2.25):int(230*2.25), xbase+2:xbase+int(60*2.25)-2].mean(axis=0)
            lo, hi = float(seg.min()), float(seg.max())
            stripes[f"period{period}"] = {
                "min": round(lo, 1), "max": round(hi, 1),
                "modulation": round((hi-lo)/(hi+lo) if (hi+lo) else 0, 4),
                "mean": round(float(seg.mean()), 2),
            }
        synth_results[f"{kind}_{filt}"] = {"stems": stems, "stripes": stripes}

with open(os.path.join(OUT, "metrics.json"), "w") as f:
    json.dump({"roi_metrics": results, "synthetic": synth_results}, f, indent=2)

# Flatten CSV of ROI metrics for easy review.
with open(os.path.join(OUT, "metrics.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["variant", "roi", "ink_px", "core_frac_ink", "mid_frac_ink",
                "mean_cover_ink", "grad_rms", "mid_run_px_mean", "mid_run_px_p90",
                "edge_ramp_px_mean"])
    for var, d in results.items():
        m = d["metrics"]
        rows = [("all", m)] if "ink_px" in m else list(m.items())
        for roi, mm in rows:
            w.writerow([var, roi, mm.get("ink_px"), mm.get("core_frac_ink"),
                        mm.get("mid_frac_ink"), mm.get("mean_cover_ink"),
                        mm.get("grad_rms"), mm.get("mid_run_px_mean"),
                        mm.get("mid_run_px_p90"), mm.get("edge_ramp_px_mean")])

# 5. Pixel mapping table/diagram for 320 -> 720 GL_NEAREST.
xs = (((np.arange(720) + 0.5) * 320 / 720).astype(int))
counts = np.bincount(xs, minlength=320)
runs = []
i = 0
while i < 720:
    j = i + 1
    while j < 720 and xs[j] == xs[i]: j += 1
    runs.append(j - i); i = j
with open(os.path.join(OUT, "mapping_320_to_720.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["output_x0", "output_len_px", "source_x"])
    i = 0
    while i < 720:
        j = i + 1
        while j < 720 and xs[j] == xs[i]: j += 1
        w.writerow([i, j-i, int(xs[i])]); i = j
# sample visual: 320 tall-> 9 rows per 4 source columns block, colour-coded widths
diag = np.zeros((60, 720, 3), dtype=np.uint8)
# show source pixels as 2-col blocks at top, output mapping as bottom
for sx in range(320):
    c = (60, 120, 220) if sx % 2 == 0 else (220, 120, 60)
    # mark boundaries of output runs
for i in range(720):
    sx = xs[i]
    diag[0:20, i, :] = (60, 120, 220) if sx % 2 == 0 else (220, 120, 60)
    # width class colour: 2px run cyan, 3px run orange
# bottom: run lengths
i = 0
while i < 720:
    j = i + 1
    while j < 720 and xs[j] == xs[i]: j += 1
    diag[25:55, i:j, :] = (0, 200, 120) if (j-i) == 2 else ((240, 150, 0) if (j-i) == 3 else (255, 0, 0))
    i = j
save_rgb(diag, os.path.join(OUT, "pixel_mapping_320_to_720.png"))

summary = {
    "mapping_320_to_720": {
        "scale": 720/320,
        "run_len_counts": {str(k): int(v) for k, v in zip(*np.unique(runs, return_counts=True))},
        "min_run": int(min(runs)), "max_run": int(max(runs)),
        "mean_run": round(float(np.mean(runs)), 4),
    }
}
with open(os.path.join(OUT, "summary.json"), "w") as f:
    json.dump(summary, f, indent=2)
print(json.dumps(summary, indent=2))
