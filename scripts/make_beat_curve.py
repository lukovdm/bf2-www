"""Make the beat curve of the land shark song.

The land shark easter egg (website/website/static/website/js/landshark.js)
lets the shark fin dip on the beat of the song. It reads how loud the song is
over time from a JSON file next to the song. Run this again when the song
changes:

    python3 scripts/make_beat_curve.py website/website/static/website/sounds/jaws_short.wav

It writes jaws_short.beat.json next to the song. Needs ffmpeg.
"""

import array
import json
import math
import subprocess
import sys
from pathlib import Path

SAMPLE_RATE = 48000
RATE = 60  # loudness values per second of the song
RELEASE = 0.8  # how much of a dip is left one value later, so the fin rises smoothly
CONTRAST = 1.5  # higher makes soft notes smaller compared to loud ones


def beat_curve(song: Path) -> list[float]:
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(song), "-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "s16le", "-"],
        check=True,
        capture_output=True,
    ).stdout
    samples = array.array("h")
    samples.frombytes(raw)
    if sys.byteorder == "big":
        samples.byteswap()

    size = SAMPLE_RATE // RATE
    curve = []
    previous = 0.0
    for start in range(0, len(samples) - size + 1, size):
        window = samples[start : start + size]
        loudness = math.sqrt(sum(x * x for x in window) / size)
        # Dip at once on a note, rise back slowly after it.
        previous = max(loudness, previous * RELEASE)
        curve.append(previous)

    loudest = max(curve) or 1
    return [round((value / loudest) ** CONTRAST, 3) for value in curve]


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    song = Path(sys.argv[1])
    target = song.with_suffix(".beat.json")
    target.write_text(json.dumps({"rate": RATE, "values": beat_curve(song)}, separators=(",", ":")) + "\n")
    print(f"Wrote {target}")


if __name__ == "__main__":
    main()
