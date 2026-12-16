#!/usr/bin/env python3
"""AXR Motion v0.1: public GitHub data -> standalone animated SVGs.

Independent of the WakaTime Action. No private repository or event endpoint,
no credentials in output, no JavaScript or external assets in images.
"""
from __future__ import annotations

import argparse
from collections import Counter
import datetime as dt
import html
import json
import os
from pathlib import Path
import re
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

API = "https://api.github.com"
MAX_RESPONSE = 5_000_000
LOGIN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?")
REPO = re.compile(r"[A-Za-z0-9_.-]{1,100}")
KINDS = {"PushEvent", "PullRequestEvent", "IssuesEvent", "ReleaseEvent", "CreateEvent"}
PALETTES = {
    "dark": ("#08090b", "#f4f4f5", "#a1a5ad", "#292b31", "#f04b61", "#6e2635"),
    "light": ("#f8f8f7", "#17181c", "#565a64", "#d8d9dc", "#a71736", "#e7a9b7"),
}
SVG_NS = "{http://www.w3.org/2000/svg}"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def checked_login(login):
    if not isinstance(login, str) or not LOGIN.fullmatch(login):
        raise ValueError("Invalid GitHub login")
    return login


def request_page(path, page, token=None):
    if not re.fullmatch(r"/users/[A-Za-z0-9-]+/(repos|events/public)", path):
        raise ValueError("Only public GitHub endpoints are permitted")
    query = {"per_page": 100, "page": page}
    if path.endswith("/repos"):
        query["type"] = "owner"
        query["sort"] = "full_name"
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "AXR-Motion/0.1",
    }
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(API + path + "?" + urllib.parse.urlencode(query), headers=headers)
    try:
        with urllib.request.build_opener(NoRedirect()).open(request, timeout=20) as response:
            raw = response.read(MAX_RESPONSE + 1)
        if len(raw) > MAX_RESPONSE:
            raise ValueError("GitHub response exceeds the safe size limit")
        items = json.loads(raw)
    except urllib.error.HTTPError as exc:
        raise RuntimeError("GitHub API returned HTTP " + str(exc.code)) from None
    except (urllib.error.URLError, TimeoutError, UnicodeError, json.JSONDecodeError):
        raise RuntimeError("GitHub API request failed; no preview published") from None
    if not isinstance(items, list) or len(items) > 100:
        raise ValueError("Unexpected GitHub response")
    return items


def collect(login, token=None, reader=request_page):
    login = checked_login(login)
    repos = []
    for page in range(1, 21):
        batch = reader(f"/users/{login}/repos", page, token)
        repos.extend(batch)
        if len(batch) < 100:
            break
    else:
        raise RuntimeError("Repository pagination limit reached; refusing partial totals")
    events = []
    for page in range(1, 4):
        batch = reader(f"/users/{login}/events/public", page, token)
        events.extend(batch)
        if len(batch) < 100:
            break
    return repos, events


def instant(value):
    try:
        if not isinstance(value, str):
            return None
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            return None
        return parsed.astimezone(dt.timezone.utc)
    except ValueError:
        return None


def nonnegative(value):
    return value if type(value) is int and value >= 0 else 0


