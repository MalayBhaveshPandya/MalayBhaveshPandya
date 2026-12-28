import html
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

GITHUB_USER = "MalayBhaveshPandya"
CODEFORCES_HANDLE = "knightcoder_07"
LEETCODE_USER = "malaybhaveshpandya"

OUT_SVG = Path("assets/coding-dashboard.svg")
CACHE_PATH = Path("assets/stats-cache.json")

FONT_SANS = "-apple-system,BlinkMacSystemFont,Segoe UI,Helvetica,Arial,sans-serif"
FONT_MONO = "ui-monospace,SFMono-Regular,Menlo,monospace"

CF_RANK_COLORS = [
    (2400, "#f87171"),
    (2300, "#fb923c"),
    (2100, "#fbbf24"),
    (1900, "#c084fc"),
    (1600, "#60a5fa"),
    (1400, "#2dd4bf"),
    (1200, "#4ade80"),
    (0,    "#9ca3af"),
]

CF_THRESHOLDS = [
    (1200, "#4ade80", "Pupil"),
    (1400, "#2dd4bf", "Specialist"),
    (1600, "#60a5fa", "Expert"),
    (1900, "#c084fc", "CM"),
    (2100, "#fbbf24", "Master"),
    (2400, "#f87171", "GM"),
]

GH_LEVEL_COLORS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]
LC_LEVEL_COLORS = ["#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"]


def cf_color(rating: int) -> str:
    for floor, color in CF_RANK_COLORS:
        if rating >= floor:
            return color
    return "#9ca3af"


