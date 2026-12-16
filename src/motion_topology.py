"""Public repository language map. Connections indicate membership, not dependencies."""
from collections import defaultdict
import math
import re
import motion

def language(value):
    return value.strip() if isinstance(value,str) and 0<len(value.strip())<=40 and re.fullmatch(r"[\w .+#()/-]+",value.strip()) else "Not classified"

def groups(s):
    by=defaultdict(list)
    for r in s["inventory"]:
        by[r["language"]].append(r)
    lanes=sorted(by.items(),key=lambda x:(-len(x[1]),x[0].casefold()))
    if len(lanes)>7:
        lanes=lanes[:6]+[("Other languages",[r for _,rs in lanes[6:] for r in rs])]
    return [(name,sorted(rs,key=lambda r:(r["fork"],r["name"].casefold()))) for name,rs in lanes]

def render(s,theme,animated=True,compact=False):
    palette=motion.PALETTES[theme]
    bg,fg,muted,rule,accent,soft=palette
    width=360 if compact else 620
    left=16 if compact else 24
    right=width-left
    cols=8 if compact else 12
    pitch=20 if compact else 24
    start=152 if compact else 230
    remaining=72
    lanes=[]
    for name,rs in groups(s):
        shown=rs[:remaining]
        remaining-=len(shown)
        lanes.append((name,rs,shown,max(34,math.ceil(len(shown)/cols)*pitch+12)))
    omitted=sum(len(rs)-len(shown) for _,rs,shown,_ in lanes)
    height=154+sum(h for _,_,_,h in lanes)+(22 if omitted else 0)+(34 if not lanes else 0)
    desc=("Illustrative fixture. " if s["demo"] else "")+f'{s["public"]} public repositories. Nodes grouped by GitHub primary language; lines are membership, not dependencies. Pulses represent observed public pushes.'
    p=motion.svg_start("Repository topology — @"+s["login"],desc,width,height,palette)
    p[3]=p[3].replace('rx="12"','rx="0"')
    txt,line=motion.text,motion.line
    p += [txt(left,29,"REPOSITORY TOPOLOGY",12 if compact else 15,accent,weight=700,mono=True),
          txt(right,29,"DEMO" if s["demo"] else s["day"][5:]+" UTC",11,muted,"end",mono=True),
          txt(left,66,s["public"],30,fg,weight=700,mono=True),
          txt(left+85,65,"OWNED PUBLIC REPOS",11 if compact else 13,muted,mono=True),
          line(left,82,right,82,rule)]
    y=102
    for name,rs,shown,h in lanes:
        p += [txt(left,y+4,motion.short(name,17 if compact else 25),12 if compact else 15,fg,weight=550),
              txt(right,y+4,len(rs),12,muted,"end",mono=True)]
        for j in range(0,len(shown),cols):
            yy=y+j//cols*pitch
            row=shown[j:j+cols]
            p.append(line(start,yy,start+(len(row)-1)*pitch,yy,rule))
            for i,r in enumerate(row):
                x=start+i*pitch
                color=muted if r["archived"] else accent
                fill=bg if r["fork"] else color
                label=motion.esc(r["name"]+(" · fork" if r["fork"] else " · non-fork")+(" · archived" if r["archived"] else "")+f' · {r["pushes"]} observed pushes')
                p.append(f'<circle cx="{x}" cy="{yy}" r="4.5" fill="{fill}" stroke="{color}" stroke-width="1.3"><title>{label}</title></circle>')
                if animated and r["pushes"]:
                    p.append(f'<circle class="motion" cx="{x}" cy="{yy}" r="6" fill="none" stroke="{accent}" opacity="0"><animate attributeName="r" values="5;8;5" dur="1.4s" begin="{i*.08:.2f}s" repeatCount="2"/><animate attributeName="opacity" values="0;.8;0" dur="1.4s" begin="{i*.08:.2f}s" repeatCount="2"/></circle>')
        y+=h
    if not lanes:
        p.append(txt(left,y+4,"No public repositories",13,muted))
        y+=34
    if omitted:
        p.append(txt(left,y+4,f"{omitted} additional repos included in totals",11,muted))
    fy=height-32
    p += [line(left,fy-15,right,fy-15,rule),
          txt(left,fy,"Solid: non-fork / hollow: fork / muted: archived",11,muted),
          txt(left,height-12,"Language groups; pulses = observed pushes",10,muted,mono=True),"</g></svg>"]
    return "\n".join(p)
