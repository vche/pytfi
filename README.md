![GitHub](https://img.shields.io/github/license/vche/pytfi) [![GitHub release (latest by date)](https://img.shields.io/github/v/release/vche/pytfi)](https://github.com/vche/pytfi/releases) [![PyPI](https://img.shields.io/pypi/v/pytfi)](https://pypi.org/project/pytfi/) [![Downloads](https://pepy.tech/badge/pytfi)](https://pepy.tech/project/pytfi)

## What's pytfi

Python command lins interface and library for TFI (Transport For Ireland).

  * LUAS: Uses the official [forecasting api](https://data.gov.ie/dataset/luas-forecasting-api/resource/078346e0-fe7f-4e71-9c51-21c78520dc3d)
  * TFI bus: Uses TFI GTFS data through [tfi-gtfs rest api](https://github.com/seanblanchfield/tfi-gtfs). Requires it to be running


## Usage

### CLI
```sh
pyctfi --help
pytfi luas time -s sts
pytfi luas stops
```


### Python library
```python
from pytfi import LuasCli
luas_cli = LuasCli()

stops = luas_cli.get_stops()
print(stops)

stop_details = luas_cli.get_stop('sts')
print(f"Status: {stop_details.get_address()['display_name']}")
print(f"Is park ride: {stop_details.has_park}")
print(f"Inbound:{stop_details.get_live_data().inbound[0].due}")
```

## Development

### Installing sources projects

Get the project:
```sh
git clone https://github.com/vche/pytfi.git
cd pytfi
```

Install [pixi](https://pixi.sh/)

```sh
# Install dependencies and pytfi
pixi run build

# Run the binary
pixi run pytfi

# Or start a term
pixi shell

# Run tests
pixi run test
```
