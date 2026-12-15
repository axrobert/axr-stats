"""Borderless editorial profile composition, based only on normalized public data."""
import motion

def composition(s, calendar, theme, animated=True):
    bg, fg, muted, rule, accent, soft = motion.PALETTES[theme]
    p = motion.svg_start("AXR / Public development", "Public repository inventory and 84 days of public commit contributions; private activity excluded.", 620, 475, motion.PALETTES[theme])
    p[3] = p[3].replace('rx="12"', 'rx="0"')
    p += [motion.text(24, 30, "PUBLIC DEVELOPMENT", 12, muted, mono=True),
          motion.text(596, 30, s["day"] + " UTC", 11, muted, "end", mono=True),
          motion.text(24, 89, "AXR" if s["login"].lower()=="axrobert" else s["login"][:10].upper(), 50, fg, weight=800, mono=True),
          motion.text(596, 89, "@" + s["login"], 15, muted, "end", mono=True),
          motion.line(24, 109, 596, 109, rule)]
    for x, n, label in ((24, s["public"], "PUBLIC REPOS"), (225, calendar["total"], "PUBLIC COMMITS"), (426, calendar["active_days"], "ACTIVE DAYS")):
        p += [motion.text(x, 150, n, 32, fg, weight=700), motion.text(x, 169, label, 11, muted, mono=True)]
    p += [motion.text(24, 200, "COMMIT HISTORY", 12, accent, mono=True, weight=700),
          motion.text(596, 200, "84 DAYS", 11, muted, "end", mono=True)]
    base, top = 278, 215
    step = 572 / 84
    peak = max(1, calendar["peak"])
    p.append(motion.line(24, base, 596, base, rule))
    for i, (date, n) in enumerate(calendar["days"]):
        x = 24 + i*step
        h = (base-top)*n/peak
        if n:
            geom = f'x="{x:.3f}" y="{base-h:.3f}" width="{step-1.4:.3f}" height="{h:.3f}"'
            p.append(f'<rect {geom} fill="{accent}"><title>{date}: {n} public commits</title></rect>')
            if animated:
                p.append(f'<rect class="motion" {geom} fill="{fg}" opacity="0"><animate attributeName="opacity" values="0;.7;0" begin="{i*.018:.3f}s" dur=".5s" repeatCount="1"/></rect>')
        else:
            p.append(f'<rect x="{x:.3f}" y="276" width="{step-1.4:.3f}" height="2" fill="{rule}"/>')
    p += [motion.text(24, 295, calendar["days"][0][0][5:], 11, muted, mono=True),
          motion.text(596, 295, calendar["days"][-1][0][5:], 11, muted, "end", mono=True),
          motion.line(24, 309, 596, 309, rule),
          motion.text(24, 330, "RECENT PUBLIC PROJECTS", 12, accent, mono=True, weight=700)]
    for i, project in enumerate(s["projects"][:4]):
        y = 353 + i*24
        p += [motion.text(24, y, motion.short(project["name"], 30), 15, fg, weight=550),
              motion.text(596, y, project["pushed"] or "No date", 12, muted, "end", mono=True)]
    if not s["projects"]:
        p.append(motion.text(24, 353, "No eligible public projects", 15, muted))
    return motion.footer(p, s, 458, muted, rule, "GitHub REST + GraphQL · public data only")