def http_get_text(url: str, headers: dict | None = None) -> str:
    req = urllib.request.Request(
        url,
        headers=headers or {"User-Agent": "coding-dashboard-bot/1.0"},
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.read().decode("utf-8", errors="replace")


def http_post_json(url: str, payload: dict, headers: dict | None = None) -> dict:
    hdrs = {"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers=hdrs,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


# ─────────────────────────── DATA FETCHERS ───────────────────────────

def fetch_codeforces(handle: str) -> dict:
    info_raw = json.loads(http_get_text(f"https://codeforces.com/api/user.info?handles={handle}"))
    if info_raw.get("status") != "OK":
        raise RuntimeError(f"CF user.info failed: {info_raw}")
    time.sleep(2.2)  # Respect Codeforces API limit (1 req / 2 sec)
    rating_raw = json.loads(http_get_text(f"https://codeforces.com/api/user.rating?handle={handle}"))
    if rating_raw.get("status") != "OK":
        raise RuntimeError(f"CF user.rating failed: {rating_raw}")

    u = info_raw["result"][0]
    contests = [
        {
            "t": int(c["ratingUpdateTimeSeconds"]),
            "r": int(c["newRating"]),
            "name": str(c.get("contestName", "Contest")),
        }
        for c in rating_raw["result"]
    ]
    return {
        "handle": u.get("handle", handle),
        "rating": int(u.get("rating", 0)),
        "maxRating": int(u.get("maxRating", u.get("rating", 0))),
        "rank": str(u.get("rank", "unrated")).title(),
        "maxRank": str(u.get("maxRank", u.get("rank", "unrated"))).title(),
        "contests": contests,
    }


def fetch_leetcode(username: str) -> dict:
    query = """
    query userDashboard($username: String!) {
      allQuestionsCount {
        difficulty
        count
      }
      matchedUser(username: $username) {
        submitStatsGlobal {
          acSubmissionNum {
            difficulty
            count
          }
        }
        userCalendar {
          streak
          totalActiveDays
          submissionCalendar
        }
      }
      userContestRanking(username: $username) {
        attendedContestsCount
        rating
        globalRanking
      }
    }
    """
    headers = {
        "Referer": "https://leetcode.com",
        "Origin": "https://leetcode.com",
        "User-Agent": (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        ),
    }
    res = http_post_json(
        "https://leetcode.com/graphql",
        {"query": query, "variables": {"username": username}},
        headers=headers,
    )
    if res.get("errors") and not res.get("data", {}).get("matchedUser"):
        raise RuntimeError(f"LeetCode GraphQL error: {res['errors']}")

    data = res["data"]
    user = data.get("matchedUser")
    if not user:
        raise RuntimeError(f"LeetCode user not found: {username}")

    ac_map = {x["difficulty"]: int(x["count"]) for x in user["submitStatsGlobal"]["acSubmissionNum"]}
    all_map = {x["difficulty"]: int(x["count"]) for x in data["allQuestionsCount"]}
    cal_obj = user.get("userCalendar") or {}
    raw_cal = json.loads(cal_obj.get("submissionCalendar") or "{}")

    daily_counts: dict[str, int] = {}
    for ts_str, cnt in raw_cal.items():
        d_str = datetime.fromtimestamp(int(ts_str), tz=timezone.utc).strftime("%Y-%m-%d")
        daily_counts[d_str] = daily_counts.get(d_str, 0) + int(cnt)

    contest = data.get("userContestRanking") or {}
    return {
        "username": username,
        "totalSolved": ac_map.get("All", 0),
        "easy": ac_map.get("Easy", 0),
        "medium": ac_map.get("Medium", 0),
        "hard": ac_map.get("Hard", 0),
        "totalEasy": all_map.get("Easy", 1),
        "totalMedium": all_map.get("Medium", 1),
        "totalHard": all_map.get("Hard", 1),
        "streak": int(cal_obj.get("streak", 0)),
        "activeDays": int(cal_obj.get("totalActiveDays", 0)),
        "contestRating": round(float(contest["rating"])) if contest.get("rating") else None,
        "contestsAttended": int(contest.get("attendedContestsCount", 0)),
        "dailyCounts": daily_counts,
    }


def compute_streaks(days: list[dict]) -> tuple[int, int]:
    longest = 0
    running = 0
    for d in days:
        if d["count"] > 0:
            running += 1
            if running > longest:
                longest = running
        else:
            running = 0

    current = 0
    idx = len(days) - 1
    # Allow today to be 0 if user hasn't pushed yet today
    if idx >= 0 and days[idx]["count"] == 0:
        idx -= 1
    while idx >= 0 and days[idx]["count"] > 0:
        current += 1
        idx -= 1
    return longest, current


def fetch_github_graphql(username: str, token: str) -> dict:
    level_map = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                contributionLevel
              }
            }
          }
        }
      }
    }
    """
    res = http_post_json(
        "https://api.github.com/graphql",
        {"query": query, "variables": {"login": username}},
        headers={"Authorization": f"Bearer {token}", "User-Agent": "coding-dashboard-bot/1.0"},
    )
    if res.get("errors"):
        raise RuntimeError(f"GitHub GraphQL error: {res['errors']}")
    cal = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = []
    for w in cal["weeks"]:
        for cd in w["contributionDays"]:
            days.append({
                "date": cd["date"],
                "count": int(cd["contributionCount"]),
                "level": level_map.get(cd.get("contributionLevel", "NONE"), 0),
            })
    days.sort(key=lambda x: x["date"])
    longest, current = compute_streaks(days)
    return {
        "username": username,
        "total": int(cal["totalContributions"]),
        "longestStreak": longest,
        "currentStreak": current,
        "days": days,
    }


def fetch_github_html(username: str) -> dict:
    body = http_get_text(f"https://github.com/users/{username}/contributions")
    tooltips: dict[str, int] = {}
    for m in re.finditer(r'<tool-tip\b[^>]*for="([^"]+)"[^>]*>(.*?)</tool-tip>', body, re.S):
        tid = m.group(1)
        txt = html.unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip()
        if txt.lower().startswith("no contribution"):
            tooltips[tid] = 0
        else:
            cm = re.search(r"(\d[\d,]*)\s+contribution", txt)
            tooltips[tid] = int(cm.group(1).replace(",", "")) if cm else 0

    days = []
    for m in re.finditer(r"<td\b[^>]*data-date=\"(\d{4}-\d{2}-\d{2})\"[^>]*>", body):
        tag = m.group(0)
        d_str = m.group(1)
        lvl_m = re.search(r'data-level="([0-4])"', tag)
        id_m = re.search(r'id="([^"]+)"', tag)
        lvl = int(lvl_m.group(1)) if lvl_m else 0
        cnt = tooltips.get(id_m.group(1), lvl) if id_m else lvl
        days.append({"date": d_str, "count": cnt, "level": lvl})

    if not days:
        raise RuntimeError("No contribution cells parsed from GitHub public HTML")

    days.sort(key=lambda x: x["date"])
    total_m = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", body, re.I)
    total = int(total_m.group(1).replace(",", "")) if total_m else sum(d["count"] for d in days)
    longest, current = compute_streaks(days)
    return {
        "username": username,
        "total": total,
        "longestStreak": longest,
        "currentStreak": current,
        "days": days,
    }


def fetch_github(username: str) -> dict:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    if token:
        try:
            return fetch_github_graphql(username, token)
        except Exception as exc:
            print(f"[warn] GitHub GraphQL fallback to public HTML ({exc})", file=sys.stderr)
    return fetch_github_html(username)


# ─────────────────────────── SVG RENDERERS ───────────────────────────

def render_unavailable(x: int, y: int, w: int, h: int, title: str) -> str:
    return "\n".join([
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#161b22" stroke="#30363d" stroke-width="1"/>',
        f'<text x="{x + 20}" y="{y + 28}" fill="#e6edf3" font-size="16" font-weight="700" font-family="{FONT_SANS}">{html.escape(title)}</text>',
        f'<text x="{x + w / 2:.1f}" y="{y + h / 2 + 8:.1f}" text-anchor="middle" fill="#8b949e" font-size="13" font-family="{FONT_SANS}">Temporarily unavailable — will retry next run</text>',
    ])


def render_codeforces_card(cf: dict | None, x: int = 28, y: int = 68, w: int = 414, h: int = 296) -> str:
    if not cf:
        return render_unavailable(x, y, w, h, "Codeforces")

    handle = html.escape(cf["handle"])
    cur_r, max_r = cf["rating"], cf["maxRating"]
    cur_col, max_col = cf_color(cur_r), cf_color(max_r)
    cur_rank = html.escape(cf["rank"])
    max_rank = html.escape(cf["maxRank"])
    contests = cf["contests"]

    parts = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#161b22" stroke="#30363d" stroke-width="1"/>',
        f'<text x="{x + 20}" y="{y + 28}" fill="#e6edf3" font-size="16" font-weight="700" font-family="{FONT_SANS}">Codeforces</text>',
        f'<text x="{x + 20}" y="{y + 46}" fill="{cur_col}" font-size="12" font-weight="600" font-family="{FONT_MONO}">{handle} · {cur_rank}</text>',
        # Right header stats
        f'<text x="{x + 260}" y="{y + 24}" text-anchor="end" fill="#8b949e" font-size="9" font-weight="600" font-family="{FONT_SANS}">CURRENT</text>',
        f'<text x="{x + 260}" y="{y + 46}" text-anchor="end" fill="{cur_col}" font-size="18" font-weight="700" font-family="{FONT_MONO}">{cur_r}</text>',
        f'<text x="{x + 324}" y="{y + 24}" text-anchor="end" fill="#8b949e" font-size="9" font-weight="600" font-family="{FONT_SANS}">MAX</text>',
        f'<text x="{x + 324}" y="{y + 46}" text-anchor="end" fill="{max_col}" font-size="18" font-weight="700" font-family="{FONT_MONO}">{max_r}</text>',
        f'<text x="{x + w - 20}" y="{y + 24}" text-anchor="end" fill="#8b949e" font-size="9" font-weight="600" font-family="{FONT_SANS}">CONTESTS</text>',
        f'<text x="{x + w - 20}" y="{y + 46}" text-anchor="end" fill="#e6edf3" font-size="18" font-weight="700" font-family="{FONT_MONO}">{len(contests)}</text>',
        f'<line x1="{x + 20}" y1="{y + 56}" x2="{x + w - 20}" y2="{y + 56}" stroke="#21262d" stroke-width="1"/>',
    ]

    if not contests:
        parts.append(
            f'<text x="{x + w / 2:.1f}" y="{y + 185}" text-anchor="middle" fill="#8b949e" font-size="12" font-family="{FONT_SANS}">No rated contests yet</text>'
        )
        return "\n".join(parts)

    px0, py0 = x + 46, y + 74
    pw, ph = w - 68, h - 122

    ratings = [c["r"] for c in contests]
    times = [c["t"] for c in contests]
    lo = max(0, ((min(ratings) - 100) // 100) * 100)
    hi = (((max(ratings) + 120) // 100) + 1) * 100
    if hi - lo < 400:
        hi = lo + 400

    t_min, t_max = min(times), max(times)
    dt = max(1, t_max - t_min)

    def sx(t: int) -> float:
        return px0 + pw / 2 if len(contests) == 1 else px0 + (t - t_min) / dt * pw

    def sy(r: int) -> float:
        return py0 + ph - (r - lo) / (hi - lo) * ph

    step = 100 if (hi - lo) <= 500 else 200
    for r in range(lo, hi + 1, step):
        yy = sy(r)
        parts.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px0 + pw}" y2="{yy:.1f}" stroke="#21262d" stroke-width="1"/>')
        parts.append(f'<text x="{px0 - 8}" y="{yy + 3.5:.1f}" text-anchor="end" fill="#8b949e" font-size="10" font-family="{FONT_MONO}">{r}</text>')

    for r, col, lbl in CF_THRESHOLDS:
        if lo < r < hi:
            yy = sy(r)
            parts.append(f'<line x1="{px0}" y1="{yy:.1f}" x2="{px0 + pw}" y2="{yy:.1f}" stroke="{col}" stroke-opacity="0.45" stroke-width="1" stroke-dasharray="4 3"/>')
            parts.append(f'<text x="{px0 + pw - 2}" y="{yy - 3:.1f}" text-anchor="end" fill="{col}" fill-opacity="0.75" font-size="9" font-family="{FONT_SANS}">{lbl}</text>')

    pts = [(sx(c["t"]), sy(c["r"]), c) for c in contests]
    poly = " ".join(f"{px:.1f},{py:.1f}" for px, py, _ in pts)
    area_d = (
        f"M {pts[0][0]:.1f},{py0 + ph:.1f} "
        + " ".join(f"L {px:.1f},{py:.1f}" for px, py, _ in pts)
        + f" L {pts[-1][0]:.1f},{py0 + ph:.1f} Z"
    )
    parts.append(f'<path d="{area_d}" fill="url(#cfAreaGrad)"/>')
    parts.append(f'<polyline fill="none" stroke="#58a6ff" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round" points="{poly}"/>')

    peak = max(pts, key=lambda p: p[2]["r"])
    for px, py, c in pts:
        col = cf_color(c["r"])
        cname = html.escape(c["name"])
        cdate = datetime.fromtimestamp(c["t"], tz=timezone.utc).strftime("%Y-%m-%d")
        parts.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.0" fill="{col}" stroke="#161b22" stroke-width="1.1">'
            f'<title>{cname} ({cdate}): {c["r"]}</title></circle>'
        )

    pkx, pky, pkc = peak
    pkcol = cf_color(pkc["r"])
    parts.append(f'<circle cx="{pkx:.1f}" cy="{pky:.1f}" r="6" fill="none" stroke="{pkcol}" stroke-width="1.6" stroke-opacity="0.85"/>')
    if pkx > px0 + pw - 56:
        anc, lx = "end", pkx - 8
    elif pkx < px0 + 48:
        anc, lx = "start", pkx + 8
    else:
        anc, lx = "middle", pkx
    ly = pky - 10 if pky > py0 + 18 else pky + 18
    parts.append(f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anc}" fill="{pkcol}" font-size="10" font-weight="700" font-family="{FONT_MONO}">Peak {pkc["r"]}</text>')

    tick_n = min(4, max(2, len(contests)))
    seen_lbl = set()
    for i in range(tick_n):
        ts = int(t_min + dt * i / max(1, tick_n - 1))
        lbl = datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%b '%y")
        if lbl in seen_lbl:
            continue
        seen_lbl.add(lbl)
        parts.append(f'<text x="{sx(ts):.1f}" y="{py0 + ph + 16}" text-anchor="middle" fill="#8b949e" font-size="9.5" font-family="{FONT_MONO}">{lbl}</text>')

    parts.append(f'<text x="{x + 20}" y="{y + h - 12}" fill="#6e7681" font-size="9.5" font-family="{FONT_SANS}">Peak rank: {max_rank} ({max_r})</text>')
    return "\n".join(parts)


def render_leetcode_card(lc: dict | None, x: int = 458, y: int = 68, w: int = 414, h: int = 296) -> str:
    if not lc:
        return render_unavailable(x, y, w, h, "LeetCode")

    user = html.escape(lc["username"])
    total = lc["totalSolved"]
    easy, med, hard = lc["easy"], lc["medium"], lc["hard"]
    t_easy = max(1, lc["totalEasy"])
    t_med = max(1, lc["totalMedium"])
    t_hard = max(1, lc["totalHard"])
    streak = lc["streak"]
    active = lc["activeDays"]
    c_rating = lc.get("contestRating")

    parts = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#161b22" stroke="#30363d" stroke-width="1"/>',
        f'<text x="{x + 20}" y="{y + 28}" fill="#e6edf3" font-size="16" font-weight="700" font-family="{FONT_SANS}">LeetCode</text>',
        f'<text x="{x + 20}" y="{y + 46}" fill="#ffa116" font-size="12" font-weight="600" font-family="{FONT_MONO}">{user}</text>',
        f'<text x="{x + 266}" y="{y + 24}" text-anchor="end" fill="#8b949e" font-size="9" font-weight="600" font-family="{FONT_SANS}">ACTIVE</text>',
        f'<text x="{x + 266}" y="{y + 46}" text-anchor="end" fill="#e6edf3" font-size="17" font-weight="700" font-family="{FONT_MONO}">{active}d</text>',
        f'<text x="{x + 328}" y="{y + 24}" text-anchor="end" fill="#8b949e" font-size="9" font-weight="600" font-family="{FONT_SANS}">STREAK</text>',
        f'<text x="{x + 328}" y="{y + 46}" text-anchor="end" fill="#39d353" font-size="17" font-weight="700" font-family="{FONT_MONO}">{streak}d</text>',
        f'<text x="{x + w - 20}" y="{y + 24}" text-anchor="end" fill="#8b949e" font-size="9" font-weight="600" font-family="{FONT_SANS}">CONTEST</text>',
        f'<text x="{x + w - 20}" y="{y + 46}" text-anchor="end" fill="#ffa116" font-size="17" font-weight="700" font-family="{FONT_MONO}">{c_rating if c_rating else "—"}</text>',
        f'<line x1="{x + 20}" y1="{y + 56}" x2="{x + w - 20}" y2="{y + 56}" stroke="#21262d" stroke-width="1"/>',
    ]

    # Donut ring
    cx, cy, r = x + 76, y + 114, 40
    circ = 2 * math.pi * r
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#21262d" stroke-width="8"/>')
    if total > 0:
        segments = [
            (easy, "#00b8a3"),
            (med, "#ffc01e"),
            (hard, "#ff375f"),
        ]
        offset = 0.0
        for cnt, col in segments:
            seg_len = (cnt / total) * circ
            if seg_len > 0:
                parts.append(
                    f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{col}" stroke-width="8" '
                    f'stroke-dasharray="{seg_len:.2f} {circ:.2f}" stroke-dashoffset="{-offset:.2f}" '
                    f'transform="rotate(-90 {cx} {cy})"/>'
                )
                offset += seg_len
    parts.append(f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" fill="#e6edf3" font-size="21" font-weight="700" font-family="{FONT_MONO}">{total}</text>')
    parts.append(f'<text x="{cx}" y="{cy + 20}" text-anchor="middle" fill="#8b949e" font-size="10" font-family="{FONT_SANS}">Solved</text>')

    # Difficulty bars
    bx, bw = x + 142, w - 162
    rows = [
        ("Easy", easy, t_easy, "#00b8a3", y + 86),
        ("Medium", med, t_med, "#ffc01e", y + 116),
        ("Hard", hard, t_hard, "#ff375f", y + 146),
    ]
    for label, solved, pool, col, ry in rows:
        fill_w = max(3.0 if solved > 0 else 0.0, min(bw, (solved / pool) * bw))
        parts.append(f'<text x="{bx}" y="{ry}" fill="#e6edf3" font-size="11.5" font-weight="600" font-family="{FONT_SANS}">{label}</text>')
        parts.append(f'<text x="{bx + bw}" y="{ry}" text-anchor="end" fill="#8b949e" font-size="11" font-family="{FONT_MONO}">{solved}<tspan fill="#6e7681"> / {pool}</tspan></text>')
        parts.append(f'<rect x="{bx}" y="{ry + 5}" width="{bw}" height="7" rx="3.5" fill="#21262d"/>')
        if fill_w > 0:
            parts.append(f'<rect x="{bx}" y="{ry + 5}" width="{fill_w:.1f}" height="7" rx="3.5" fill="{col}"/>')

    # Last 26-week heatmap
    daily = lc.get("dailyCounts") or {}
    parts.append(f'<text x="{x + 20}" y="{y + 180}" fill="#8b949e" font-size="10.5" font-weight="600" font-family="{FONT_SANS}">Heatmap (Last 26 Weeks)</text>')
    # Mini legend
    lx_start = x + w - 122
    parts.append(f'<text x="{lx_start}" y="{y + 180}" text-anchor="end" fill="#6e7681" font-size="9" font-family="{FONT_SANS}">Less</text>')
    for i, col in enumerate(LC_LEVEL_COLORS):
        parts.append(f'<rect x="{lx_start + 5 + i * 12}" y="{y + 172}" width="9" height="9" rx="2" fill="{col}"/>')
    parts.append(f'<text x="{lx_start + 69}" y="{y + 180}" fill="#6e7681" font-size="9" font-family="{FONT_SANS}">More</text>')

    today = datetime.now(timezone.utc).date()
    days_since_sun = (today.weekday() + 1) % 7
    end_sunday = today - timedelta(days=days_since_sun)
    start_date = end_sunday - timedelta(weeks=25)

    cell, gap = 11, 2.5
    grid_w = 26 * cell + 25 * gap
    gx0 = x + (w - grid_w) / 2
    gy0 = y + 190
    for wk in range(26):
        for dow in range(7):
            cur_d = start_date + timedelta(weeks=wk, days=dow)
            if cur_d > today:
                continue
            ds = cur_d.isoformat()
            cnt = int(daily.get(ds, 0))
            if cnt == 0:
                lvl = 0
            elif cnt == 1:
                lvl = 1
            elif cnt <= 3:
                lvl = 2
            elif cnt <= 6:
                lvl = 3
            else:
                lvl = 4
            cx_r = gx0 + wk * (cell + gap)
            cy_r = gy0 + dow * (cell + gap)
            parts.append(
                f'<rect x="{cx_r:.1f}" y="{cy_r:.1f}" width="{cell}" height="{cell}" rx="2.2" fill="{LC_LEVEL_COLORS[lvl]}">'
                f'<title>{ds}: {cnt} submission{"s" if cnt != 1 else ""}</title></rect>'
            )

    return "\n".join(parts)


def render_github_card(gh: dict | None, x: int = 28, y: int = 380, w: int = 844, h: int = 268) -> str:
    if not gh:
        return render_unavailable(x, y, w, h, "GitHub Contributions")

    user = html.escape(gh["username"])
    total = gh["total"]
    longest = gh["longestStreak"]
    current = gh["currentStreak"]
    days = gh["days"]

    parts = [
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#161b22" stroke="#30363d" stroke-width="1"/>',
        f'<text x="{x + 20}" y="{y + 28}" fill="#e6edf3" font-size="16" font-weight="700" font-family="{FONT_SANS}">GitHub Contributions</text>',
        f'<text x="{x + 196}" y="{y + 28}" fill="#39d353" font-size="12" font-weight="600" font-family="{FONT_MONO}">@{user}</text>',
        f'<text x="{x + w - 20}" y="{y + 28}" text-anchor="end" fill="#8b949e" font-size="12" font-family="{FONT_MONO}">'
        f'<tspan fill="#e6edf3" font-weight="700">{total:,}</tspan> contributions · '
        f'Best streak <tspan fill="#39d353" font-weight="700">{longest}d</tspan> · '
        f'Current <tspan fill="#58a6ff" font-weight="700">{current}d</tspan></text>',
        f'<line x1="{x + 20}" y1="{y + 44}" x2="{x + w - 20}" y2="{y + 44}" stroke="#21262d" stroke-width="1"/>',
    ]

    # Organize into Sunday-aligned weeks (up to 53)
    weeks: list[list[dict | None]] = []
    cur_week: list[dict | None] = [None] * 7
    started = False
    for d in days:
        dt_obj = date.fromisoformat(d["date"])
        dow = (dt_obj.weekday() + 1) % 7  # Sun=0..Sat=6
        if not started:
            cur_week = [None] * 7
            started = True
        elif dow == 0:
            weeks.append(cur_week)
            cur_week = [None] * 7
        cur_week[dow] = d
    if started:
        weeks.append(cur_week)
    weeks = weeks[-53:]

    cell, gap = 11, 3
    gx0 = x + 68
    gy0 = y + 76
    for label, row in [("Mon", 1), ("Wed", 3), ("Fri", 5)]:
        parts.append(f'<text x="{gx0 - 10}" y="{gy0 + row * (cell + gap) + 9}" text-anchor="end" fill="#8b949e" font-size="9.5" font-family="{FONT_MONO}">{label}</text>')

    last_month = None
    last_label_col = -5
    weekly_totals: list[int] = []
    for wi, wk in enumerate(weeks):
        first_day = next((c for c in wk if c is not None), None)
        if first_day:
            dt_obj = date.fromisoformat(first_day["date"])
            m_key = (dt_obj.year, dt_obj.month)
            if m_key != last_month and wi - last_label_col >= 3 and wi < len(weeks) - 1:
                parts.append(
                    f'<text x="{gx0 + wi * (cell + gap)}" y="{gy0 - 8}" fill="#8b949e" font-size="9.5" font-family="{FONT_MONO}">'
                    f'{dt_obj.strftime("%b")}</text>'
                )
                last_month = m_key
                last_label_col = wi

        wk_sum = 0
        for dow in range(7):
            c = wk[dow]
            if c is None:
                continue
            wk_sum += c["count"]
            lvl = max(0, min(4, int(c["level"])))
            rx_p = gx0 + wi * (cell + gap)
            ry_p = gy0 + dow * (cell + gap)
            parts.append(
                f'<rect x="{rx_p}" y="{ry_p}" width="{cell}" height="{cell}" rx="2.2" fill="{GH_LEVEL_COLORS[lvl]}">'
                f'<title>{c["date"]}: {c["count"]} contribution{"s" if c["count"] != 1 else ""}</title></rect>'
            )
        weekly_totals.append(wk_sum)

    # Legend + weekly trend sparkline
    sy_top = y + 198
    sh = 50
    sw = max(1, (len(weeks) - 1) * (cell + gap) + cell)
    parts.append(f'<text x="{gx0}" y="{sy_top - 8}" fill="#8b949e" font-size="10" font-weight="600" font-family="{FONT_SANS}">Weekly Activity Trend</text>')
    leg_end = gx0 + sw
    parts.append(f'<text x="{leg_end - 98}" y="{sy_top - 8}" text-anchor="end" fill="#6e7681" font-size="9" font-family="{FONT_SANS}">Less</text>')
    for i, col in enumerate(GH_LEVEL_COLORS):
        parts.append(f'<rect x="{leg_end - 92 + i * 13}" y="{sy_top - 16}" width="10" height="10" rx="2" fill="{col}"/>')
    parts.append(f'<text x="{leg_end}" y="{sy_top - 8}" text-anchor="end" fill="#6e7681" font-size="9" font-family="{FONT_SANS}">More</text>')

    max_wk = max(1, max(weekly_totals) if weekly_totals else 1)
    n_wk = max(1, len(weekly_totals) - 1)
    s_pts = []
    for wi, val in enumerate(weekly_totals):
        px = gx0 + (wi / n_wk) * sw
        py = sy_top + sh - (val / max_wk) * (sh - 6)
        s_pts.append((px, py))

    if len(s_pts) >= 2:
        line_p = " ".join(f"{px:.1f},{py:.1f}" for px, py in s_pts)
        area_p = (
            f"M {s_pts[0][0]:.1f},{sy_top + sh:.1f} "
            + " ".join(f"L {px:.1f},{py:.1f}" for px, py in s_pts)
            + f" L {s_pts[-1][0]:.1f},{sy_top + sh:.1f} Z"
        )
        parts.append(f'<line x1="{gx0}" y1="{sy_top + sh}" x2="{gx0 + sw}" y2="{sy_top + sh}" stroke="#21262d" stroke-width="1"/>')
        parts.append(f'<path d="{area_p}" fill="url(#ghAreaGrad)"/>')
        parts.append(f'<polyline fill="none" stroke="#39d353" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" points="{line_p}"/>')

    return "\n".join(parts)


def build_dashboard(cf: dict | None, lc: dict | None, gh: dict | None) -> str:
    W, H = 900, 674
    updated = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return "\n".join([
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        "<defs>",
        '  <linearGradient id="cfAreaGrad" x1="0" y1="0" x2="0" y2="1">',
        '    <stop offset="0%" stop-color="#58a6ff" stop-opacity="0.28"/>',
        '    <stop offset="100%" stop-color="#58a6ff" stop-opacity="0.01"/>',
        "  </linearGradient>",
        '  <linearGradient id="ghAreaGrad" x1="0" y1="0" x2="0" y2="1">',
        '    <stop offset="0%" stop-color="#39d353" stop-opacity="0.28"/>',
        '    <stop offset="100%" stop-color="#39d353" stop-opacity="0.01"/>',
        "  </linearGradient>",
        "</defs>",
        f'<rect width="{W}" height="{H}" rx="14" fill="#0d1117" stroke="#30363d" stroke-width="1"/>',
        f'<text x="28" y="34" fill="#e6edf3" font-size="18" font-weight="700" font-family="{FONT_SANS}">Coding &amp; Engineering Activity</text>',
        f'<text x="{W - 28}" y="34" text-anchor="end" fill="#8b949e" font-size="11" font-family="{FONT_MONO}">Updated {updated}</text>',
        f'<line x1="28" y1="50" x2="{W - 28}" y2="50" stroke="#21262d" stroke-width="1"/>',
        render_codeforces_card(cf),
        render_leetcode_card(lc),
        render_github_card(gh),
        "</svg>",
    ])


def main() -> None:
    cache: dict = {}
    if CACHE_PATH.exists():
        try:
            cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        except Exception:
            cache = {}

    for key, fn, arg in [
        ("codeforces", fetch_codeforces, CODEFORCES_HANDLE),
        ("leetcode", fetch_leetcode, LEETCODE_USER),
        ("github", fetch_github, GITHUB_USER),
    ]:
        try:
            cache[key] = fn(arg)
            print(f"[ok] fetched {key}")
        except Exception as exc:
            print(f"[warn] failed {key}: {exc} (using cached copy if present)", file=sys.stderr)

    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    CACHE_PATH.write_text(json.dumps(cache, indent=2), encoding="utf-8")

    svg = build_dashboard(cache.get("codeforces"), cache.get("leetcode"), cache.get("github"))
    OUT_SVG.write_text(svg, encoding="utf-8")
    print(f"[ok] wrote {OUT_SVG}")


if __name__ == "__main__":
    main()
