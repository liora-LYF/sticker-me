from pathlib import Path
import json, math, shutil, tempfile, subprocess, hashlib
import numpy as np
from PIL import Image, ImageOps, ImageFilter, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parents[1]
C = json.loads((ROOT / "templates/settings.json").read_text())
L = Image.Resampling.LANCZOS


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(p):
    with Image.open(p) as im:
        return ImageOps.exif_transpose(im).convert("RGBA")


def check_board(im):
    # Require a recurring two-tone pattern on both axes in a corner.
    for x in (0, max(0, im.width - 96)):
        for y in (0, max(0, im.height - 96)):
            z = np.asarray(im.crop((x, y, x + 96, y + 96)), dtype=int)
            tile = z[
                (slice(-20, None) if y else slice(20)),
                (slice(-20, None) if x else slice(20)),
            ]
            if tile[:, :, 3].min() == 255 and np.ptp(tile[:, :, :3], axis=2).mean() < 4:
                g = tile[:, :, 0]
                for n in range(2, 8):
                    if all(
                        np.abs(a[n:] - a[:-n]).mean() > 6
                        and np.abs(a[n:] + a[:-n] - 2 * a.mean()).mean() < 4
                        for a in (g, g.T)
                    ):
                        return True
            g = z[:, :, 0]
            if (
                z[:, :, 3].min() < 250
                or np.ptp(z[:, :, :3], axis=2).mean() > 5
                or g.std() < 2
            ):
                continue
            for n in range(2, 33):
                if all(
                    np.abs(a[n:] - a[:-n]).mean() > 5
                    and np.abs(a[n * 2 :] - a[: -n * 2]).mean() < 2
                    for a in (g, g.T)
                ):
                    return True
    return False


def inspect(p):
    im = read(p)
    a = im.getchannel("A")
    box = a.getbbox()
    with Image.open(p) as f:
        fmt = f.format
        frames = f.n_frames
    return dict(
        format=fmt,
        size=im.size,
        frames=frames,
        bounds=box,
        alpha=a.getextrema(),
        transparent=transparent(im),
        checker=check_board(im),
        contrast=round(ImageStat.Stat(im.convert("L")).stddev[0], 2),
        touches_edge=bool(
            box and (not min(box[:2]) or box[2] == im.width or box[3] == im.height)
        ),
    )


def transparent(im):
    a = im.getchannel("A")
    return (
        a.histogram()[0] > 0.003 * im.width * im.height
        and a.getextrema()[1] > 127
        and any(
            a.getpixel((x, y)) == 0
            for x in (0, im.width - 1)
            for y in (0, im.height - 1)
        )
    )


