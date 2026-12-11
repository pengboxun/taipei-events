# Taipei events 台北活動

One page that gathers what's on in Taipei: concerts, theatre, dance, exhibitions, markets, festivals and family shows, with filters for date, category, free or ticketed, and district, plus search and an English/中文 switch.

## Where the events come from

| Source | How it updates |
|---|---|
| Ministry of Culture arts open data (文化部藝文活動) | Automatically, every day at 03:00 Taipei time |
| Culture Express Taipei (English) | Automatically, every day |
| Taipei Travel open API (臺北旅遊網, Taipei City Government): festivals and the event calendar, Chinese and English titles | Automatically, every day |
| Taiwan Tourism Administration event list (交通部觀光署, data.gov.tw dataset 7778), kept to Taipei City | Automatically, every day |
| `data/blogs.json`: Taipei blog round-ups (Taiwanderers, Taiwan Obsessed, cpok.tw, TVBS 食尚玩家) | By hand; past events drop off by themselves |
| `data/manual.json`: your own events | By hand |

Events already listed under the same name are skipped, so the newer feeds only add what the first two miss. `site/feed-stats.json` shows how many each one found and added.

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

## Pictures

* An event shows its own picture when its feed gives one: Culture Express Taipei's `ImageFile` and the Ministry of Culture's `imageUrl`. The picture is loaded from the source's own server and is not copied into this repo. The feeds' text is open government data; the pictures belong to the organisers, so the site only shows them next to the event they promote, linked to its page.
* Events whose link is an OPENTIX show page get that page's poster (its `og:image`), looked up once per show at each daily update, three at a time with a pause between requests. OPENTIX's robots.txt allows this.
* Every other event shows the picture for its category from `site/img/cat/`. Those were drawn for this site by `scripts/make_art.py` (original artwork, free to reuse). Run `python scripts/make_art.py site/img/cat` to redraw them, or drop in your own `music.svg`, `market.svg` and so on with the same names.
* `site/feed-stats.json` is written on every update and says how many events in each source came with a picture.

## Sources looked at and left out (Dec 2026)

| Source | Why it isn't pulled |
|---|---|
| KKTIX | No public site-wide feed; only per-organiser pages |
| Accupass | No public API; listings are the site's own content |
| Eventbrite, Meetup | Need an account and API token |
| Facebook events | No public access without an app review |
| Venue sites (Huashan 1914, Songshan Cultural Park, Taipei Music Center, livehouses) | No feed; most of their events already arrive through the Ministry of Culture data or OPENTIX |
| Techno Airlines and similar promoter pages | All rights reserved, so not shown publicly |
