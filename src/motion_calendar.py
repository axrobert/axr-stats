"""AXR Motion v0.2: GraphQL commit terrain from explicitly public repositories."""
from __future__ import annotations

from collections import Counter
import datetime as dt
import json
import urllib.error
import urllib.request

import motion

DAYS = 84
LIMIT = 100
QUERY = """
query PublicCommitTerrain($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    login
    contributionsCollection(from: $from, to: $to) {
      commitContributionsByRepository(maxRepositories: 100) {
        repository { id visibility isPrivate }
        contributions(first: 100) {
          pageInfo { hasNextPage }
          nodes { occurredAt commitCount isRestricted }
        }
      }
    }
  }
}
"""


def date_range(now):
    if now.tzinfo is None:
        raise ValueError("Timezone-aware timestamp required")
    end = now.astimezone(dt.timezone.utc).date()
    return end - dt.timedelta(days=DAYS - 1), end


def query_public_commits(login, now, token):
    motion.checked_login(login)
    if not token:
        raise RuntimeError("GraphQL requires GITHUB_TOKEN")
    start, end = date_range(now)
    variables = {
        "login": login,
        "from": dt.datetime.combine(start, dt.time.min, dt.timezone.utc).isoformat(),
        "to": now.astimezone(dt.timezone.utc).isoformat(),
    }
    request = urllib.request.Request(
        motion.API + "/graphql",
        data=json.dumps({"query": QUERY, "variables": variables}).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + token,
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "AXR-Motion/0.2",
        },
        method="POST",
    )
    try:
        with urllib.request.build_opener(motion.NoRedirect()).open(request, timeout=35) as response:
            raw = response.read(motion.MAX_RESPONSE + 1)
        if len(raw) > motion.MAX_RESPONSE:
            raise ValueError("GraphQL response too large")
        payload = json.loads(raw)
    except urllib.error.HTTPError as exc:
        raise RuntimeError("GitHub GraphQL HTTP " + str(exc.code)) from None
    except (urllib.error.URLError, TimeoutError, UnicodeError, json.JSONDecodeError):
        raise RuntimeError("GitHub GraphQL request failed") from None
    return parse_response(login, payload, now)


def parse_response(login, payload, now, demo=False):
    """Fail closed on GraphQL errors, partial data and incomplete public groups.

    Never use aggregate contributionCalendar totals: those can include
    anonymized private activity. Only daily commit contributions with public
    repository visibility and isRestricted=false are accepted.
    """
    motion.checked_login(login)
    if not isinstance(payload, dict) or payload.get("errors"):
        raise ValueError("Incomplete GraphQL response")
    data = payload.get("data")
    user = data.get("user") if isinstance(data, dict) else None
    if not isinstance(user, dict) or str(user.get("login", "")).lower() != login.lower():
        raise ValueError("Unexpected GraphQL user")
    collection = user.get("contributionsCollection")
    groups = collection.get("commitContributionsByRepository") if isinstance(collection, dict) else None
    if not isinstance(groups, list) or len(groups) >= LIMIT:
        raise ValueError("Missing or possibly truncated repository groups")
    start, end = date_range(now)
    seen_repos = set()
    counts = Counter()
    for group in groups:
        if not isinstance(group, dict) or not isinstance(group.get("repository"), dict):
            raise ValueError("Malformed repository group")
        repo = group["repository"]
        if repo.get("visibility") != "PUBLIC" or repo.get("isPrivate") is not False:
            continue
        identity = repo.get("id")
        if not isinstance(identity, str) or not identity or identity in seen_repos:
            raise ValueError("Missing or repeated public repository ID")
        seen_repos.add(identity)
        conn = group.get("contributions")
        if not isinstance(conn, dict) or conn.get("pageInfo") != {"hasNextPage": False}:
            raise ValueError("Possibly incomplete public commit history")
        nodes = conn.get("nodes")
        if not isinstance(nodes, list) or len(nodes) > DAYS:
            raise ValueError("Malformed daily commit history")
        seen_days = set()
        for node in nodes:
            if not isinstance(node, dict) or type(node.get("isRestricted")) is not bool:
                raise ValueError("Malformed commit node")
            if node["isRestricted"]:
                continue
            stamp = motion.instant(node.get("occurredAt"))
            n = node.get("commitCount")
            if stamp is None or type(n) is not int or not 0 <= n <= 2_147_483_647:
                raise ValueError("Invalid public commit contribution")
            day = stamp.date()
            if not start <= day <= end or day in seen_days:
                raise ValueError("Unexpected or duplicate public commit date")
            seen_days.add(day)
            counts[day] += n
    days = [(start + dt.timedelta(days=i), counts[start + dt.timedelta(days=i)]) for i in range(DAYS)]
    return {
        "login": login, "day": end.isoformat(), "demo": bool(demo),
        "days": [(date.isoformat(), n) for date, n in days],
        "total": sum(counts.values()), "active_days": sum(n > 0 for _, n in days),
        "peak": max(n for _, n in days),
    }