def square(im, n, pad=0, bg=None):
    require(n > 2 * pad >= 0, "padding")
    out = Image.new("RGBA", (n, n), bg)
    layer = ImageOps.contain(im, (n - 2 * pad,) * 2, L)
    out.alpha_composite(layer, ((n - layer.width) // 2, (n - layer.height) // 2))
    return out


def prepare(im, mask=None, stroke=0):
    if mask:
        m = Image.open(mask).convert("L")
        require(m.size == im.size, "mask size")
        im.putalpha(ImageChops.multiply(im.getchannel("A"), m))
    if stroke:
        require(transparent(im) and 0 < stroke <= 64, "outline requires alpha")
        im = ImageOps.expand(im, stroke + 2)
        a = (
            im.getchannel("A")
            .filter(ImageFilter.MaxFilter(2 * stroke + 1))
            .filter(ImageFilter.GaussianBlur(0.8))
        )
        white = Image.new("RGBA", im.size, "white")
        white.putalpha(a)
        white.alpha_composite(im)
        im = white
    return im


def validate(im, mode):
    require(
        im.getchannel("A").getbbox() and not check_board(im), "empty or checkerboard"
    )
    require(
        (
            transparent(im)
            if mode == "alpha"
            else im.getchannel("A").getextrema()[0] == 255
        ),
        "background mismatch",
    )


def layout(images, bg, gap):
    s = C["cell"]
    require(len(images) == 9 and 0 <= gap < s // 3, "layout")
    out = Image.new("RGBA", (3 * s, 4 * s), bg)
    boxes = [(0, 0, 2), (2, 0, 1), (2, 1, 1)] + [
        (x, y, 1) for y in [2, 3] for x in range(3)
    ]
    for p, (x, y, w) in zip(images, boxes):
        out.alpha_composite(square(read(p), w * s, gap), (x * s, y * s))
    return out.convert("RGB")


def ffmpeg():
    if shutil.which("ffmpeg"):
        return shutil.which("ffmpeg")
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except (ImportError, RuntimeError):
        return None


def imported(p, n):
    size = C["chat"]
    if p.is_dir():
        paths = sorted(p.glob("*.png"))
        require(len(paths) > 1, "need PNG sequence")
        return [square(read(paths[i * len(paths) // n]), size) for i in range(n)]
    if p.suffix.lower() in (".mov", ".mp4", ".webm", ".mkv"):
        require(ffmpeg(), "install FFmpeg")
        with tempfile.TemporaryDirectory() as t:
            subprocess.run(
                [
                    ffmpeg(),
                    "-v",
                    "error",
                    "-i",
                    str(p),
                    "-vf",
                    f"scale={size}:{size}:force_original_aspect_ratio=decrease",
                    "-frames:v",
                    "600",
                    t + "/%04d.png",
                ],
                check=True,
            )
            return imported(Path(t), n)
    with Image.open(p) as f:
        frames = []
        times = []
        for i in range(f.n_frames):
            f.seek(i)
            frames.append(square(f.convert("RGBA"), size))
            times.append(f.info.get("duration") or 80)
        ends = np.cumsum(times)
        return [
            frames[np.searchsorted(ends, i * ends[-1] / n, side="right")]
            for i in range(n)
        ]


def animate(p, effect, n, overlay=None):
    if effect == "import":
        return imported(p, n)
    size = C["chat"]
    base = square(read(p), size)
    frames = []
    if overlay:
        top = square(read(overlay), size)
        require(transparent(top), "overlay needs alpha")
    for i in range(n):
        t = i / n
        u = math.sin(math.pi * t) ** 2
        if overlay:
            frame = base.copy()
            dx, dy = (
                (0, round(-11 * u))
                if effect == "rise"
                else (round(5 * math.sin(4 * math.pi * t) * u), 0)
            )
            frame.alpha_composite(top, (dx, dy))
        elif effect == "focus":
            side = size + round(22 * u)
            frame = base.resize((side, side), L)
            a = (side - size) // 2
            frame = frame.crop((a, a, a + size, a + size))
        else:
            v = math.sin(2 * math.pi * t)
            frame = square(base, size, 18).rotate(
                6 * v if effect == "tilt" else 0,
                Image.Resampling.BICUBIC,
                translate=(0, round(10 - 20 * u) if effect == "bounce" else 0),
            )
        frames.append(frame)
    return frames


def encode(frames, p, fps, limit=None, loop=0):
    # Shared palette, reserve index 255 even if the quantizer maps padding to it.
    sample = Image.new("RGB", (96, 96 * len(frames)))
    for i, f in enumerate(frames):
        sample.paste(f.convert("RGB").resize((96, 96)), (0, i * 96))
    times = [
        10 * (round((i + 1) * 100 / fps) - round(i * 100 / fps))
        for i in range(len(frames))
    ]
    for count in C["colors"]:
        pal = sample.quantize(count)
        colors = pal.getpalette()[: 3 * count]
        colors += colors[:3] * ((256 * 3 - len(colors)) // 3)
        pal.putpalette(colors)
        seq = []
        for f in frames:
            z = np.array(f.convert("RGB").quantize(palette=pal, dither=0))
            z[z >= count] = 0
            z[np.asarray(f)[:, :, 3] < C["threshold"]] = 255
            g = Image.fromarray(z)
            g.putpalette(colors)
            seq.append(g)
        seq[0].save(
            p,
            save_all=True,
            append_images=seq[1:],
            duration=times,
            loop=loop,
            disposal=2,
            transparency=255,
            background=255,
            optimize=False,
        )
        if not limit or p.stat().st_size <= limit:
            return
    raise ValueError("size limit exceeded")


def gifqa(p, mode, limit=None, loop=0):
    size = p.stat().st_size
    require(not limit or size <= limit, "bytes")
    with Image.open(p) as f:
        require(
            f.format == "GIF"
            and f.size == (C["chat"],) * 2
            and f.info.get("loop") == loop,
            "GIF header",
        )
        views = []
        ms = 0
        for i in range(f.n_frames):
            f.seek(i)
            im = f.convert("RGBA")
            validate(im, mode)
            ms += f.info["duration"]
            views.append(np.asarray(im.resize((64, 64)), dtype=float))
        require(1500 <= ms <= 3000 and len(views) >= 2, "duration or frames")
        diff = np.abs(np.diff(views + [views[0]], axis=0)).mean(axis=(1, 2, 3))
        require(diff.max() > 0, "frozen")
        return dict(
            frames=len(views),
            duration_ms=ms,
            effective_fps=round(len(views) * 1000 / ms, 2),
            loop=loop,
            bytes=size,
            seam=round(float(diff[-1]), 3),
            peak=round(float(diff.max()), 3),
        )
