#!/usr/bin/env python3
"""Build site/events.json for the Taipei events site.

Sources:
  * Ministry of Culture "activities near a point" open data (daily), several points across Taipei
  * Culture Express Taipei open data (English)
  * data/blogs.json  - events from Taipei blog round-ups, entered by hand
  * data/manual.json - your own hand-added events
If a feed can't be reached, its events come from data/snapshot.json instead,
so the site never goes blank. Standard library only.
"""
import concurrent.futures as cf
import datetime as dt
import json
import time
import re
import sys
import urllib.parse
import urllib.request
import zipfile
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "events.json"
TPE = dt.timezone(dt.timedelta(hours=8))
TODAY = dt.datetime.now(TPE).date().isoformat()

MOC_SRC = "Ministry of Culture arts feed"
CE_SRC = "Culture Express Taipei feed"
MOC_URL = "https://cloud.culture.tw/frontsite/opendata/activityOpenDataJsonAction.do"
CE_URL = "https://cultureexpress.taipei/OpenData/Event/E000003"
# (lat, lon, range in km) points that together cover Taipei City
POINTS = [
    (25.0430, 121.5160, 3), (25.0513, 121.5496, 3), (25.0330, 121.5650, 3),
    (25.0260, 121.5430, 3), (25.0340, 121.4990, 3), (25.0930, 121.5250, 3),
    (25.1320, 121.5000, 3), (25.0800, 121.5800, 3), (25.0550, 121.6100, 3),
    (24.9990, 121.5580, 3),
]
MOC_CAT = {"1": "music", "5": "music", "17": "music", "2": "theatre", "11": "theatre",
           "3": "dance", "4": "family", "6": "exhibition", "7": "talk", "19": "talk"}
DIST_RE = re.compile(r"^[臺台]北市\s*(\S{1,3}區)")
CATS = {"music", "theatre", "dance", "family", "exhibition", "festival", "market",
        "nightlife", "sports", "talk", "other"}


def get_json(url, timeout=60):
    req = urllib.request.Request(url, headers={"User-Agent": "taipei-events-site/1.0",
                                               "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8-sig"))


def day(s):
    """'2026/12/16 19:30:00' or '2026-12-16 ...' -> '2026-12-16'"""
    m = re.match(r"(\d{4})[/-](\d{1,2})[/-](\d{1,2})", s or "")
    return "%s-%02d-%02d" % (m.group(1), int(m.group(2)), int(m.group(3))) if m else ""


def https(u):
    return u if isinstance(u, str) and u.startswith("https://") else ""


IMG_KEY = re.compile(r"image|img|pic|photo|cover|banner", re.I)
FEED_KEYS = {}


def img_of(a):
    """First picture address in a feed record, as https (pages are served over https)."""
    for k, v in a.items():
        if not IMG_KEY.search(k):
            continue
        if isinstance(v, list):
            v = next((x for x in v if isinstance(x, str)), "")
        if isinstance(v, str):
            v = v.strip()
            if v.startswith("//"):
                v = "https:" + v
            elif v.startswith("http://"):
                v = "https://" + v[7:]
            if v.startswith("https://") and " " not in v and len(v) < 500:
                return v
    return ""


