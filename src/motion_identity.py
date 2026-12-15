"""Deterministic typographic identity; no external assets or JavaScript."""
import motion

def identity(login, theme, animated=True):
    motion.checked_login(login)
    p = motion.PALETTES[theme]
    bg, fg, muted, rule, accent, soft = p
    parts = motion.svg_start("Identity — @" + login, "Animated typographic identity for @" + login, 620, 190, p)
    parts += [motion.text(24, 31, "IDENTITY / 03", 11, muted, mono=True),
              motion.text(596, 31, "AXR MOTION", 11, muted, "end", mono=True)]
    word = "AXR" if login.lower() == "axrobert" else login[:10].upper()
    size = min(88, 510 // len(word))
    parts.append(motion.text(310, 118, word, size, fg, "middle", 800, True))
    if animated:
        for i in range(9):
            y = 48 + i * 8
            parts.append(f'<g class="motion" opacity="0"><path d="M24 {y}H596" stroke="{accent}" stroke-width="1"/><animate attributeName="opacity" values="0;.7;0" begin="{i*.09:.2f}s" dur=".35s" repeatCount="1"/></g>')
        parts.append(f'<path class="motion" d="M24 138H596" stroke="{accent}" stroke-width="2" stroke-dasharray="572" stroke-dashoffset="572"><animate attributeName="stroke-dashoffset" from="572" to="0" dur="1.2s" fill="freeze"/></path>')
    parts += [motion.line(24, 138, 596, 138, rule), motion.text(310, 165, "@" + login, 17, muted, "middle", 400, True), "</g></svg>"]
    return "\n".join(parts)
