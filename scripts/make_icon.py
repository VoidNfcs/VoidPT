"""Generate the polished VoidPT brand mark and Windows icon.

The mark is a premium obsidian tile with a glass-rimmed, gradient V monogram
and a small emerald live-status spark. Everything is rendered at 2x and
downscaled with Lanczos for crisp Windows icons.

Outputs:
    assets/logo.png             1024 px master (transparent corners)
    assets/logo-256.png         256 px preview for README/GitHub
    src/assets/voidpt_preview.png  1024 px preview used by the project
    src/assets/voidpt.ico        multi-size Windows application icon
    web/app/icon.png            Next.js app icon
    web/app/favicon.ico         browser favicon
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
SRC_ASSETS = ROOT / "src" / "assets"
WEB_APP = ROOT / "web" / "app"

LOGO = ASSETS / "logo.png"
LOGO_256 = ASSETS / "logo-256.png"
PREVIEW = SRC_ASSETS / "voidpt_preview.png"
ICON = SRC_ASSETS / "voidpt.ico"
WEB_ICON = WEB_APP / "icon.png"
WEB_FAVICON = WEB_APP / "favicon.ico"

S = 1024
SS = 2
W = S * SS
RADIUS = int(W * 0.235)


def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def mix(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    t = clamp(t)
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * t)),
        int(round(c1[1] + (c2[1] - c1[1]) * t)),
        int(round(c1[2] + (c2[2] - c1[2]) * t)),
    )


def mix3(
    c1: tuple[int, int, int],
    c2: tuple[int, int, int],
    c3: tuple[int, int, int],
    t: float,
) -> tuple[int, int, int]:
    t = clamp(t)
    return mix(c1, c2, t / 0.5) if t < 0.5 else mix(c2, c3, (t - 0.5) / 0.5)


def blur(layer: Image.Image, radius: float) -> Image.Image:
    return layer.filter(ImageFilter.GaussianBlur(max(0.1, radius)))


def radial_blob(center: tuple[float, float], radius: float, color: tuple[int, int, int, int]) -> Image.Image:
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    x, y = center
    draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=color)
    return blur(layer, radius * 0.58)


def rounded_mask(size: int, radius: int) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (0, 0, size - 1, size - 1), radius=radius, fill=255
    )
    return mask


def build_background() -> Image.Image:
    # Vertical obsidian gradient.
    strip = Image.new("RGBA", (1, W))
    px = strip.load()
    for y in range(W):
        t = y / (W - 1)
        color = mix3((8, 8, 12), (13, 13, 20), (25, 25, 34), t)
        px[0, y] = (*color, 255)
    background = strip.resize((W, W), Image.Resampling.BILINEAR)

    # Cool ambience in opposing corners.
    background.alpha_composite(radial_blob((W * 0.16, W * 0.10), W * 0.58, (79, 70, 229, 76)))
    background.alpha_composite(radial_blob((W * 0.92, W * 0.88), W * 0.52, (34, 211, 238, 38)))
    background.alpha_composite(radial_blob((W * 0.72, W * 0.06), W * 0.34, (139, 92, 246, 26)))

    # Very fine grain keeps large dark surfaces from looking flat.
    noise = Image.effect_noise((W // 4, W // 4), 22).resize((W, W), Image.Resampling.BILINEAR)
    light = Image.new("RGBA", (W, W), (255, 255, 255, 0))
    light.putalpha(noise.point(lambda v: int(max(0, v - 118) * 0.11)))
    background.alpha_composite(light)
    dark = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    dark.putalpha(noise.point(lambda v: int(max(0, 118 - v) * 0.09)))
    background.alpha_composite(dark)

    # Gentle vignette.
    vignette = Image.new("L", (W, W), 0)
    ImageDraw.Draw(vignette).ellipse(
        (W * 0.03, W * 0.03, W * 0.97, W * 0.97), fill=255
    )
    vignette = blur(vignette, W * 0.12)
    shade = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    shade.putalpha(vignette.point(lambda v: int((255 - v) * 0.20)))
    background.alpha_composite(shade)
    return background


def voidpt_points() -> list[tuple[float, float]]:
    """A bold, rounded V monogram for VoidPT."""
    left = (W * 0.255, W * 0.290)
    vertex = (W * 0.500, W * 0.742)
    right = (W * 0.745, W * 0.290)
    points: list[tuple[float, float]] = []
    steps = 360
    for i in range(steps + 1):
        t = i / steps
        points.append((left[0] + (vertex[0] - left[0]) * t, left[1] + (vertex[1] - left[1]) * t))
    for i in range(1, steps + 1):
        t = i / steps
        points.append((vertex[0] + (right[0] - vertex[0]) * t, vertex[1] + (right[1] - vertex[1]) * t))
    return points


def stroke_mask(points: list[tuple[float, float]], width: float, offset: tuple[float, float] = (0.0, 0.0)) -> Image.Image:
    mask = Image.new("L", (W, W), 0)
    draw = ImageDraw.Draw(mask)
    ox, oy = offset
    shifted = [(x + ox, y + oy) for x, y in points]
    line_width = max(1, int(round(width)))
    radius = line_width / 2

    # The curve is sampled very densely, so stamping round joints is both
    # smoother and more reliable than one enormous jointed polyline.
    for index in range(len(shifted) - 1):
        draw.line((shifted[index], shifted[index + 1]), fill=255, width=line_width)
    for index in range(0, len(shifted), 2):
        x, y = shifted[index]
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=255)
    return mask


def build_symbol_gradient() -> Image.Image:
    size = 256
    small = Image.new("RGBA", (size, size))
    pixels = small.load()
    left = (139, 147, 255)
    right = (34, 211, 238)
    for y in range(size):
        ty = y / (size - 1)
        for x in range(size):
            tx = x / (size - 1)
            color = mix(left, right, tx)
            if ty < 0.52:
                color = mix(color, (240, 247, 255), (0.52 - ty) * 0.14)
            else:
                color = mix(color, (6, 10, 18), (ty - 0.52) * 0.18)
            pixels[x, y] = (*color, 255)
    return small.resize((W, W), Image.Resampling.LANCZOS)


def build_rim() -> Image.Image:
    strip = Image.new("RGBA", (1, W))
    px = strip.load()
    for y in range(W):
        t = y / (W - 1)
        color = mix((255, 255, 255), (124, 140, 255), t * 0.7)
        alpha = int(62 - 24 * t)
        px[0, y] = (*color, alpha)
    gradient = strip.resize((W, W), Image.Resampling.BILINEAR)

    ring = Image.new("L", (W, W), 0)
    ImageDraw.Draw(ring).rounded_rectangle(
        (2, 2, W - 3, W - 3),
        radius=RADIUS,
        outline=255,
        width=max(3, W // 320),
    )
    rim = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    rim.paste(gradient, (0, 0))
    rim.putalpha(ImageChops.multiply(rim.getchannel("A"), ring))
    return rim


def build_status_spark() -> Image.Image:
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    draw = ImageDraw.Draw(layer)
    cx, cy = W * 0.798, W * 0.196
    r = W * 0.024

    layer.alpha_composite(radial_blob((cx, cy), r * 4.2, (52, 211, 153, 48)))
    draw = ImageDraw.Draw(layer)
    draw.ellipse(
        (cx - r * 1.9, cy - r * 1.9, cx + r * 1.9, cy + r * 1.9),
        outline=(110, 231, 183, 34),
        width=max(1, W // 900),
    )
    draw.ellipse((cx - r - 2, cy - r - 2, cx + r + 2, cy + r + 2), fill=(6, 78, 59, 190))
    draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(16, 185, 129, 255))
    draw.ellipse(
        (cx - r * 0.62, cy - r * 0.86, cx + r * 0.36, cy + r * 0.04),
        fill=(110, 231, 183, 255),
    )
    draw.ellipse(
        (cx - r * 0.30, cy - r * 0.62, cx + r * 0.06, cy - r * 0.22),
        fill=(255, 255, 255, 235),
    )
    return layer


def main() -> None:
    points = voidpt_points()
    main_width = W * 0.082

    tile = build_background()
    gradient = build_symbol_gradient()
    main_mask = stroke_mask(points, main_width)

    # Lift the symbol off the tile with a soft floor shadow.
    shadow_mask = stroke_mask(points, main_width * 1.12, (0, W * 0.020))
    shadow_mask = blur(shadow_mask, W * 0.020)
    shadow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    shadow.putalpha(shadow_mask.point(lambda v: int(v * 0.58)))
    tile.alpha_composite(shadow)

    # Broad ambience, then a tighter luminous halo.
    wide_mask = blur(stroke_mask(points, main_width * 2.7), W * 0.050)
    wide = gradient.copy()
    wide.putalpha(wide_mask.point(lambda v: int(v * 0.20)))
    tile.alpha_composite(wide)

    halo_mask = blur(stroke_mask(points, main_width * 1.72), W * 0.026)
    halo = gradient.copy()
    halo.putalpha(halo_mask.point(lambda v: int(v * 0.50)))
    tile.alpha_composite(halo)

    # Dark separation edge so the tube reads cleanly against the glow.
    edge = Image.new("RGBA", (W, W), (4, 5, 10, 0))
    edge.putalpha(
        blur(stroke_mask(points, main_width + W * 0.005), W * 0.002).point(
            lambda v: int(v * 0.55)
        )
    )
    tile.alpha_composite(edge)

    # Main glass tube.
    symbol = gradient.copy()
    symbol.putalpha(main_mask)
    tile.alpha_composite(symbol)

    # Smooth top light and bottom shade, clipped to the tube. The gradient is
    # aligned with the symbol's own vertical range for a clean cylindrical read.
    light_strip = Image.new("L", (1, W))
    dark_strip = Image.new("L", (1, W))
    light_px = light_strip.load()
    dark_px = dark_strip.load()
    tube_top, tube_mid, tube_bottom = 0.240, 0.515, 0.800
    for y in range(W):
        t = y / (W - 1)
        light_value = 0
        dark_value = 0
        if tube_top < t < tube_mid:
            light_value = int(105 * ((tube_mid - t) / (tube_mid - tube_top)) ** 1.2)
        elif tube_mid <= t < tube_bottom:
            dark_value = int(85 * ((t - tube_mid) / (tube_bottom - tube_mid)) ** 1.2)
        light_px[0, y] = light_value
        dark_px[0, y] = dark_value
    light_alpha = ImageChops.multiply(
        main_mask, light_strip.resize((W, W), Image.Resampling.BILINEAR)
    )
    dark_alpha = ImageChops.multiply(
        main_mask, dark_strip.resize((W, W), Image.Resampling.BILINEAR)
    )
    top_light = Image.new("RGBA", (W, W), (238, 246, 255, 0))
    top_light.putalpha(light_alpha)
    tile.alpha_composite(top_light)
    bottom_shade = Image.new("RGBA", (W, W), (4, 7, 14, 0))
    bottom_shade.putalpha(dark_alpha)
    tile.alpha_composite(bottom_shade)

    # Status spark.
    tile.alpha_composite(build_status_spark())

    # Crisp glass rim, then apply the squircle mask.
    tile.alpha_composite(build_rim())
    tile.putalpha(ImageChops.multiply(tile.getchannel("A"), rounded_mask(W, RADIUS)))

    master = tile.resize((S, S), Image.Resampling.LANCZOS)
    preview_256 = master.resize((256, 256), Image.Resampling.LANCZOS)

    for directory in (ASSETS, SRC_ASSETS, WEB_APP):
        directory.mkdir(parents=True, exist_ok=True)

    master.save(LOGO)
    preview_256.save(LOGO_256)
    master.save(PREVIEW)
    master.save(
        ICON,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    preview_256.save(WEB_ICON)

    # A slightly smaller favicon keeps the tabs sharp at 16-48 px.
    favicon = master.resize((64, 64), Image.Resampling.LANCZOS)
    favicon.save(
        WEB_FAVICON,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64)],
    )

    print(f"Wrote {LOGO} ({LOGO.stat().st_size} bytes)")
    print(f"Wrote {LOGO_256} ({LOGO_256.stat().st_size} bytes)")
    print(f"Wrote {PREVIEW} ({PREVIEW.stat().st_size} bytes)")
    print(f"Wrote {ICON} ({ICON.stat().st_size} bytes)")
    print(f"Wrote {WEB_ICON} ({WEB_ICON.stat().st_size} bytes)")
    print(f"Wrote {WEB_FAVICON} ({WEB_FAVICON.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