def normalize(login, repositories, events, now, demo=False):
    checked_login(login)
    if now.tzinfo is None:
        raise ValueError("Timezone-aware timestamp required")
    now = now.astimezone(dt.timezone.utc)
    start = now.date() - dt.timedelta(days=29)
    if not isinstance(repositories, list) or not isinstance(events, list):
        raise ValueError("Expected two public API arrays")
    public = {}
    for row in repositories:
        if not isinstance(row, dict):
            continue
        owner = row.get("owner")
        name = row.get("name")
        if (row.get("private") is not False or row.get("visibility") != "public"
                or not isinstance(owner, dict) or str(owner.get("login", "")).lower() != login.lower()
                or not isinstance(name, str) or not REPO.fullmatch(name)
                or type(row.get("fork")) is not bool or type(row.get("archived")) is not bool):
            continue
        full = login.lower() + "/" + name.lower()
        pushed = instant(row.get("pushed_at"))
        public[full] = {
            "name": name, "fork": row["fork"], "archived": row["archived"],
            "stars": nonnegative(row.get("stargazers_count")),
            "language": row.get("language"),
            "pushed": pushed.strftime("%Y-%m-%d") if pushed else "",
        }
    days = [start + dt.timedelta(days=i) for i in range(30)]
    counts = Counter()
    pushes = Counter()
    seen = set()
    for event in events:
        if not isinstance(event, dict) or event.get("public") is not True:
            continue
        actor, repo = event.get("actor"), event.get("repo")
        kind, event_id = event.get("type"), event.get("id")
        stamp = instant(event.get("created_at"))
        if (not isinstance(actor, dict) or str(actor.get("login", "")).lower() != login.lower()
                or not isinstance(repo, dict) or not isinstance(repo.get("name"), str)
                or repo["name"].lower() not in public or not isinstance(kind, str) or kind not in KINDS
                or not isinstance(event_id, str) or not event_id or event_id in seen
                or stamp is None or stamp > now or stamp.date() < start):
            continue
        seen.add(event_id)
        counts[stamp.date()] += 1
        if kind == "PushEvent":
            pushes[repo["name"].lower()] += 1
    from motion_topology import language
    inventory = [dict(v, language=language(v["language"]), pushes=pushes[k]) for k,v in public.items()]
    originals = [v for v in inventory if not v["fork"]]
    projects = [v for v in originals if not v["archived"] and v["name"].lower() != login.lower()]
    projects.sort(key=lambda x: (x["pushed"], x["name"].lower()), reverse=True)
    return {
        "login": login, "day": now.date().isoformat(), "demo": bool(demo),
        "public": len(public), "originals": len(originals),
        "forks": sum(v["fork"] for v in public.values()),
        "inventory": sorted(inventory,key=lambda r:r["name"].casefold()),
        "projects": projects[:5], "days": [(d.isoformat(), counts[d]) for d in days],
        "event_count": sum(counts.values()), "push_count": sum(pushes.values()),
        "limited": len(events) >= 300,
    }


def esc(value):
    return html.escape(str(value), quote=True)


def short(value, width=23):
    return value if len(value) <= width else value[:width - 1] + "…"


def svg_start(title, desc, width, height, palette):
    bg, fg, muted, rule, accent, soft = palette
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-labelledby="title desc">',
        f'<title id="title">{esc(title)}</title><desc id="desc">{esc(desc)}</desc>',
        '<style>text{font-family:system-ui,-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif}.mono{font-family:ui-monospace,SFMono-Regular,Consolas,monospace}@media(prefers-reduced-motion:reduce){.motion{display:none}}</style>',
        f'<rect width="{width}" height="{height}" rx="12" fill="{bg}"/>',
        f'<g fill="{fg}">',
    ]


def text(x, y, value, size=16, color=None, anchor="start", weight=400, mono=False):
    attrs = f'x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}"'
    if color:
        attrs += f' fill="{color}"'
    if mono:
        attrs += ' class="mono"'
    return f'<text {attrs}>{esc(value)}</text>'


def line(x1, y1, x2, y2, color, width=1):
    return f'<path d="M{x1} {y1}H{x2}" stroke="{color}" stroke-width="{width}"/>' if y1 == y2 else f'<path d="M{x1} {y1}L{x2} {y2}" stroke="{color}" stroke-width="{width}"/>'


def footer(parts, s, y, muted, rule, label):
    parts.extend([line(24, y - 21, 596, y - 21, rule),
                  text(24, y, label, 11, muted, mono=True),
                  text(596, y, ("DEMO · " if s["demo"] else "UTC · ") + s["day"], 11, muted, "end", mono=True),
                  "</g></svg>"])
    return "\n".join(parts)


