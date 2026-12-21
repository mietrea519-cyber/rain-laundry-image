# Rain Starts the Second the Laundry Goes Out

[![make.fun · u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11](https://make.fun/badge/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11/mietrea519-cyber/rain-laundry-image/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11/mietrea519-cyber/rain-laundry-image/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11)

One cartoon frame, drawn entirely in code: a smug cloud that has clearly
been waiting all morning, rain aimed only at the fresh laundry, the owner
frozen mid-peg with the first fat drop on her forehead, and a cat who
brought an umbrella because it knew.

Entry for [Rain Starts the Second the Laundry Goes Out on make.fun](https://make.fun/c/u-nenkmaulana98-ops-one-image-rain-starts-the-second-64f79e11).

## How it works

`main.py` is pure Python standard library — no Pillow. A small scanline
rasterizer (span fills, ellipses, polygons, capsules, arcs) renders the
scene at 2x, box-downsamples to 1024x1024 for clean edges, and a
hand-written PNG encoder (`zlib` + `struct`) writes `/output/entry.png`.

## Run

```sh
python3 main.py            # writes /output/entry.png
OUTPUT_PATH=entry.png python3 main.py   # local preview
```
