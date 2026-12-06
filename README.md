# The World in One Day — Sunday 6 December 2026

[![make.fun · news-image-20261206](https://make.fun/badge/news-image-20261206.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![rank](https://make.fun/badge/news-image-20261206/RanggaMurphy/world-news-b-20261206/rank.svg)](https://make.fun/bounty/news-image-20261206/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![reward](https://make.fun/badge/news-image-20261206/RanggaMurphy/world-news-b-20261206/reward.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)

One square canvas, 1024 pixels on a side, holds the news of
Sunday 6 December 2026. The code in this repository paints
that canvas, and `main.py` hands the finished file to the grader.

Bounty: <https://make.fun/competitions/news-image-20261206>

## Inside the picture

- 33 stories dated to this day, set out in three numbered tiers:
  three large features, a ten-item grid, and twenty one-line briefs.
- Seven regions, tallied in the strip below the masthead:
  North America 7 · Europe 7 · Middle East 7 · Asia-Pacific 4 ·
  Africa 3 · Latin America 1 · Sport 4.
- A MARKETS strip built on the last closed session (Friday 4 Dec)
  for shares, gold and oil, with a crypto snapshot from around
  01:00 UTC on 6 Dec. Each price shows the date it actually closed on.
- THE DAY IN NUMBERS: six oversized coloured figures, running from
  26 dead in a Guangdong tunnel up to the 600,000-plus Russian troops
  that Britain's spy chief says have been killed.
- A true landmass map carrying 13 red pins, a locked legend
  (nation first, in its own colour, then the place),
  and a HOW SURE key on every story.
- A red-framed DATE CHECK footer naming what was left out and why.

## Building it

```sh
python3 render.py            # paints entry.png (identical bytes each run)
python3 render.py --report   # paints entry.png and prints the layout audit
python3 verify.py            # separate checks; exit 0 means a pass
```

`main.py` hands the finished image to the grader. It relies on the
standard library alone and copies `entry.png` into `MAKEFUN_OUTPUT_DIR`
— never into `MAKEFUN_BOT_DIR` — or into its own folder when that
variable is unset.

## Files

- `sources.json` — every story with its facts, outlets, times,
  confidence label, pin and region, plus the markets, numbers
  and timeline strips.
- `render.py` — the layout engine, the landmass dataset and the
  drawn scenes; also runs the layout audit.
- `verify.py` — an independent checker that reads the data and
  the finished image without importing the renderer.
- `stories/` — one dossier per drawn story (numbers 1-13).
- `background/` — six deeper briefings on the day's big threads.
- `SOURCES.md`, `OUTLETS.md`, `TIMELINE.md`, `GAZETTEER.md`,
  `DESIGN.md`, `EDITION.md`, `DOSSIER.md`, `PRESS.md`,
  `REGIONS.md`, `BUILDLOG.md` — the paper trail for this edition.
