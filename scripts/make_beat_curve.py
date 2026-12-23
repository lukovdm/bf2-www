"""Make the beat curve of the land shark song.

The land shark easter egg (website/website/static/website/js/landshark.js)
lets the shark fin rise and sink once on every "dun" of the song. It reads how
high the fin is over time from a JSON file next to the song. Run this again
when the song changes:

    python3 scripts/make_beat_curve.py website/website/static/website/sounds/jaws_short.wav --fast-from 7.7

It writes jaws_short.beat.json next to the song. Needs ffmpeg.

Every "dun" is a swell in loudness with a quieter moment before the next one.
The script finds those quiet moments, and lets the fin rise at the start of
each swell and sink back down by the start of the next one.

When the music speeds up, the swells run together. From --fast-from seconds
on, the fin rises on every note instead: wherever the song suddenly gets
louder. That is faster and a bit more chaotic.
"""

import argparse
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

# Notes in the fast part: a note starts where the song suddenly gets louder.
NOTE_LOOK_BACK = 0.1  # seconds: how far back to compare the loudness with
NOTE_RISE = 0.3  # how much louder, compared to the loudest moment around it
NOTE_AROUND = 1.0  # seconds before and after that count as "around it"
NOTE_MIN_GAP = 0.2  # seconds: notes closer together than this count as one
NOTE_HEIGHT = 0.5  # how far the fin moves on a note, compared to a dun; it stays up the rest
NOTE_EASE_IN = 0.5  # seconds to rise from the slow part to where the fast part moves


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


def notes(loud: list[float]) -> list[float]:
    """The times in seconds where the song suddenly gets louder."""
    back = round(NOTE_LOOK_BACK * RATE)
    around = round(NOTE_AROUND * RATE)
    rise = []
    for i, value in enumerate(loud):
        before = loud[max(0, i - back) : i] or [value]
        loudest = max(loud[max(0, i - around) : i + around + 1]) or 1
        rise.append((value - min(before)) / loudest)
    found = []
    for i in range(1, len(rise) - 1):
        is_peak = rise[i - 1] <= rise[i] >= rise[i + 1]
        if rise[i] > NOTE_RISE and is_peak and (not found or i / RATE - found[-1] >= NOTE_MIN_GAP):
            found.append(i / RATE)
    return found


def duns(loud: list[float], fast_from: float | None) -> list[float]:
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
    first, last = sounding[0] / RATE, sounding[-1] / RATE
    starts = [first] + [i / RATE for i in quiet if first < i / RATE < last]
    if fast_from is not None and first < fast_from < last:
        starts = [time for time in starts if time < fast_from] + [fast_from]
        starts += [time for time in notes(loud) if fast_from + NOTE_MIN_GAP <= time < last]
    starts.append(last)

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


def beat_curve(times: list[float], length: int, fast_from: float | None) -> list[float]:
    curve = []
    dun = 0
    for i in range(length):
        time = i / RATE
        while dun + 1 < len(times) and time >= times[dun + 1]:
            dun += 1
        if dun + 1 < len(times) and time >= times[dun]:
            start, end = times[dun], times[dun + 1]
            height = fin_height((time - start) / (end - start))
            if fast_from is not None and time >= fast_from:
                # Smaller movements near the top, after rising there from the slow part.
                rest = math.sin(min((time - fast_from) / NOTE_EASE_IN, 1) * math.pi / 2)
                height = NOTE_HEIGHT * height + (1 - NOTE_HEIGHT) * rest
            curve.append(round(height, 3))
        else:
            curve.append(0)
    return curve


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("song", type=Path)
    parser.add_argument("--fast-from", type=float, metavar="SECONDS", help="where the music speeds up")
    args = parser.parse_args()

    loud = loudness(args.song)
    times = duns(loud, args.fast_from)
    target = args.song.with_suffix(".beat.json")
    curve = beat_curve(times, len(loud), args.fast_from)
    target.write_text(json.dumps({"rate": RATE, "values": curve}, separators=(",", ":")) + "\n")
    print(f"Wrote {target}")
    print("Duns start at:", " ".join(f"{time:.2f}" for time in times[:-1]))


if __name__ == "__main__":
    main()