def atlas(s, theme, animated=True):
    palette = PALETTES[theme]
    bg, fg, muted, rule, accent, soft = palette
    height = 390
    description = ("Illustrative fixture. " if s["demo"] else "") + (
        f'{s["public"]} public repositories; {s["originals"]} non-forks; {s["forks"]} forks. '
        "Five recently pushed non-fork, non-archived projects, excluding the profile repository."
    )
    p = svg_start("Repository atlas — @" + s["login"], description, 620, height, palette)
    p += [text(24, 32, "AXR / REPOSITORY ATLAS", 12, accent, weight=700, mono=True),
          text(24, 68, "@" + s["login"], 27, weight=700),
          text(596, 67, "PUBLIC INVENTORY", 11, muted, "end", mono=True)]
    for x, n, label in [(24, s["public"], "PUBLIC"), (220, s["originals"], "NON-FORKS"), (416, s["forks"], "FORKS")]:
        p += [text(x, 111, n, 34, weight=700), text(x, 132, label, 12, muted, mono=True)]
    p += [line(24, 146, 596, 146, rule), text(24, 169, "RECENT PROJECTS", 11, muted, mono=True),
          text(596, 169, "LAST PUSH (UTC)", 11, muted, "end", mono=True)]
    if not s["projects"]:
        p.append(text(24, 223, "No eligible public projects", 18, muted))
    for i, row in enumerate(s["projects"]):
        y = 197 + i * 33
        p += [f'<circle cx="30" cy="{y-5}" r="3.5" fill="{accent}"/>',
              text(44, y, short(row["name"]), 17, weight=550),
              line(326, y-5, 451, y-5, rule),
              text(596, y, row["pushed"] or "No date", 13, muted, "end", mono=True)]
        if animated and row["pushes"] > 0:
            duration = max(0.8, 1.8 - min(row["pushes"], 10) * 0.1)
            p.append(f'<circle class="motion" cx="326" cy="{y-5}" r="3" fill="{accent}" opacity="0"><animate attributeName="cx" from="326" to="451" begin="{i*0.2:.1f}s" dur="{duration:.1f}s" repeatCount="1"/><animate attributeName="opacity" values="0;1;1;0" begin="{i*0.2:.1f}s" dur="{duration:.1f}s" repeatCount="1"/></circle>')
    return footer(p, s, 373, muted, rule, "GitHub REST · owned public repositories")


def activity(s, theme, animated=True):
    palette = PALETTES[theme]
    bg, fg, muted, rule, accent, soft = palette
    description = ("Illustrative fixture. " if s["demo"] else "") + (
        f'{s["event_count"]} observed public events, including {s["push_count"]} push events, '
        "on owned public repositories over 30 UTC dates. Not a commit or contribution total."
    )
    p = svg_start("Activity spectrum — @" + s["login"], description, 620, 338, palette)
    p += [text(24, 32, "AXR / ACTIVITY SPECTRUM", 12, accent, weight=700, mono=True),
          text(24, 81, s["event_count"], 36, weight=700),
          text(24, 103, "OBSERVED EVENTS", 12, muted, mono=True),
          text(342, 81, s["push_count"], 36, weight=700),
          text(342, 103, "PUSH EVENTS", 12, muted, mono=True),
          line(24, 116, 596, 116, rule)]
    maximum = max(1, max(n for _, n in s["days"]))
    base, top = 247, 142
    p += [line(24, top, 596, top, rule), line(24, base, 596, base, rule),
          text(596, top-6, "PEAK " + str(max(n for _, n in s["days"])), 11, muted, "end", mono=True)]
    for i, (date, n) in enumerate(s["days"]):
        x = 25 + i * 19
        if n:
            h = round((base-top)*n/maximum, 2)
            y = round(base-h, 2)
            p.append(f'<rect x="{x}" y="{y}" width="14" height="{h}" rx="2" fill="{soft}"/>')
            if animated:
                p.append(f'<rect class="motion" x="{x}" y="{y}" width="14" height="{h}" rx="2" fill="{accent}" opacity="0"><animate attributeName="opacity" values="0;0.9;0" dur="0.8s" begin="{i*0.055:.3f}s" repeatCount="1"/></rect>')
        else:
            p.append(f'<rect x="{x}" y="{base-2}" width="14" height="2" rx="1" fill="{rule}"/>')
        if i in (0, 7, 14, 21, 29):
            p.append(text(x if i != 29 else 596, 266, date[5:], 11, muted, "end" if i == 29 else "start", mono=True))
    note = "30 UTC dates · 300-event API cap reached" if s["limited"] else "30 UTC dates · public feed may be delayed"
    p.append(text(24, 286, note, 11, muted))
    return footer(p, s, 321, muted, rule, "Observed public events · not commit totals")