def fixture(login):
    """Explicit fictional sample, not derived from the account."""
    days = []
    start = dt.date(2026, 9, 23)
    for i in range(DAYS):
        n = ((i * 11 + i * i) % 17) if i % 7 in (0, 1, 3, 4) else 0
        if n:
            days.append({"occurredAt": (start + dt.timedelta(days=i)).isoformat() + "T12:00:00Z",
                         "commitCount": n, "isRestricted": False})
    return {"data": {"user": {"login": login, "contributionsCollection": {
        "commitContributionsByRepository": [{
            "repository": {"id": "fixture-public", "visibility": "PUBLIC", "isPrivate": False},
            "contributions": {"pageInfo": {"hasNextPage": False}, "nodes": days},
        }]
    }}}}


def terrain(snapshot, theme, animated=True):
    """An 84-day step terrain; each horizontal segment is one measured day."""
    palette = motion.PALETTES[theme]
    bg, fg, muted, rule, accent, soft = palette
    days = snapshot["days"]
    p = motion.svg_start("Public commit terrain — @" + snapshot["login"],
        ("Illustrative fixture. " if snapshot["demo"] else "") +
        f'{snapshot["total"]} public commit contributions across 84 UTC dates; '
        f'{snapshot["active_days"]} active days; peak {snapshot["peak"]}. '
        "Private, internal and restricted contributions excluded. Not all GitHub contributions.",
        620, 310, palette)
    p += [motion.text(24, 32, "AXR / COMMIT TERRAIN", 12, accent, weight=700, mono=True),
          motion.text(596, 32, "84 UTC DATES", 11, muted, "end", mono=True)]
    for x, value, label in ((24, snapshot["total"], "PUBLIC COMMITS"),
                            (232, snapshot["active_days"], "ACTIVE DAYS"),
                            (440, snapshot["peak"], "DAILY PEAK")):
        size = 34 if len(str(value)) <= 7 else 23
        p += [motion.text(x, 78, value, size, weight=700),
              motion.text(x, 100, label, 11, muted, mono=True)]
    p += [motion.line(24, 113, 596, 113, rule)]
    left, right, base, top = 24, 596, 220, 133
    dx = (right - left) / DAYS
    max_n = max(1, snapshot["peak"])
    points = []
    for i, (date, n) in enumerate(days):
        x = round(left + i * dx, 3)
        x2 = round(left + (i + 1) * dx, 3)
        y = round(base - (base - top) * n / max_n, 3)
        points.append((x, x2, y, n, date))
    for i in range(0, DAYS, 7):
        x = round(left + i * dx, 3)
        p.append(motion.line(x, top, x, base, rule, .65))
    p.append(motion.line(left, base, right, base, rule))
    path = f"M{left} {base}"
    for x, x2, y, _, _ in points:
        path += f" V{y} H{x2}"
    p.append(f'<path d="{path} V{base} Z" fill="{soft}" opacity=".8"/>')
    p.append(f'<path d="{path}" fill="none" stroke="{accent}" stroke-width="1.3" stroke-linejoin="round"/>')
    for i, (x, x2, y, n, date) in enumerate(points):
        if n:
            p.append(f'<rect x="{x+0.8:.3f}" y="{y}" width="{max(1,dx-1.6):.3f}" height="{base-y:.3f}" fill="{accent}" opacity=".18"><title>{date}: {n} public commits</title></rect>')
            if animated:
                p.append(f'<rect class="motion" x="{x+0.8:.3f}" y="{y}" width="{max(1,dx-1.6):.3f}" height="{base-y:.3f}" fill="{accent}" opacity="0"><animate attributeName="opacity" values="0;.85;0" begin="{i*.024:.3f}s" dur=".6s" repeatCount="1"/></rect>')
    for i in (0, 28, 56, 83):
        x = right if i == 83 else round(left + i * dx, 3)
        p.append(motion.text(x, 239, days[i][0][5:], 11, muted, "end" if i == 83 else "start", mono=True))
    p.append(motion.text(24, 261, "Commit contributions only · private and restricted excluded", 12, muted))
    return motion.footer(p, snapshot, 294, muted, rule, "GitHub GraphQL · public commits")
