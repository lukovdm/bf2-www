"""Make the beat curve of the land shark song.

The land shark easter egg (website/website/static/website/js/landshark.js)
lets the shark fin rise on every note of the song and sink in between. It reads
when the notes are from a JSON file next to the song. Run this again when the
song changes:

    python3 scripts/make_beat_curve.py website/website/static/website/sounds/jaws_short.wav

It writes jaws_short.beat.json next to the song. Needs ffmpeg.
"""

import array
import json
import math
import subprocess
import sys
from pathlib import Path

SAMPLE_RATE = 8000  # plenty to hear where the notes are
RATE = 60  # curve values per second of the song

# Finding the notes: a note starts where the song suddenly gets louder.
LOOK_BACK = 0.1  # seconds: how far back to compare the loudness with
RISE = 0.3  # how much louder, compared to the loudest moment around it
LOCAL = 1.0  # seconds before and after that count as "around it"
MIN_GAP = 0.2  # seconds: notes closer together than this count as one

# The fin on each note: up in UP seconds, then sinking until the next note.
UP = 0.08
SINK = 0.25  # seconds for the fin to sink about two thirds of the way down


def loudness(song: Path) -> list[float]:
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
    return [
        math.sqrt(sum(x * x for x in samples[start : start + size]) / size)
        for start in range(0, len(samples) - size + 1, size)
    ]


def notes(loud: list[float]) -> list[float]:
    """The times in seconds where the notes start."""
    back = round(LOOK_BACK * RATE)
    local = round(LOCAL * RATE)
    rise = []
    for i, value in enumerate(loud):
        before = loud[max(0, i - back) : i] or [value]
        loudest = max(loud[max(0, i - local) : i + local + 1]) or 1
        rise.append((value - min(before)) / loudest)

    found = []
    for i in range(1, len(rise) - 1):
        is_peak = rise[i - 1] <= rise[i] >= rise[i + 1]
        if rise[i] > RISE and is_peak and (not found or i / RATE - found[-1] >= MIN_GAP):
            found.append(i / RATE)
    return found


def fin_height(since_note: float) -> float:
    """How far up the fin is, 0 to 1, this many seconds after a note."""
    if since_note < UP:
        return math.sin(since_note / UP * math.pi / 2)  # ease out
    return math.exp(-(since_note - UP) / SINK)


def beat_curve(song: Path) -> list[float]:
    loud = loudness(song)
    starts = notes(loud)
    curve = []
    for i in range(len(loud)):
        time = i / RATE
        heights = [fin_height(time - start) for start in starts if 0 <= time - start]
        curve.append(round(max(heights[-2:], default=0), 3))
    return curve


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    song = Path(sys.argv[1])
    target = song.with_suffix(".beat.json")
    curve = beat_curve(song)
    target.write_text(json.dumps({"rate": RATE, "values": curve}, separators=(",", ":")) + "\n")
    print(f"Wrote {target}")


if __name__ == "__main__":
    main()
