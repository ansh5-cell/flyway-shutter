# Flyway Shutter

A digital concept: a window shutter that closes on heavy bird migration nights, driven by a data pipeline that reads weather radar. The shutter isn't for sale and will not be manufactured.

**Status:** phase 1, looking at real radar data. There is no pipeline yet.

## Run it

You need Python 3.14. In the Terminal, inside this folder:

```
python3.14 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python look_at_scans.py
```

The script downloads three radar scans (about 30 MB) and saves two pictures in `docs/`. Run the tests with `pytest`.

## What the pictures show

![Quiet and busy night](docs/two_nights.png)

Both scans were taken at about 3 AM Chicago time. The echo near the radar was 8 dBZ on the quiet night and 30 dBZ on the busy one. dBZ is a logarithmic scale, so that is about 160 times stronger.

![Rain check](docs/rain_check.png)

Rain shows up as solid dark patches in the correlation row. Birds and insects look speckled.

## Limits

- The radar can't tell birds from insects here, so this is a *migration signal*, not a bird count.
- The rain rule is one simple cutoff. Some rain still gets through, mostly at the edges of storms.
- The quiet night was chosen after comparing one evening scan from each of 36 nights in fall 2023. It was one of the weaker dry ones, not a random pick.

## Fields in a radar file

| Field | Plain meaning |
|---|---|
| `reflectivity` | How strong the echo is |
| `velocity` | Speed toward (negative) or away from (positive) the radar |
| `cross_correlation_ratio` | How alike the echoes are. Rain is close to 1 |
| `spectrum_width` | How mixed the speeds are |
| `differential_reflectivity` | Whether targets look wider than they are tall |
| `differential_phase` | Signal delay between the two wave directions |
| `clutter_filter_power_removed` | How much echo from the ground was filtered out |

The lowest tilt is stored as two sweeps. Sweep 0 holds correlation, and sweep 1 holds velocity. Reading only the first sweep would leave velocity empty.

## Credits

Radar data: NOAA NEXRAD Level II, from the [NOAA open data archive on AWS](https://registry.opendata.aws/noaa-nexrad/). NOAA does not endorse this project. Radar files are read with [Py-ART](https://arm-doe.github.io/pyart/). The 5 to 37.5 km ring follows Van Doren et al. (2021), *Drivers of fatal bird collisions in an urban center*.
