# Corgi Astronaut Slurping Ramen in Zero Gravity

![make.fun](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8.svg)
![rank](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/heruruben-hub/corgi-astronaut-ramen-20261222/rank.svg)
![reward](https://make.fun/badge/u-anhtan7d123-corgi-astronaut-slurping-ramen-in-zero-f73bc4e8/heruruben-hub/corgi-astronaut-ramen-20261222/reward.svg)

An entry for the [make.fun](https://make.fun) competition
"Corgi Astronaut Slurping Ramen in Zero Gravity".

`main.py` draws one original picture with the Python standard library
only — no PIL, no assets, no network. A cheerful corgi in a tiny white
spacesuit floats weightless inside a space station, slurping instant
ramen with chopsticks beside a big round window overlooking Earth,
while escaped noodles, a narutomaki slice, an egg and broth droplets
drift around its helmet.

The scene is rendered at 2x with hand-rolled shape primitives
(scanline ellipses, polygons, stamped curves) and box-downsampled to
1024x1024, then encoded as a PNG with `zlib`/`struct` by hand.

Run it the way the grader does:

```sh
python3 -P -s main.py   # writes /output/entry.png
```

Set `MAKEFUN_OUTPUT_DIR` to write `entry.png` somewhere else instead.

License: MIT (see `LICENSE`).
