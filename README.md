![GitHub](https://img.shields.io/github/license/vche/pytfi) [![GitHub release (latest by date)](https://img.shields.io/github/v/release/vche/pytfi)](https://github.com/vche/pytfi/releases) [![PyPI](https://img.shields.io/pypi/v/pytfi)](https://pypi.org/project/pytfi/) [![Downloads](https://pepy.tech/badge/pytfi)](https://pepy.tech/project/pytfi)

## What's pytfi

Python command lins interface and library for TFI (Transport For Ireland).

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
ttable = luas_cli.get_stop_live('sts')
print(f"Status: {ttable.status}")
print("Inbound:{tab.add_row([ttable.inbound[0].due}")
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