def validate(svg):
    root = ET.fromstring(svg)
    if root.tag != SVG_NS + "svg" or len(svg) > 250_000:
        raise ValueError("Invalid SVG output")
    for element in root.iter():
        if element.tag in {SVG_NS + "script", SVG_NS + "foreignObject", SVG_NS + "image", SVG_NS + "a"}:
            raise ValueError("External or executable SVG content")
        if any(key.lower().startswith("on") or key.lower().endswith("href") for key in element.attrib):
            raise ValueError("Executable or linked SVG attribute")


def preview_html(include_terrain=False, include_identity=False, include_composition=False, include_avatar=False, include_topology=False):
    pictures = []
    for card in (("avatar",) if include_avatar else ()) + (("composition",) if include_composition else ()) + (("topology",) if include_topology else ()) + (("identity",) if include_identity else ()) + (("atlas", "activity", "terrain") if include_terrain else ("atlas", "activity")):
        mobile = ""
        if card in ("composition", "avatar", "topology"):
            mobile = f'''<source media="(max-width: 480px) and (prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="{card}-compact-dark-static.svg">
<source media="(max-width: 480px) and (prefers-reduced-motion: reduce)" srcset="{card}-compact-light-static.svg">
<source media="(max-width: 480px) and (prefers-color-scheme: dark)" srcset="{card}-compact-dark.svg">
<source media="(max-width: 480px)" srcset="{card}-compact-light.svg">
'''
        pictures.append(f'''<picture>
{mobile}<source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="{card}-dark-static.svg">
<source media="(prefers-reduced-motion: reduce)" srcset="{card}-light-static.svg">
<source media="(prefers-color-scheme: dark)" srcset="{card}-dark.svg">
<img src="{card}-light.svg" alt="AXR {card}, public GitHub data" width="100%">
</picture>''')
    return '''<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AXR Motion preview</title><style>
:root{color-scheme:light dark}body{margin:0;padding:20px 12px;font:16px system-ui;background:Canvas;color:CanvasText}
main{max-width:920px;margin:auto}img{display:block;width:100%;height:auto;margin:14px 0}p{font-size:14px}
</style></head><body><main><h1>AXR Motion / preview</h1>
<p>Preview only. Public GitHub inventory and observed public events; not live streaming.</p>
''' + "\n".join(pictures) + "</main></body></html>"


def generate(s, calendar=None, identity_enabled=False, composition_enabled=False, avatar_pixels=None, avatar_shape="circle", avatar_variants=None, topology_enabled=False):
    output = {}
    for theme in PALETTES:
        for name, renderer in (("atlas", atlas), ("activity", activity)):
            for animated in (True, False):
                filename = f"{name}-{theme}" + ("" if animated else "-static") + ".svg"
                svg = renderer(s, theme, animated)
                validate(svg)
                output[filename] = svg
    if calendar is not None:
        from motion_calendar import terrain
        for theme in PALETTES:
            for animated in (True, False):
                name = f"terrain-{theme}" + ("" if animated else "-static") + ".svg"
                svg = terrain(calendar, theme, animated)
                validate(svg)
                output[name] = svg
    if identity_enabled:
        from motion_identity import identity
        for theme in PALETTES:
            for animated in (True, False):
                name = f"identity-{theme}" + ("" if animated else "-static") + ".svg"
                svg = identity(s["login"], theme, animated)
                validate(svg)
                output[name] = svg
    if composition_enabled:
        if calendar is None:
            raise ValueError("Composition requires public commit terrain")
        from motion_composition import composition
        for theme in PALETTES:
            for animated in (True, False):
                name = f"composition-{theme}" + ("" if animated else "-static") + ".svg"
                svg = composition(s, calendar, theme, animated)
                validate(svg)
                output[name] = svg
                compact_name = f"composition-compact-{theme}" + ("" if animated else "-static") + ".svg"
                compact_svg = composition(s, calendar, theme, animated, compact=True)
                validate(compact_svg)
                output[compact_name] = compact_svg
    if avatar_pixels is not None:
        from motion_avatar import render
        for theme in PALETTES:
            for animated in (True, False):
                for compact in (False, True):
                    name = "avatar" + ("-compact" if compact else "") + f"-{theme}" + ("" if animated else "-static") + ".svg"
                    svg = render(s, avatar_pixels, theme, animated, compact, avatar_shape)
                    validate(svg)
                    output[name] = svg
    if avatar_variants:
        from motion_avatar import render
        for shape, points in avatar_variants.items():
            for theme in PALETTES:
                for animated in (True, False):
                    for compact in (False, True):
                        name = f"avatar-{shape}" + ("-compact" if compact else "") + f"-{theme}" + ("" if animated else "-static") + ".svg"
                        svg = render(s, points, theme, animated, compact, shape)
                        validate(svg)
                        output[name] = svg
    if topology_enabled:
        from motion_topology import render
        for theme in PALETTES:
            for animated in (True, False):
                for compact in (False, True):
                    name = "topology" + ("-compact" if compact else "") + f"-{theme}" + ("" if animated else "-static") + ".svg"
                    svg = render(s, theme, animated, compact)
                    validate(svg)
                    output[name] = svg
    output["preview.html"] = preview_html(calendar is not None, identity_enabled, composition_enabled, avatar_pixels is not None, topology_enabled)
    return output


