"""AXR Motion v0.3.5: seamless particle reconstruction of the public GitHub avatar.

No third-party image services, generated faces, external SVG resources or JS.
Pillow decodes the bounded raster; the SVG uses only sampled, colored circles.
"""
from __future__ import annotations

import io
import json
import math
import random
import re
import urllib.error
import urllib.request

import motion

GRID = 48
TILE = 8
MAX_GROUPS = (GRID // TILE)**2
MAX_AVATAR_BYTES = 2_000_000
MAX_EDGE = 1024
DURATION = 12
HOLD_START = .20
HOLD_END = .76
COLOR = re.compile(r"#[0-9a-f]{6}")


def read_bounded(request, limit):
    try:
        with urllib.request.build_opener(motion.NoRedirect()).open(request, timeout=20) as response:
            data = response.read(limit + 1)
    except (urllib.error.URLError, TimeoutError):
        raise RuntimeError("Public avatar request failed") from None
    if not data or len(data) > limit:
        raise ValueError("Invalid avatar response size")
    return data


def public_avatar(login, token=None, reader=read_bounded):
    login = motion.checked_login(login)
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "AXR-Motion/0.3.5",
               "X-GitHub-Api-Version": "2022-11-28"}
    if token:
        headers["Authorization"] = "Bearer " + token
    req = urllib.request.Request(motion.API + "/users/" + login, headers=headers)
    profile = json.loads(reader(req, 200_000))
    if not isinstance(profile, dict) or str(profile.get("login", "")).lower() != login.lower():
        raise ValueError("Unexpected public profile")
    user_id = profile.get("id")
    if type(user_id) is not int or not 0 < user_id < 2**63:
        raise ValueError("Invalid public account ID")
    # Construct the URL from the verified ID; never trust or follow an arbitrary
    # avatar_url field. The API credential must not reach the image host.
    image_req = urllib.request.Request(
        f"https://avatars.githubusercontent.com/u/{user_id}?s=160&v=4",
        headers={"Accept": "image/png,image/jpeg,image/webp", "User-Agent": "AXR-Motion/0.3.5"})
    return sample_avatar(reader(image_req, MAX_AVATAR_BYTES))


def sample_avatar(raw):
    from PIL import Image, ImageOps
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_AVATAR_BYTES:
        raise ValueError("Invalid avatar byte size")
    try:
        with Image.open(io.BytesIO(raw)) as src:
            if src.format not in {"PNG", "JPEG", "WEBP", "GIF"} or not all(0 < v <= MAX_EDGE for v in src.size):
                raise ValueError("Unsupported avatar format or dimensions")
            # Use the first frame of animated avatars. Normalize orientation.
            tile = ImageOps.fit(ImageOps.exif_transpose(src).convert("RGBA"), (GRID, GRID),
                                method=Image.Resampling.LANCZOS)
            return _sample_tile(tile)
    except (OSError, Image.DecompressionBombError):
        raise ValueError("Invalid avatar raster") from None


def _sample_tile(tile):
    points = []
    for row in range(GRID):
        for col in range(GRID):
            nx, ny = (col+.5)/GRID-.5, (row+.5)/GRID-.5
            if nx*nx + ny*ny > .48**2:
                continue
            r, g, b, a = tile.getpixel((col, row))
            if a < 24:
                continue
            points.append((col, row, f"#{r:02x}{g:02x}{b:02x}", a))
    if not points:
        raise ValueError("Avatar has no visible pixels")
    return tuple(points)


def fixture_pixels():
    """Synthetic geometric color sample, never used as the live avatar."""
    points = []
    for row in range(GRID):
        for col in range(GRID):
            x, y = (col+.5)/GRID-.5, (row+.5)/GRID-.5
            if x*x + y*y <= .48**2:
                color = "#e84c65" if abs(x+y*.6) < .14 else "#6c7184" if y > .08 else "#c7cad2"
                points.append((col, row, color, 255))
    return tuple(points)


