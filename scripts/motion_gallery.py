"""Pack and publish only the exact validated real-data gallery assets."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import motion
import motion_stack
import motion_credentials

CARDS = ("avatar", "composition", "topology", "identity", "atlas", "activity", "terrain")
NAMES = tuple(f"{name}-{theme}{suffix}.svg"
              for name in (*CARDS, "composition-compact", "avatar-compact", "avatar-circle", "avatar-circle-compact", "avatar-square", "avatar-square-compact", "avatar-rounded", "avatar-rounded-compact", "topology-compact")
              for theme in ("dark", "light") for suffix in ("", "-static"))


def provenance():
    sha = os.environ.get("GITHUB_SHA", "")
    run = os.environ.get("GITHUB_RUN_ID", "")
    if not re.fullmatch(r"[0-9a-f]{40}", sha) or not re.fullmatch(r"[0-9]+", run):
        raise ValueError("Invalid workflow provenance")
    return sha, run


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checked_assets(root):
    result = {}
    if {p.name for p in root.glob("*.svg")} != set(NAMES):
        raise ValueError("Missing or unexpected gallery SVG files")
    for name in NAMES:
        path = root / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 250_000:
            raise ValueError("Unsafe gallery asset")
        data = path.read_bytes()
        svg = data.decode("utf-8")
        motion.validate(svg)
        element = ET.fromstring(svg)
        if "DEMO ·" in svg or "Illustrative fixture." in svg or "@axrobert" not in svg:
            raise ValueError("Refusing fixture or wrong account")
        if re.search(r"<!DOCTYPE|<!ENTITY|@import|url\s*\(", svg, re.I):
            raise ValueError("External or unsafe SVG resources")
        if name.endswith("-static.svg") and any(e.tag.rsplit("}", 1)[-1].startswith("animate") for e in element.iter()):
            raise ValueError("Animation in static asset")
        result[name] = data
    return result


def picture(name, prefix="assets/"):
    variants = []
    if name in ("composition", "avatar", "topology"):
        for condition, suffix in (
            (" and (prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)", "dark-static"),
            (" and (prefers-reduced-motion: reduce)", "light-static"),
            (" and (prefers-color-scheme: dark)", "dark"), ("", "light")):
            variants.append(f'<source media="(max-width: 480px){condition}" srcset="{prefix}{name}-compact-{suffix}.svg">')
    variants += [
        f'<source media="(prefers-reduced-motion: reduce) and (prefers-color-scheme: dark)" srcset="{prefix}{name}-dark-static.svg">',
        f'<source media="(prefers-reduced-motion: reduce)" srcset="{prefix}{name}-light-static.svg">',
        f'<source media="(prefers-color-scheme: dark)" srcset="{prefix}{name}-dark.svg">',
        f'<img src="{prefix}{name}-light.svg" width="100%" alt="AXR {name} — public GitHub data">']
    return "<picture>\n  " + "\n  ".join(variants) + "\n</picture>"


def pack(root):
    sha, run = provenance()
    assets = checked_assets(root)
    manifest = {"source": sha, "run": run, "generated_utc": dt.datetime.now(dt.timezone.utc).date().isoformat(),
                "sha256": {name: digest(data) for name, data in assets.items()}}
    (root / "gallery-manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def publish(root, dest):
    sha, run = provenance()
    manifest = json.loads((root / "gallery-manifest.json").read_text(encoding="utf-8"))
    assets = checked_assets(root)
    if manifest["source"] != sha or manifest["run"] != run or manifest["sha256"] != {name: digest(data) for name, data in assets.items()}:
        raise ValueError("Manifest mismatch; gallery unchanged")
    date = dt.date.fromisoformat(manifest["generated_utc"]).isoformat()
    desc = f"v0.4.2 · {date} UTC · [Execução validada](https://github.com/axrobert/axr-stats/actions/runs/{run}) · [Código](https://github.com/axrobert/axr-stats/commit/{sha})."
    readme = "# AXR Motion — Visual Lab\n\n" + desc + "\n\nDados públicos de @axrobert. O avatar repete um ciclo de 12 segundos; as estatísticas são atualizadas após validação de alterações no motor, não em streaming.\n\n" + picture("avatar") + "\n\n[Avatar estático escuro](assets/avatar-dark-static.svg) · [Avatar estático claro](assets/avatar-light-static.svg) · [Avatar compacto](assets/avatar-compact-dark.svg)\n\n" + picture("composition") + "\n\n[Compacto escuro](assets/composition-compact-dark.svg) · [Compacto claro](assets/composition-compact-light.svg) · [Estático escuro](assets/composition-dark-static.svg) · [Estático claro](assets/composition-light-static.svg)\n\n## Componentes independentes\n\n"
    readme += "### Formatos do avatar\n\n".replace("\\n","\n")
    for shape in ("circle", "square", "rounded"):
        readme += f"**{shape.title()}** · [Animado escuro](assets/avatar-{shape}-dark.svg) · [Animado claro](assets/avatar-{shape}-light.svg) · [Estático](assets/avatar-{shape}-dark-static.svg) · [Compacto](assets/avatar-{shape}-compact-dark.svg)\n\n"
    for name in CARDS[2:]:
        readme += f"### {name.title()}\n\n" + picture(name) + f"\n\n[Estático escuro](assets/{name}-dark-static.svg) · [Estático claro](assets/{name}-light-static.svg)\n\n"
    readme += motion_stack.markdown() + "\n\n"
    readme += motion_credentials.markdown() + "\n\n"
    readme += "[PR #27](https://github.com/axrobert/axr-stats/pull/27)\n"
    page = '<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AXR Motion</title><style>:root{color-scheme:light dark}body{margin:0;padding:16px 12px;font:16px system-ui;background:Canvas;color:CanvasText}main{max-width:920px;margin:auto}img{display:block;width:100%;height:auto;margin:14px 0}</style><main><h1>AXR Motion</h1><p>Snapshot público: ' + date + ' UTC.</p>' + "\n".join(picture(name) for name in CARDS) + motion_stack.webpage() + motion_credentials.webpage() + "</main></html>"
    page = page.replace("</style>", motion_stack.CSS + motion_credentials.CSS + "</style>", 1)
    # Every check above happens before the first write. The workflow stages
    # these files in a single non-force Git commit after this function succeeds.
    (dest / "assets").mkdir(parents=True, exist_ok=True)
    for name, data in assets.items():
        (dest / "assets" / name).write_bytes(data)
    (dest / "README.md").write_text(readme, encoding="utf-8")
    (dest / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("pack", "publish"))
    parser.add_argument("root", type=Path)
    parser.add_argument("dest", type=Path, nargs="?")
    args = parser.parse_args()
    if args.mode == "pack":
        pack(args.root)
    elif args.dest is None:
        parser.error("publish requires destination")
    else:
        publish(args.root, args.dest)