def publish(output, directory):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=directory) as stage:
        for name, data in output.items():
            (Path(stage) / name).write_text(data, encoding="utf-8")
        for name in output:
            os.replace(Path(stage) / name, directory / name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--login", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--fixture", type=Path, help="Offline illustrative data; visibly marked DEMO")
    parser.add_argument("--commit-terrain", action="store_true", help="Add public-only GraphQL commit terrain (requires token in live mode)")
    parser.add_argument("--identity", action="store_true", help="Add procedural typographic identity")
    parser.add_argument("--composition", action="store_true", help="Add compact integrated profile composition")
    parser.add_argument("--avatar", action="store_true", help="Add public avatar particle reconstruction (Pillow required)")
    parser.add_argument("--avatar-shape", choices=("circle","square","rounded"), default="circle")
    parser.add_argument("--avatar-variants", action="store_true", help="Generate all three crop variants")
    parser.add_argument("--topology", action="store_true")
    args = parser.parse_args()
    try:
        login = checked_login(args.login)
        if args.fixture:
            data = json.loads(args.fixture.read_text(encoding="utf-8"))
            now = instant(data["now"])
            if now is None:
                raise ValueError("Invalid fixture timestamp")
            repos, events = data["repos"], data["events"]
        else:
            now = dt.datetime.now(dt.timezone.utc)
            repos, events = collect(login, os.environ.get("GITHUB_TOKEN"))
        snapshot = normalize(login, repos, events, now, demo=bool(args.fixture))
        calendar = None
        if args.commit_terrain:
            from motion_calendar import fixture, parse_response, query_public_commits
            calendar = (parse_response(login, fixture(login), now, demo=True) if args.fixture
                        else query_public_commits(login, now, os.environ.get("GITHUB_TOKEN")))
        pixels = None
        variants = None
        if args.avatar:
            from motion_avatar import fixture_pixels, public_avatar
            pixels = fixture_pixels("square") if args.fixture else public_avatar(login, os.environ.get("GITHUB_TOKEN"), shape="square")
            from motion_avatar import inside, SHAPES
            variants = {shape: tuple(p for p in pixels if inside(p[0],p[1],shape)) for shape in SHAPES} if args.avatar_variants else None
            pixels = tuple(p for p in pixels if inside(p[0],p[1],args.avatar_shape))
        files = generate(snapshot, calendar, args.identity, args.composition, pixels, args.avatar_shape, variants, args.topology)
        publish(files, args.output)
    except (RuntimeError, ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1, "AXR Motion: generation failed (" + type(exc).__name__ + "); existing files not intentionally replaced.\n")
    print(f"AXR Motion: {len(files)-1} validated SVGs and preview.html generated.")


if __name__ == "__main__":
    main()
