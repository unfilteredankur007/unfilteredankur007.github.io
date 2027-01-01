"""Builds index.html for Unfiltered Ankur from the channel's public YouTube RSS feed.
No API key. videos.json keeps every video ever seen (the feed only lists the latest 15)."""
import html, json, re, time, urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

CHANNEL_ID = "UC6DS4WdJr5S8Z835lfMuvQg"
CH = "https://www.youtube.com/@unfilteredankur007"
URL = "https://unfilteredankur007.github.io/"
AVATAR = "https://yt3.googleusercontent.com/ZRmmdJuz9xY-_5bST-BU3LgfOTTbm3OdKY-lXl9dAzgVwjIr4v5zFvLwRSq28P4uMErtptlG4Q=s240-c-k-c0x00ffffff-no-rj"
ROOT = Path(__file__).parent
CACHE = ROOT / "videos.json"
NS = {"a": "http://www.w3.org/2005/Atom", "m": "http://search.yahoo.com/mrss/", "y": "http://www.youtube.com/xml/schemas/2015"}
esc = html.escape

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
def get(u):
    rq = urllib.request.Request(u, headers={"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9", "Cookie": "CONSENT=YES+cb"})
    return urllib.request.urlopen(rq, timeout=30).read().decode("utf-8", "replace")

