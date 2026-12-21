"""Make the beat curve of the land shark song.

The land shark easter egg (website/website/static/website/js/landshark.js)
lets the shark fin rise and sink once on every "dun" of the song. It reads how
high the fin is over time from a JSON file next to the song. Run this again
when the song changes:

    python3 scripts/make_beat_curve.py website/website/static/website/sounds/jaws_short.wav

It writes jaws_short.beat.json next to the song. Needs ffmpeg.

Every "dun" is a swell in loudness with a quieter moment before the next one.
The script finds those quiet moments, and lets the fin rise at the start of
each swell and sink back down by the start of the next one.
"""

import array
import json
import math
import subprocess
import sys
from pathlib import Path

SAMPLE_RATE = 8000  # plenty to hear where the swells are
RATE = 60  # curve values per second of the song

SMOOTH = 0.2  # seconds: evens out the small wiggles within one dun
LOOK_AROUND = 0.6  # seconds before and after a quiet moment to compare it with
DIP = 0.2  # how much quieter a quiet moment must be than the loudness around it
MIN_DUN = 0.3  # seconds: quiet moments closer together than this count as one
MAX_DUN = 1.6  # seconds: longer swells are split, the dips between them were missed
SILENCE = 0.05  # loudness, compared to the loudest moment, below which the song is silent
TOP = 0.3  # part of each dun the fin takes to rise; it sinks in the rest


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


def smooth(values: list[float]) -> list[float]:
    half = round(SMOOTH * RATE / 2)
    result = []
    for i in range(len(values)):
        window = values[max(0, i - half) : i + half + 1]
        result.append(sum(window) / len(window))
    return result


def duns(loud: list[float]) -> list[float]:
    """The times in seconds where the duns start, and where the last one ends."""
    level = smooth(loud)
    around = round(LOOK_AROUND * RATE)
    quiet = []
    for i in range(1, len(level) - 1):
        if not level[i - 1] >= level[i] <= level[i + 1]:
            continue
        left = max(level[max(0, i - around) : i])
        right = max(level[i + 1 : i + around + 1])
        if min(left, right) - level[i] <= DIP * max(left, right):
            continue
        if quiet and i - quiet[-1] < MIN_DUN * RATE:
            if level[i] < level[quiet[-1]]:
                quiet[-1] = i
            continue
        quiet.append(i)

    loudest = max(loud) or 1
    sounding = [i for i, value in enumerate(loud) if value > SILENCE * loudest]
    if not sounding:
        return []
    starts = [sounding[0] / RATE] + [i / RATE for i in quiet if sounding[0] < i < sounding[-1]]
    starts.append(sounding[-1] / RATE)

    split = [starts[0]]
    for start, end in zip(starts, starts[1:]):
        parts = math.ceil((end - start) / MAX_DUN)
        split += [start + (end - start) * part / parts for part in range(1, parts + 1)]
    return split


def fin_height(progress: float) -> float:
    """How far up the fin is, 0 to 1, this far (0 to 1) through a dun."""
    if progress < TOP:
        return math.sin(progress / TOP * math.pi / 2)  # rise, slowing down at the top
    return 0.5 + 0.5 * math.cos((progress - TOP) / (1 - TOP) * math.pi)  # sink smoothly


def beat_curve(song: Path) -> list[float]:
    loud = loudness(song)
    times = duns(loud)
    curve = []
    dun = 0
    for i in range(len(loud)):
        time = i / RATE
        while dun + 1 < len(times) and time >= times[dun + 1]:
            dun += 1
        if dun + 1 < len(times) and time >= times[dun]:
            start, end = times[dun], times[dun + 1]
            curve.append(round(fin_height((time - start) / (end - start)), 3))
        else:
            curve.append(0)
    return curve


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    song = Path(sys.argv[1])
    target = song.with_suffix(".beat.json")
    target.write_text(json.dumps({"rate": RATE, "values": beat_curve(song)}, separators=(",", ":")) + "\n")
    print(f"Wrote {target}")
    print("Duns start at:", " ".join(f"{time:.2f}" for time in duns(loudness(song))[:-1]))


if __name__ == "__main__":
    main()
