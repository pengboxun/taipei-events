# Taipei events 台北活動

One page that gathers what's on in Taipei: concerts, theatre, dance, exhibitions, markets, festivals and family shows, with filters for date, category, free or ticketed, and district, plus search and an English/中文 switch.

## Where the events come from

| Source | How it updates |
|---|---|
| Ministry of Culture arts open data (文化部藝文活動) | Automatically, every day at 03:00 Taipei time |
| Culture Express Taipei (English) | Automatically, every day |
| `data/blogs.json`: Taipei blog round-ups (Taiwanderers, Taiwan Obsessed, cpok.tw, TVBS 食尚玩家) | By hand; past events drop off by themselves |
| `data/manual.json`: your own events | By hand |

If a feed can't be reached on a given day, the site falls back to the copy in `data/snapshot.json` (Dec 11, 2026), so it never goes blank.

## Adding an event for everyone

Edit `data/manual.json` on GitHub (pencil icon), copy the `example` block into the `events` list, change it, and commit. The site rebuilds in a few minutes.

```json
{"title": "Friday jazz night", "start": "2026-12-18", "end": "2026-12-18", "place": "Some bar",
 "dist": "大安區", "cat": "music", "free": false, "price": "NT$300", "url": "https://..."}
```

`cat` is one of `music, theatre, dance, family, exhibition, festival, market, nightlife, sports, talk, other`. `dist` is the Chinese district name, such as `中正區`.

The "Add an event" form on the page itself saves to that visitor's browser only.

## How it's built

* `site/index.html` is the whole page, no build step.
* `scripts/collect.py` (Python standard library only) writes `site/events.json`.
* `.github/workflows/pages.yml` runs the collector and publishes `site/` to GitHub Pages on every push, every day, and on demand from the Actions tab.

Run it locally with `python scripts/collect.py`, then open `site/index.html` through any static server, for example `python -m http.server -d site`.
