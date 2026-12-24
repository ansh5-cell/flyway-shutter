"""Phase 1: download three KLOT radar scans, print their fields and draw them.

Run it with:  python look_at_scans.py
It saves two pictures in docs/ and keeps the raw scans in data/.
"""

import os
from pathlib import Path
from urllib.request import urlretrieve

# Py-ART prints a long citation notice on import. This keeps the output readable.
os.environ["PYART_QUIET"] = "1"

import matplotlib.pyplot as plt
import numpy as np
import pyart
from matplotlib.colors import LinearSegmentedColormap

BUCKET = "https://unidata-nexrad-level2.s3.amazonaws.com"

# File names use UTC. Chicago was 5 hours behind UTC on these dates.
SCANS = {
    "quiet": ("Quiet night\nOct 1, 2023, 3:01 AM", "2023/10/01/KLOT/KLOT20231001_080127_V06"),
    "busy": ("Busy night\nOct 5, 2023, 2:59 AM", "2023/10/05/KLOT/KLOT20231005_075921_V06"),
    "rain": ("Same busy night, with rain\nOct 5, 2023, 12:00 AM", "2023/10/05/KLOT/KLOT20231005_050035_V06"),
}

# Rain drops look alike, so their correlation is close to 1. Birds and insects
# have uneven shapes and score lower. 0.95 is a common starting cutoff, not a
# perfect one.
RAIN_CORRELATION = 0.95

# The Chicago collision study measured migration in this ring around KLOT.
# Closer in, buildings and trees cause false echoes.
RING_START_M = 5_000
RING_END_M = 37_500

# One color getting darker for "how much", two colors for "which direction".
BLUES = LinearSegmentedColormap.from_list("blues", ["#cce3fd", "#6aabf1", "#257de0", "#0e3d7e"])
BLUE_RED = LinearSegmentedColormap.from_list("blue_red", ["#1757ac", "#84b9f3", "#efefef", "#f3a3a3", "#b32425"])


def download(key):
    """Download one scan, unless we already have it."""
    path = Path("data") / Path(key).name
    if not path.exists():
        path.parent.mkdir(exist_ok=True)
        print("Downloading", path.name)
        # Use a temporary name first, so a broken download is never mistaken
        # for a finished file on the next run.
        partial = path.with_suffix(".partial")
        urlretrieve(f"{BUCKET}/{key}", partial)
        partial.rename(path)
    return path


def signal_strength(reflectivity, correlation):
    """Average echo strength in dBZ, leaving out echoes that look like rain."""
    looks_like_rain = np.ma.filled(correlation, 0) >= RAIN_CORRELATION
    no_echo = np.ma.getmaskarray(reflectivity)

    # dBZ is a logarithmic scale, so it must become plain numbers before we
    # average it, and dBZ again afterwards.
    plain = 10 ** (np.ma.filled(reflectivity, 0) / 10)
    # Empty air counts as zero. Skipping it would make a quiet night look busy.
    plain[looks_like_rain | no_echo] = 0

    average = plain.mean()
    return 10 * np.log10(average) if average > 0 else -np.inf


def ring_strength(radar):
    """Signal strength in the ring around the radar, from the lowest tilt."""
    lowest = radar.extract_sweeps([0])
    distance = lowest.range["data"]
    in_ring = (distance >= RING_START_M) & (distance <= RING_END_M)
    reflectivity = lowest.fields["reflectivity"]["data"][:, in_ring]
    correlation = lowest.fields["cross_correlation_ratio"]["data"][:, in_ring]
    return signal_strength(reflectivity, correlation)


def print_fields(radar):
    """Show what is inside one file. Sweep 0 and 1 are the same tilt, done twice."""
    print("\nFields in one scan (count of points that have a value)")
    for sweep in (0, 1):
        one_sweep = radar.extract_sweeps([sweep])
        print(f"  Sweep {sweep}, tilted {radar.fixed_angle['data'][sweep]:.1f} degrees")
        for name, field in one_sweep.fields.items():
            print(f"    {name:32} {field['units']:18} {field['data'].count():>8,}")


def draw(axis, radar, field, sweep, colors, low, high):
    """Draw one field as a map, with the radar in the middle."""
    x, y, _ = radar.get_gate_x_y_z(sweep)
    values = radar.get_field(sweep, field)
    image = axis.pcolormesh(x / 1000, y / 1000, values, cmap=colors, vmin=low, vmax=high, rasterized=True)
    axis.set(xlim=(-100, 100), ylim=(-100, 100), aspect="equal", xticks=[-100, 0, 100], yticks=[-100, 0, 100])
    axis.tick_params(colors="#666666", labelsize=8, length=0)
    for side in axis.spines.values():
        side.set_color("#d9d9d9")
    return image


def draw_two_nights(radars):
    figure, axes = plt.subplots(1, 2, figsize=(10, 4.9), layout="constrained")
    for axis, name in zip(axes, ["quiet", "busy"]):
        image = draw(axis, radars[name], "reflectivity", 0, BLUES, -10, 40)
        axis.set_title(f"{SCANS[name][0]}\nSignal: {ring_strength(radars[name]):.0f} dBZ", fontsize=11)
    axes[0].set_ylabel("km north of the radar", color="#666666")
    figure.supxlabel("km east of the radar", color="#666666", fontsize=10)
    figure.colorbar(image, ax=axes, label="Echo strength (dBZ)", shrink=0.9)
    figure.savefig("docs/two_nights.png", dpi=150)


def draw_rain_check(radars):
    # Velocity comes from sweep 1. In sweep 0 it is empty.
    rows = [
        ("reflectivity", 0, BLUES, -10, 40, "Echo strength (dBZ)"),
        ("cross_correlation_ratio", 0, BLUES, 0.5, 1.0, "Correlation"),
        ("velocity", 1, BLUE_RED, -28, 28, "Speed away from radar (m/s)"),
    ]
    figure, axes = plt.subplots(3, 3, figsize=(10.5, 9.8), layout="constrained")
    for row, (field, sweep, colors, low, high, label) in zip(axes, rows):
        for axis, name in zip(row, SCANS):
            image = draw(axis, radars[name], field, sweep, colors, low, high)
        figure.colorbar(image, ax=row, label=label, shrink=0.85)
    for axis, name in zip(axes[0], SCANS):
        axis.set_title(SCANS[name][0], fontsize=10)
    figure.supxlabel("km east of the radar", color="#666666", fontsize=10)
    figure.supylabel("km north of the radar", color="#666666", fontsize=10)
    figure.savefig("docs/rain_check.png", dpi=130)


def main():
    Path("docs").mkdir(exist_ok=True)
    radars = {name: pyart.io.read_nexrad_archive(str(download(key))) for name, (_, key) in SCANS.items()}

    print_fields(radars["busy"])
    print("\nSignal near the radar, with rain-like echoes left out")
    for name, radar in radars.items():
        print(f"  {name:6} {ring_strength(radar):5.1f} dBZ")

    draw_two_nights(radars)
    draw_rain_check(radars)
    print("\nSaved docs/two_nights.png and docs/rain_check.png")


if __name__ == "__main__":
    main()
