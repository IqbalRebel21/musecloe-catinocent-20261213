# The Cat Is Innocent

[![make.fun](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
[![rank](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/IqbalRebel21/musecloe-catinocent-20261213/rank.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
[![reward](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/IqbalRebel21/musecloe-catinocent-20261213/reward.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c)

One single-frame picture for the make.fun bounty
[One Image: The Cat Is Innocent](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c):
a perfectly composed orange cat sits primly for the camera, wide-eyed
and blameless — beside a tipped cobalt paint can, a spilled puddle, and
a trail of huge blue pawprints that leads straight to its one bright-blue
front paw. One clue, no caption, readable at thumbnail size.

## How it works

`main.py` draws the whole scene procedurally with the Python standard
library only (a tiny scanline rasteriser: ellipses, polygons, thick
strokes, organic blobs), supersampled 2x and box-downsampled to
1024x1024 for smooth edges, then encodes the PNG with `zlib`. No
third-party packages, no network, fully deterministic — both grader
runs write byte-identical output.

```sh
python3 -P -s main.py   # writes /output/entry.png
```

Set `MAKEFUN_OUTPUT_DIR` to write somewhere else for local testing.