vids = {v["id"]: v for v in (json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else [])}
ids = []
try:  # RSS: newest 15 uploads
    for e in ET.fromstring(get(f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}").encode()).findall("a:entry", NS):
        ids.append(e.find("y:videoId", NS).text)
except Exception as ex:
    print("feed skipped:", ex)
for tab in ("videos", "shorts"):  # channel tabs: everything else, incl. Shorts
    try:
        ids += re.findall(r'"videoId":"([\w-]{11})"', get(f"{CH}/{tab}?hl=en"))
    except Exception as ex:
        print("tab", tab, "skipped:", ex)
for vid in dict.fromkeys(ids + list(vids)):  # fresh title/views/likes for every video, every run
    try:
        h = get(f"https://www.youtube.com/watch?v={vid}&hl=en")
    except Exception:
        continue
    date = re.search(r'itemprop="datePublished" content="(\d{4}-\d{2}-\d{2})', h)
    if not date:  # consent/blocked page: keep old data, retry next run
        continue
    t = re.search(r'<meta name="title" content="([^"]*)"', h)
    v = re.search(r'"viewCount":"(\d+)"', h); l = re.search(r'"likeCount":"?(\d+)', h); sec = re.search(r'"lengthSeconds":"(\d+)"', h)
    old = vids.get(vid, {})
    vids[vid] = {"id": vid, "title": html.unescape(t.group(1)) if t else old.get("title", vid), "date": date.group(1),
                 "views": max(int(v.group(1)) if v else 0, old.get("views", 0)), "likes": int(l.group(1)) if l else old.get("likes", 0),
                 "secs": int(sec.group(1)) if sec else None, "url": f"https://www.youtube.com/watch?v={vid}"}
    time.sleep(0.2)
SUBS = ROOT / "subs.txt"  # last good count, used when YouTube hides it or changes its text
stats = {"subs": SUBS.read_text().strip() if SUBS.exists() else ""}
try:
    m = re.search(r'"([\d.,]+[KM]?) subscribers?\b', get(f"{CH}?hl=en"))
    if m:
        stats["subs"] = m.group(1)
        SUBS.write_text(m.group(1))
    else:
        print("subscriber count not found, keeping last one")
except Exception as ex:
    print("channel stats skipped:", ex)
CACHE.write_text(json.dumps(list(vids.values()), ensure_ascii=False, indent=1), encoding="utf-8")

def nice(d):
    y, m, dd = d.split("-")
    return f"{int(dd)} {['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][int(m)-1]} {y}"

vs = sorted(vids.values(), key=lambda v: v["date"], reverse=True)
cards = "".join(
    f'<a class="card" href="{esc(v["url"])}" target="_blank" rel="noopener"><div class="th"><img loading="lazy" src="https://i.ytimg.com/vi/{v["id"]}/hqdefault.jpg" alt="{esc(v["title"])}" width="480" height="360"><span class="play"></span></div>'
    f'<h3>{esc(v["title"])}</h3><small>{"Short &middot; " if (v.get("secs") or 999) <= 180 else ""}{nice(v["date"])}' + (f' &middot; {v["views"]:,} views' if v["views"] else "") + (f' &middot; &#128077; {v["likes"]:,}' if v.get("likes") else "") + '</small></a>' for v in vs) \
    or f'<p class="empty">Pehla video jald aa raha hai. <a href="{CH}">Channel dekho</a>.</p>'
DESC = "Movies aur web series par bina filter, bina dabaav ki honest raay. Kya dekhna worth hai aur kya skip karna hai, sab seedha aur saaf."
ld = {"@context": "https://schema.org", "@type": "WebSite", "name": "Unfiltered Ankur", "url": URL, "description": DESC, "sameAs": [CH]}

stat_line = f'<p class="stats">{" &middot; ".join(x for x in [stats.get("subs") and stats["subs"] + " subscribers", f"{len(vs)} video" + ("s" if len(vs) != 1 else ""), f"{sum(v[chr(118)+chr(105)+chr(101)+chr(119)+chr(115)] for v in vs):,} total views"] if x)}</p>'
(ROOT / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="hi-Latn"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Unfiltered Ankur: Honest Hindi Movie &amp; Web Series Reviews</title>
<meta name="description" content="{esc(DESC)}"><link rel="canonical" href="{URL}"><link rel="icon" href="{AVATAR}">
<meta property="og:title" content="Unfiltered Ankur"><meta property="og:description" content="{esc(DESC)}"><meta property="og:image" content="{AVATAR}"><meta property="og:url" content="{URL}">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>
:root{{--bg:#0d0d0f;--card:#18181c;--fg:#f2f2f2;--mut:#9a9aa3;--acc:#e50914}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--fg);font:16px/1.5 system-ui,Segoe UI,Roboto,sans-serif}}
a{{color:inherit}}.wrap{{max-width:1100px;margin:auto;padding:0 18px}}
header{{text-align:center;padding:56px 0 36px;background:radial-gradient(ellipse at top,#3a0a0d,transparent 70%)}}
header img{{width:110px;height:110px;border-radius:50%;border:3px solid var(--acc)}}
h1{{margin:14px 0 6px;font-size:clamp(30px,6vw,48px);letter-spacing:-.5px}}
.stats{{color:#fff;font-weight:600;margin:0 0 8px}}.sub{{color:var(--mut);max-width:640px;margin:0 auto 10px}}
.tags{{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:18px 0 24px;padding:0;list-style:none}}
.tags li{{background:#1f1f24;border:1px solid #2c2c33;border-radius:99px;padding:5px 12px;font-size:14px}}
.btn{{display:inline-block;background:var(--acc);color:#fff;text-decoration:none;font-weight:600;padding:12px 26px;border-radius:99px}}
.btn:hover,.btn:focus-visible{{background:#ff1f2b}}
h2{{font-size:22px;margin:34px 0 16px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:20px;padding-bottom:50px}}
.card{{background:var(--card);border-radius:14px;overflow:hidden;text-decoration:none;transition:transform .15s}}
.card:hover,.card:focus-visible{{transform:translateY(-3px)}}
.th{{position:relative}}.th img{{width:100%;aspect-ratio:16/9;object-fit:cover;display:block}}
.play{{position:absolute;inset:0;margin:auto;width:54px;height:38px;background:var(--acc);border-radius:10px}}
.play:after{{content:"";position:absolute;left:22px;top:11px;border-left:14px solid #fff;border-top:8px solid transparent;border-bottom:8px solid transparent}}
.card h3{{font-size:16px;font-weight:600;margin:12px 14px 4px}}.card small{{display:block;color:var(--mut);margin:0 14px 14px}}
.empty{{color:var(--mut)}}footer{{text-align:center;color:var(--mut);font-size:14px;padding:24px 0 40px;border-top:1px solid #222}}
@media (prefers-reduced-motion:reduce){{.card{{transition:none}}}}
</style></head><body>
<header><div class="wrap"><img src="{AVATAR}" alt="Unfiltered Ankur logo" width="110" height="110">
<h1>Unfiltered Ankur</h1>{stat_line}<p class="sub">{esc(DESC)}</p>
<ul class="tags"><li>&#128293; Top 3 / Top 5 horror movies</li><li>&#127909; Adventure &amp; thriller</li><li>&#128250; Netflix, Prime, Hotstar series</li><li>&#128142; Hidden gems</li><li>&#127919; Overrated ka verdict</li></ul>
<a class="btn" href="{CH}?sub_confirmation=1" target="_blank" rel="noopener">&#9654; Subscribe on YouTube</a></div></header>
<main class="wrap"><h2>Latest videos</h2><div class="grid">{cards}</div></main>
<footer>Time waste karne se pehle sach jaanna hai? <a href="{CH}">Subscribe karo aur bell icon dabao &#128276;</a></footer>
</body></html>
""", encoding="utf-8")
(ROOT / ".nojekyll").write_text("")
print(f"built: {len(vs)} videos")
