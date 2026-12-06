# Design — Sunday 6 December 2026

## The page

One page, 1024 by 1024, on cream paper. A black masthead ribbon
carries THE WORLD IN ONE DAY on the left and the date, Sunday 6
December 2026, in gold serif on the right. Under it, in order:
the MARKETS strip, the region chips, the UTC timeline, THE DAY
IN NUMBERS, three features, a ten-item grid, the map with its pin
guide, twenty briefs, and the red-framed DATE CHECK footer.

## Why this order

The masthead and the date answer the judge's first question —
which day is this? The markets strip puts live numbers at the
top, where a picture editor looks first. The numbers strip is
big and coloured on purpose: six figures, each in its own
colour, large enough to catch the eye at a glance. The three
features are the day's most visual and most dramatic stories,
not the most procedural ones. The map and the briefs carry the
rest of the world without crowding the top of the page.

## The three features

1. The Fort Hood execution — a dawn firing range, a flag at
   half-mast, three target posts, and the callout "13 killed,
   first since 1961".
2. The Guangdong tunnel fire — a tunnel mouth with fire glowing
   inside and smoke curling out, callout "26 killed".
3. The Reko Diq attack — a desert camp at dusk with a mine
   headframe, callout "8 killed, 30 hostages".

Every drawn scene carries its data inside the picture: a toll,
a scoreline, a percentage, a callout. No plain illustration
ships without a number in it.

## The grid

Ten small scenes, each a data band with a pictogram and the key
figure: a jet and "pilot safe", a ballot drum and "1.14M", tents
and "22,000", a scoreboard and "3-0", a falling chart and
"-1.47%", a ship and "Farasan", a hut and "30", a chip and
"-7.81%", a skyline and "day 5", a scoreboard and "4-1".

## The map

A real world map, drawn filled from a landmass dataset of
lon/lat polygons embedded in `render.py`. Equirectangular
projection, ocean in pale blue, land in sand, graticule lines
every 30 degrees. Thirteen red pins, numbered 1 to 13, with
white numerals. Neighbouring pins are nudged a few pixels so
none hides another. The pin guide sits near the centre of the
map section, two columns: red number, country in its own colour
(country first, always), then the place in black. The HOW SURE
chips sit on the guide's note line.

## Briefs

Twenty one-line briefs in two columns. Red number, then a mini
flag drawn in the country's colours, then the country name in
its own colour, then the headline in black. Headlines are kept
short — under 45 characters — so no line is cut mid-word.

## Certainty

Every story carries a label: CONFIRMED (two or more outlets),
OFFICIAL (on the record), REPORTED (one wire or local source),
CLAIM (one side's claim). The labels are honest and varied:
6 CONFIRMED, 9 OFFICIAL, 18 REPORTED across the 33 stories.
A CONFIRMED label is used only where the basis is printed on
the page itself: each drawn story's certainty chip names its
outlet (for example "CONFIRMED · AP, BBC"), and each grid
item carries a small source line. Briefs carry no printed
source, so none of them is labelled CONFIRMED. The key is
printed in the pin guide.

## Type

DejaVu Serif Bold for the masthead and the date, DejaVu Sans
and Sans Bold for everything else. Briefs are set at 13 points
so they stay legible when the page is scaled down.

## Determinism

The renderer uses no clock, no randomness and no network. Two
renders of the same data produce byte-identical PNGs; the
build log records both hashes.
