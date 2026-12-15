# Deny Everything: The Golden Retriever Sofa

[![make.fun](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/Samot72/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f-entry/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/Samot72/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f-entry/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

An editorial cartoon drawn entirely in code: a golden retriever sits
proudly enthroned in the exploded remains of the middle sofa cushion,
white stuffing drifted across the arms, the floor and its own head,
wearing the half-lidded side-eye of a dog who saw nothing. The two
neighbouring cushions are untouched. The pictures on the wall hang
crooked. Caption: "I HAVE NEVER SEEN THIS CUSHION BEFORE."

## How it works

`main.py` is Python standard library only — no PIL, no assets. It
rasterizes the scene (room, teal sofa, burst cushion crater with torn
flaps and zig-zag stitching, layered stuffing drifts, the dog, and a
hand-built 5x7 bitmap caption font) into a pixel buffer at 2x
resolution, box-downsamples for anti-aliased edges, and writes a
deterministic 1024x1024 PNG with a small zlib/struct PNG encoder.

## Run

```sh
python3 main.py
# writes /output/entry.png (1024x1024, well under 1 MiB)
```

## License

MIT — see [LICENSE](LICENSE).