def _checked_points(pixels):
    if not isinstance(pixels, (list, tuple)) or not 0 < len(pixels) <= GRID*GRID:
        raise ValueError("Invalid particle sample")
    seen = set()
    for col, row, color, a in pixels:
        if (type(col) is not int or type(row) is not int or not 0 <= col < GRID or not 0 <= row < GRID
                or not isinstance(color, str) or not COLOR.fullmatch(color)
                or type(a) is not int or not 24 <= a <= 255 or (col, row) in seen):
            raise ValueError("Invalid particle")
        if ((col+.5)/GRID-.5)**2 + ((row+.5)/GRID-.5)**2 > .48**2:
            raise ValueError("Particle outside circular crop")
        seen.add((col, row))


def render(s, pixels, theme, animated=True, compact=False):
    _checked_points(pixels)
    login = motion.checked_login(s["login"])
    width, height = (360, 172) if compact else (620, 196)
    inset = 16 if compact else 24
    portrait = 136 if compact else 156
    x0, y0 = inset, (height-portrait)/2
    cx, cy = x0+portrait/2, y0+portrait/2
    step = portrait/GRID
    radius = step*.48
    palette = motion.PALETTES[theme]
    bg, fg, muted, rule, accent, soft = palette
    source = "Illustrative fixture. Geometric color sample." if s["demo"] else "Reconstructed from the public GitHub avatar."
    p = motion.svg_start("Avatar particle identity — @" + login,
                         source + f" {len(pixels)} sampled particles.", width, height, palette)
    p[3] = p[3].replace('rx="12"', 'rx="0"')
    if animated:
        p.append('<style>@media(prefers-reduced-motion:reduce){#portrait-final{opacity:1!important}#portrait-motion{display:none!important}}</style>')
    # Static final layer remains visible even if SMIL is unsupported.
    p.append('<g id="portrait-final" opacity="1">')
    if animated:
        p.append('<animate attributeName="opacity" values="0;1;0;0" keyTimes="0;.20;.76;1" calcMode="discrete" dur="12s" repeatCount="indefinite"/>')
    # Reuse exactly the same circle markup in both layers. Omit opaque alpha
    # attributes, round positions to 0.1 logical pixels, and avoid whitespace
    # between circles. This leaves room for the denser sample in the 250KB cap.
    def circle(point):
        col, row, color, a = point
        x, y = x0+(col+.5)*step, y0+(row+.5)*step
        alpha = "" if a == 255 else f' opacity="{a/255:.3f}"'.replace('"0.', '".')
        return f'<circle cx="{f"{x:.1f}".removesuffix(".0")}" cy="{f"{y:.1f}".removesuffix(".0")}" r="{radius:.2f}" fill="{color}"{alpha}/>'

    p.append("".join(circle(point) for point in pixels))
    p.append("</g>")
    if animated:
        p.append('<g id="portrait-motion" class="motion" opacity="0">')
        p.append('<animate attributeName="opacity" values="1;0;1;1" keyTimes="0;.20;.76;1" calcMode="discrete" dur="12s" repeatCount="indefinite"/>')
        # Jitter the cohort boundaries deterministically so moving fragments
        # are not a grid of visible square tiles. Keep the same 36-track cap.
        groups = {}
        for point in pixels:
            col, row = point[:2]
            rng = random.Random(8101+row*GRID+col)
            gx = max(0, min(GRID//TILE-1, (col+rng.randint(-2, 2))//TILE))
            gy = max(0, min(GRID//TILE-1, (row+rng.randint(-2, 2))//TILE))
            groups.setdefault((gx, gy), []).append(point)
        for (gx, gy), members in sorted(groups.items()):
            xs = [x0+(col+.5)*step for col, _, _, _ in members]
            ys = [y0+(row+.5)*step for _, row, _, _ in members]
            tx, ty = sum(xs)/len(xs), sum(ys)/len(ys)
            rng = random.Random(1709+gy*(GRID//TILE)+gx)
            angle = rng.uniform(0, math.tau)
            distance = math.sqrt(rng.random())*portrait*.32
            sx, sy = cx+math.cos(angle)*distance, cy+math.sin(angle)*distance
            # Bound every keyframe to the portrait region, including its
            # particle radius. No movement into the typography or outside SVG.
            margin = radius+.15
            xlo, xhi = x0+margin-min(xs), x0+portrait-margin-max(xs)
            ylo, yhi = y0+margin-min(ys), y0+portrait-margin-max(ys)
            def clamp(x, lo, hi):
                return min(hi, max(lo, x))
            def offset(x, y):
                return (clamp(x, xlo, xhi), clamp(y, ylo, yhi))
            dx, dy = offset(sx-tx, sy-ty)
            if math.hypot(dx, dy) < step*2:
                dx, dy = offset(cx-tx, cy-ty)
            if math.hypot(dx, dy) < step*2:
                dx, dy = offset(-step*4 if tx >= cx else step*4, -step*3 if ty >= cy else step*3)
            # Tangential waypoint adds a curved sweep instead of a straight
            # translation. Independent phase offsets produce staggered motion.
            spin = -1 if (gx+gy)%2 else 1
            mx, my = offset(.48*dx-.26*dy*spin, .48*dy+.26*dx*spin)
            nx, ny = offset(.55*dx+.20*dy*spin, .55*dy-.20*dx*spin)
            arrival = rng.uniform(.145, .18)
            departure = rng.uniform(.77, .80)
            disperse = rng.uniform(.92, .96)
            def pair(x, y):
                return f"{x:.1f} {y:.1f}"
            first = pair(dx, dy)
            values = ";".join((first, pair(mx, my), "0 0", "0 0",
                               pair(nx, ny), first, first))
            times = f"0;{arrival*.45:.3f};{arrival:.3f};{departure:.3f};{(departure+disperse)/2:.3f};{disperse:.3f};1"
            # The first and last keyframes are identical. During the hold,
            # the static layer is visible; SMIL-disabled browsers also show it.
            splines = ".2 .65 .3 1;.2 .7 .3 1;0 0 1 1;.4 0 .65 .8;.2 .6 .3 1;0 0 1 1"
            p.append(f'<g transform="translate({first})"><animateTransform attributeName="transform" type="translate" values="{values}" keyTimes="{times}" calcMode="spline" keySplines="{splines}" dur="{DURATION}s" repeatCount="indefinite"/>')
            p.append("".join(circle(point) for point in members))
            p.append("</g>")
        p.append("</g>")
    left = x0+portrait+(14 if compact else 32)
    right = width-inset
    word = "AXR" if login.lower() == "axrobert" else motion.short(login.upper(), 8)
    word_size = 44 if compact else 64
    if len(word) > 3:
        word_size = min(word_size, int((right-left)/(len(word)*.65)))
    handle = "@" + motion.short(login, 16 if compact else 32)
    p += [motion.text(left, 36 if compact else 40, "AXR / IDENTITY", 11 if compact else 13, accent, weight=700, mono=True),
          motion.text(left, 87 if compact else 103, word, word_size, fg, weight=800, mono=True),
          motion.text(left, 111 if compact else 129, handle, 13 if compact else 17, muted, mono=True),
          motion.line(left, 122 if compact else 142, right, 122 if compact else 142, rule),
          motion.text(left, 140 if compact else 162, str(len(pixels)) + " PARTICLES", 10 if compact else 12, muted, mono=True),
          motion.text(left, 154 if compact else 178, "DEMO SAMPLE" if s["demo"] else "PUBLIC AVATAR", 10 if compact else 12, muted, mono=True),
          "</g></svg>"]
    return "\n".join(p)
