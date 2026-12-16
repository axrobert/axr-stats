"""Standalone AXR technology stack card using the Motion design system."""
import argparse
import json
from pathlib import Path
import re
from motion import PALETTES, svg_start, text, line, validate

SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
def render(items, theme="dark"):
    if not isinstance(items, list) or len(items) > 48:
        raise ValueError("Expected at most 48 technologies")
    seen = set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Expected technology object")
        slug, name = item.get("id"), item.get("name")
        if not isinstance(slug, str) or not SLUG.fullmatch(slug) or slug in seen:
            raise ValueError("Invalid or duplicate technology ID")
        if not isinstance(name, str) or not 1 <= len(name) <= 18 or not name.isprintable():
            raise ValueError("Invalid technology name")
        seen.add(slug)
    bg, fg, muted, rule, accent, soft = PALETTES[theme]
    rows = max(1, (len(items)+3)//4)
    height = 122 + rows*62
    p = svg_start("Technology stack", "Declared technologies: " + ", ".join(i["name"] for i in items), 620, height, PALETTES[theme])
    p += [text(24,32,"AXR / TECHNOLOGY STACK",12,accent,weight=700,mono=True),
          text(24,65,"Technologies",26,weight=700),
          text(596,64,str(len(items))+" DECLARED",11,muted,"end",mono=True),
          line(24,80,596,80,rule)]
    for n,item in enumerate(items):
        x,y=24+(n%4)*145, 106+(n//4)*62
        p += [text(x,y,item["name"],13,weight=550),
              text(x,y+19,item["id"][:18],10,muted,mono=True),
              line(x,y+30,x+128,y+30,rule)]
    if not items:
        p.append(text(24,120,"No technologies configured",14,muted))
    p += [line(24,height-32,596,height-32,rule),
          text(24,height-14,"USER-DECLARED STACK",10,muted,mono=True),"</g></svg>"]
    result="\n".join(p)
    validate(result)
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--theme",choices=PALETTES,default="dark")
    args=parser.parse_args()
    if args.config.stat().st_size > 65536:
        parser.error("Configuration too large")
    result=render(json.loads(args.config.read_text(encoding="utf-8")),args.theme)
    args.output.write_text(result,encoding="utf-8")

if __name__=="__main__":
    main()