OPENTIX_RE = re.compile(r"^https://www\.opentix\.life/(?:program|event)/(\d{6,25})$")
OG_RE = [re.compile(r'<meta[^>]+property=["\']og:image["\'][^>]*content=["\']([^"\']+)', re.I),
         re.compile(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*property=["\']og:image', re.I)]
POSTER_STATS = {"pages": 0, "found": 0, "failed": 0}
SOURCE_STATS = {}


def opentix_poster(url):
    """The program's own picture (og:image) from its OPENTIX page. robots.txt allows crawling."""
    time.sleep(0.3)  # keep it gentle: at most a few requests a second in total
    req = urllib.request.Request(url, headers={"User-Agent": "taipei-events-site/1.0 (daily listing; one request per event)"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            head = r.read(200_000).decode("utf-8", "replace")
    except Exception:
        POSTER_STATS["failed"] += 1
        return ""
    for rx in OG_RE:
        m = rx.search(head)
        if m:
            u = m.group(1).replace("&amp;", "&").strip()
            if u.startswith("https://") and " " not in u and len(u) < 500:
                return u
    return ""


def add_posters(events):
    """Fill in missing pictures: first from another listing of the same OPENTIX show, then from its page."""
    by_id = {}
    for e in events:
        m = OPENTIX_RE.match(e.get("url") or "")
        if m and e.get("img"):
            by_id.setdefault(m.group(1), e["img"])
    todo = {}
    for e in events:
        m = OPENTIX_RE.match(e.get("url") or "")
        if not m or e.get("img"):
            continue
        if m.group(1) in by_id:
            e["img"] = by_id[m.group(1)]
        else:
            todo.setdefault(m.group(1), e["url"])
    todo = dict(list(todo.items())[:500])
    POSTER_STATS["pages"] = len(todo)
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        found = dict(zip(todo, ex.map(opentix_poster, todo.values())))
    for e in events:
        m = OPENTIX_RE.match(e.get("url") or "")
        if m and not e.get("img") and found.get(m.group(1)):
            e["img"] = found[m.group(1)]
    POSTER_STATS["found"] = sum(1 for v in found.values() if v)


def moc():
    seen, out = set(), []
    for lat, lon, rng in POINTS:
        q = urllib.parse.urlencode({"method": "doFindActivitiesNearBy", "lat": lat, "lon": lon, "range": rng})
        for a in get_json(MOC_URL + "?" + q):
            FEED_KEYS.setdefault("moc", sorted(a.keys()))
            raw = a.get("imageUrl")
            samp = FEED_KEYS.setdefault("moc_imageUrl_samples", [])
            if len(samp) < 8 and raw not in samp:
                samp.append(raw)
            uid = a.get("UID")
            if not uid or uid in seen:
                continue
            seen.add(uid)
            title = (a.get("title") or a.get("titile") or "").strip()
            sess = [s for s in (a.get("showInfo") or a.get("showinfo") or [])
                    if DIST_RE.match((s.get("location") or "").strip())]
            if not title or not sess:
                continue
            first = sess[0]
            dist = DIST_RE.match(first["location"].strip()).group(1).replace("台", "臺")
            days, start, end = set(), "", ""
            for s in sess:
                d0, d1 = day(s.get("time")), day(s.get("endTime")) or day(s.get("time"))
                if not d0:
                    continue
                if d1 > d0:  # long-running session such as an exhibition
                    start = min(start or d0, d0)
                    end = max(end or d1, d1)
                else:
                    days.add(d0)
            if start:  # treat as a date range
                days_list = []
                start = min([start] + sorted(days)) if days else start
                end = max([end] + sorted(days)) if days else end
            else:
                days_list = sorted(days)
                if not days_list:
                    continue
                start, end = days_list[0], days_list[-1]
            price = " ".join({(s.get("price") or "").strip() for s in sess} - {""})[:60]
            free = True if "免費" in price else (False if first.get("onSales") == "Y" else None)
            venue = first.get("locationName") or ""
            out.append(dict(id="m" + uid, zh=title, en="", cat=MOC_CAT.get(str(a.get("category")), "other"),
                            venue=venue, venueEn="", dist=dist, start=start, end=end, days=days_list,
                            free=free, price=price, src=MOC_SRC, ticket=a.get("sourceWebName") or "",
                            url=https(a.get("sourceWebPromote")) or https(a.get("webSales")), img=img_of(a)))
    return out


def ce_cat(c):
    c = (c or "").lower()
    for key, cat in (("exhib", "exhibition"), ("music", "music"), ("concert", "music"), ("dance", "dance"),
                     ("theat", "theatre"), ("drama", "theatre"), ("opera", "theatre"), ("child", "family"),
                     ("family", "family"), ("lecture", "talk"), ("talk", "talk"), ("festival", "festival")):
        if key in c:
            return cat
    return "other"


def ce():
    out = []
    for a in get_json(CE_URL):
        FEED_KEYS.setdefault("ce", sorted(a.keys()))
        if (a.get("City") or "").replace("台", "臺") != "臺北市":
            continue
        start = day(a.get("SessionStartDate") or a.get("StartDate"))
        end = day(a.get("SessionEndDate") or a.get("EndDate")) or start
        if not start or not a.get("Caption"):
            continue
        tt = a.get("TicketType") or ""
        area = (a.get("Area") or "").replace("台", "臺")
        out.append(dict(id="c" + str(a.get("ID")), zh="", en=a["Caption"].strip(), cat=ce_cat(a.get("Category")),
                        venue="", venueEn=a.get("Venue") or "", dist=area if area.endswith("區") else "",
                        start=start, end=end, days=[], free=True if "免費" in tt or "free" in tt.lower() else (False if tt else None),
                        price=(a.get("TicketPrice") or "")[:60], src=CE_SRC, ticket="",
                        url=https(a.get("WebsiteLink")) or https(a.get("TicketPurchaseLink")) or https(a.get("RelatedLink")),
                        img=img_of(a)))
    return out


# ---------- more official sources ----------
TT_SRC = "Taipei Travel"
TA_SRC = "Taiwan Tourism"
TT_URL = "https://www.travel.taipei/open-api/{lang}/Events/{kind}?page={page}"
TA_URL = "https://media.taiwan.net.tw/XMLReleaseAll_public/v2.0/Zh_tw/Event-json.zip"
ADDR_DIST = re.compile(r"[臺台]北市\s*(\S{1,3}區)")
HORIZON = (dt.date.fromisoformat(TODAY) + dt.timedelta(days=120)).isoformat()
WORD_CAT = (("音樂", "music"), ("演唱", "music"), ("concert", "music"), ("music", "music"), ("爵士", "music"),
            ("市集", "market"), ("market", "market"), ("展", "exhibition"), ("exhibit", "exhibition"),
            ("馬拉松", "sports"), ("路跑", "sports"), ("運動", "sports"), ("球", "sports"), ("marathon", "sports"),
            ("親子", "family"), ("兒童", "family"), ("講座", "talk"), ("講堂", "talk"), ("耶誕", "festival"), ("聖誕", "festival"), ("論壇", "talk"), ("舞", "dance"),
            ("劇", "theatre"), ("戲", "theatre"), ("電影", "other"), ("影展", "other"),
            ("節", "festival"), ("燈", "festival"), ("跨年", "festival"), ("祭", "festival"), ("festival", "festival"))


def word_cat(*texts, default="other"):
    """Category from the title first, then from the longer text."""
    for t in texts:
        t = (t if isinstance(t, str) else "").lower()
        for w, c in WORD_CAT:
            if w in t:
                return c
    return default


def get_raw(url, headers=None, timeout=90):
    req = urllib.request.Request(url, headers={"User-Agent": "taipei-events-site/1.0", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def in_window(start, end):
    return bool(start) and (end or start) >= TODAY and start <= HORIZON


def taipei_travel():
    """Taipei City Government's travel site: festivals, activities and the event calendar (zh and en)."""
    out, en_names = {}, {}
    for kind in ("Activity", "Calendar"):
        for lang in ("en", "zh-tw"):
            for page in range(1, 21):
                try:
                    d = json.loads(get_raw(TT_URL.format(lang=lang, kind=kind, page=page),
                                           {"Accept": "application/json"}).decode("utf-8-sig"))
                except Exception as err:
                    SOURCE_STATS.setdefault("Taipei Travel errors", []).append(f"{kind}/{lang}/{page}: {str(err)[:120]}")
                    break
                rows = d.get("data") or []
                if rows:
                    FEED_KEYS.setdefault("taipei_travel", sorted(rows[0].keys()))
                for a in rows:
                    key = f"{kind}-{a.get('id')}"
                    if lang == "en":
                        en_names[key] = (a.get("title") or "").strip()
                        continue
                    start, end = day(a.get("begin") or a.get("posted")), day(a.get("end"))
                    if not a.get("begin"):
                        continue  # news items without a date are not events
                    end = end or start
                    if not in_window(start, end):
                        continue
                    addr = a.get("address") or ""
                    m = ADDR_DIST.search(addr) or ADDR_DIST.search("臺北市" + (a.get("distric") or ""))
                    files = a.get("files") or []
                    pic = next((f.get("src") for f in files if isinstance(f, dict) and https(f.get("src") or "")), "")
                    out[key] = dict(id="t" + key, zh=(a.get("title") or "").strip(), en="",
                                    cat=word_cat(a.get("title"), a.get("description"), default="festival"),
                                    venue="", venueEn="", dist=(m.group(1).replace("台", "臺") if m else ""),
                                    start=start, end=max(end, start), days=[], free=None, price="",
                                    src=TT_SRC, ticket="", url=https(a.get("url")), img=pic)
                if len(rows) < 30:
                    break
    for key, e in out.items():
        e["en"] = en_names.get(key, "")
    return list(out.values())


def deep(o, *names):
    """First value found under any of these keys, searching nested dicts and lists."""
    if isinstance(o, dict):
        for n in names:
            if n in o and o[n] not in (None, "", [], {}):
                return o[n]
        for v in o.values():
            r = deep(v, *names)
            if r is not None:
                return r
    elif isinstance(o, list):
        for v in o:
            r = deep(v, *names)
            if r is not None:
                return r
    return None


def taiwan_tourism():
    """Tourism Administration's national event list, kept to Taipei City."""
    z = zipfile.ZipFile(BytesIO(get_raw(TA_URL, timeout=180)))
    name = next(n for n in z.namelist() if n.lower().endswith(".json"))
    data = json.loads(z.read(name).decode("utf-8-sig"))
    rows = deep(data, "Events", "Event", "Infos", "Info") or []
    if isinstance(rows, dict):
        rows = deep(rows, "Event", "Info") or []
    out = []
    for a in rows if isinstance(rows, list) else []:
        if not isinstance(a, dict):
            continue
        FEED_KEYS.setdefault("taiwan_tourism", sorted(a.keys()))
        if "臺北市" not in json.dumps(a.get("LocatedCities") or deep(a, "City", "Region") or "", ensure_ascii=False):
            continue
        start = day(str(deep(a, "StartDateTime", "Start", "StartTime") or ""))
        end = day(str(deep(a, "EndDateTime", "End", "EndTime") or "")) or start
        if not in_window(start, end):
            continue
        title = str(deep(a, "EventName", "Name") or "").strip()
        if not title:
            continue
        addr = json.dumps(deep(a, "PostalAddress", "Address", "Location") or "", ensure_ascii=False)
        m = ADDR_DIST.search(addr)
        imgs = deep(a, "Images", "Picture") or []
        pic = https(str(deep(imgs, "URL", "Url", "PictureUrl1") or "")) if not isinstance(imgs, str) else https(imgs)
        venue = deep(a, "Location", "LocationName")
        out.append(dict(id="a" + str(deep(a, "EventID", "Id", "ID") or len(out)), zh=title, en="",
                        cat=word_cat(title, json.dumps(a.get("EventClasses") or "", ensure_ascii=False), default="festival"),
                        venue=venue if isinstance(venue, str) else "", venueEn="",
                        dist=(m.group(1).replace("台", "臺") if m else ""), start=start, end=max(end, start), days=[],
                        free=None, price="", src=TA_SRC, ticket="",
                        url=https(str(deep(a, "WebsiteURL", "Website") or "")), img=pic))
    return out


def norm_title(t):
    t = (t or "").lower().replace("台", "臺")
    t = re.sub(r"20\d\d", "", t)
    return re.sub(r"[\s\W_]+", "", t)


def is_dupe(e, seen):
    for n in (norm_title(e.get("zh")), norm_title(e.get("en"))):
        if len(n) < 4:
            continue
        if n in seen or any(len(x) >= 4 and (x in n or n in x) for x in seen):
            return True
    return False


def manual():
    try:
        data = json.loads((ROOT / "data" / "manual.json").read_text("utf-8"))
    except Exception as e:  # a typo in the file shouldn't take the site down
        print("manual.json could not be read:", e, file=sys.stderr)
        return []
    out = []
    for i, m in enumerate(data.get("events") or []):
        start = day(m.get("start"))
        if not start or not m.get("title"):
            continue
        end = day(m.get("end")) or start
        out.append(dict(id="h%d" % i, zh=m.get("title", ""), en=m.get("title_en", ""),
                        cat=m.get("cat") if m.get("cat") in CATS else "other",
                        venue=m.get("place", ""), venueEn=m.get("place_en", ""), dist=m.get("dist", ""),
                        start=start, end=max(end, start), days=[], free=m.get("free"),
                        price=str(m.get("price") or "")[:60], src="Added by hand", ticket="", url=https(m.get("url")),
                        img=https(m.get("img"))))
    return out


def main():
    snap = json.loads((ROOT / "data" / "snapshot.json").read_text("utf-8"))["events"]
    events = []
    for name, fn, src in (("Ministry of Culture", moc, MOC_SRC), ("Culture Express", ce, CE_SRC)):
        try:
            got = fn()
            if not got:
                raise RuntimeError("no events returned")
            print(f"{name}: {len(got)} events")
        except Exception as e:
            got = [x for x in snap if x.get("src", "").startswith(src)]
            print(f"{name}: feed failed ({e}); using {len(got)} snapshot events", file=sys.stderr)
        events += got
    # reuse the English names worked out for the snapshot where titles or venues match
    en_title = {x["zh"]: x["en"] for x in snap if x.get("zh") and x.get("en")}
    en_venue = {x["venue"]: x["venueEn"] for x in snap if x.get("venue") and x.get("venueEn")}
    for e in events:
        if not e.get("en"):
            e["en"] = en_title.get(e.get("zh"), "")
        if not e.get("venueEn"):
            e["venueEn"] = en_venue.get(e.get("venue"), "")
    # extra official sources: skip anything already listed under the same name
    listed = events + json.loads((ROOT / "data" / "blogs.json").read_text("utf-8"))["events"] + manual()
    seen = {norm_title(e.get("zh")) for e in listed} | {norm_title(e.get("en")) for e in listed}
    seen.discard("")
    seen_urls = {e.get("url") for e in listed if e.get("url")}
    for name, fn in (("Taipei Travel", taipei_travel), ("Taiwan Tourism", taiwan_tourism)):
        try:
            got = fn()
            new = []
            for e in got:
                if not is_dupe(e, seen) and e["url"] not in seen_urls:
                    new.append(e)
                    seen.add(norm_title(e["zh"]))
                    if e["url"]:
                        seen_urls.add(e["url"])
            events += new
            print(f"{name}: {len(got)} events, {len(new)} new")
            SOURCE_STATS[name] = {"found": len(got), "added": len(new)}
        except Exception as e:
            print(f"{name}: skipped ({e})", file=sys.stderr)
            SOURCE_STATS[name] = {"error": str(e)[:200]}
    try:
        add_posters(events)
        print(f"OPENTIX posters: {POSTER_STATS}")
    except Exception as e:
        print(f"OPENTIX posters skipped ({e})", file=sys.stderr)
    blogs = json.loads((ROOT / "data" / "blogs.json").read_text("utf-8"))["events"]
    events += blogs + manual()
    keep = []
    for e in events:
        last = e["days"][-1] if e.get("days") else (e.get("end") or e.get("start") or "")
        if last < TODAY:
            continue
        if e.get("days"):
            e["days"] = [d for d in e["days"] if d >= TODAY]
        keep.append(e)
    OUT.write_text(json.dumps({"generated": TODAY, "events": keep}, ensure_ascii=False, separators=(",", ":")), "utf-8")
    print(f"wrote {len(keep)} events to {OUT.relative_to(ROOT)}")
    # small report so feed changes can be checked from the live site
    stats = {"generated": TODAY, "keys": FEED_KEYS, "opentix_posters": POSTER_STATS, "extra_sources": SOURCE_STATS,
             "cards_with_picture": sum(1 for e in keep if e.get("img")), "cards": len(keep),
             "with_img": {src: sum(1 for e in keep if e.get("src") == src and e.get("img"))
                          for src in sorted({e.get("src", "") for e in keep})},
             "total": {src: sum(1 for e in keep if e.get("src") == src) for src in sorted({e.get("src", "") for e in keep})}}
    (ROOT / "site" / "feed-stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    main()
