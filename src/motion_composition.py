"""AXR Motion v0.3.2: responsive editorial profile, no decorative card borders."""
import motion


def composition(s, calendar, theme, animated=True, compact=False):
    bg, fg, muted, rule, accent, soft = motion.PALETTES[theme]
    width = 360 if compact else 620
    inset = 16 if compact else 24
    right = width - inset
    usable = right - inset
    height = 454 if compact else 424
    label_size = 11 if compact else 13
    p = motion.svg_start(
        "AXR / Public development — @" + s["login"],
        ("Illustrative fixture. " if s["demo"] else "") +
        f'{s["public"]} owned public repositories; {calendar["total"]} public commit contributions '
        f'across 84 UTC dates, {calendar["active_days"]} active days. Private activity excluded.',
        width, height, motion.PALETTES[theme])
    p[3] = p[3].replace('rx="12"', 'rx="0"')
    txt = motion.text
    line = motion.line
    p += [txt(inset, 26, "PUBLIC DEVELOPMENT", label_size, muted, mono=True),
          txt(right, 26, ("DEMO" if s["demo"] else "UTC") + " / " + s["day"][5:], label_size, muted, "end", mono=True)]
    word = "AXR" if s["login"].lower() == "axrobert" else motion.short(s["login"].upper(), 8)
    word_size = 44 if compact else 50
    if len(word) > 5:
        word_size = 34 if compact else 40
    handle = "@" + motion.short(s["login"], 25)
    p.append(txt(inset, 80, word, word_size, fg, weight=800, mono=True))
    if compact:
        p.append(txt(inset, 101, handle, 14, muted, mono=True))
        divider = 116
    else:
        p.append(txt(right, 79, handle, 15, muted, "end", mono=True))
        divider = 101
    p.append(line(inset, divider, right, divider, rule))
    if animated:
        p.append(f'<path class="motion" d="M{inset} {divider}H{right}" stroke="{accent}" stroke-width="1.6" stroke-dasharray="{usable}" stroke-dashoffset="{usable}" opacity="0"><animate attributeName="stroke-dashoffset" from="{usable}" to="0" dur=".85s"/><animate attributeName="opacity" values="0;1;0" dur=".85s"/></path>')
    metrics = ((s["public"], "PUBLIC REPOS"), (calendar["total"], "PUBLIC COMMITS"), (calendar["active_days"], "ACTIVE DAYS"))
    for i, (n, label) in enumerate(metrics):
        x = inset + i * usable / 3
        font = min(32 if compact else 39, int((usable / 3 - 10) / max(1, len(str(n))) / .66))
        p += [txt(round(x, 2), divider + 42, n, max(9, font), fg, weight=700, mono=True),
              txt(round(x, 2), divider + 62, label, 10 if compact else 12, muted, mono=True)]
    title_y = divider + 91
    p += [txt(inset, title_y, "COMMIT HISTORY", label_size, accent, weight=700, mono=True),
          txt(right, title_y, "12 WEEKS", label_size, muted, "end", mono=True)]
    top = title_y + 13
    base = top + (60 if compact else 65)
    peak = max(1, calendar["peak"])
    step = usable / 84
    # Aligned weekly guides; all bars are measured, not interpolated.
    for i in range(0, 84, 7):
        x = round(inset + i * step, 3)
        p.append(line(x, top, x, base, rule, .65))
    p.append(line(inset, base, right, base, rule))
    for i, (date, n) in enumerate(calendar["days"]):
        x = inset + i * step
        bar_width = max(1, step - 1)
        if n:
            h = (base - top) * n / peak
            geom = f'x="{x:.3f}" y="{base-h:.3f}" width="{bar_width:.3f}" height="{h:.3f}"'
            p.append(f'<rect {geom} fill="{accent}"><title>{motion.esc(date)}: {n} public commits</title></rect>')
            if animated:
                p.append(f'<rect class="motion" {geom} fill="{fg}" opacity="0"><animate attributeName="opacity" values="0;.55;0" begin="{i*.018:.3f}s" dur=".5s" repeatCount="1"/></rect>')
        else:
            p.append(f'<rect x="{x:.3f}" y="{base-2}" width="{bar_width:.3f}" height="2" fill="{rule}"/>')
    p += [txt(inset, base + 17, calendar["days"][0][0][5:], label_size, muted, mono=True),
          txt(width/2, base + 17, "PEAK " + str(calendar["peak"]), label_size, muted, "middle", mono=True),
          txt(right, base + 17, calendar["days"][-1][0][5:], label_size, muted, "end", mono=True),
          line(inset, base + 30, right, base + 30, rule),
          txt(inset, base + 50, "RECENT PUBLIC PROJECTS", label_size, accent, weight=700, mono=True)]
    for i, project in enumerate(s["projects"][:3]):
        y = base + 72 + i*22
        name = motion.short(project["name"], 20 if compact else 40)
        p += [txt(inset, y, name, 14 if compact else 16, fg, weight=550),
              txt(right, y, project["pushed"] or "No date", 11 if compact else 13, muted, "end", mono=True)]
    if not s["projects"]:
        p.append(txt(inset, base+72, "No eligible public projects", 14, muted))
    footer = height - 13
    p += [line(inset, footer-19, right, footer-19, rule),
          txt(inset, footer, "Public commit contributions only", 11 if compact else 12, muted),
          txt(right, footer, "GitHub", 11 if compact else 12, muted, "end", mono=True),
          "</g></svg>"]
    return "\n".join(p)
