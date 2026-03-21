![GitHub](https://img.shields.io/github/license/vche/pytfi) [![GitHub release (latest by date)](https://img.shields.io/github/v/release/vche/pytfi)](https://github.com/vche/pytfi/releases) [![PyPI](https://img.shields.io/pypi/v/pytfi)](https://pypi.org/project/pytfi/) [![Downloads](https://pepy.tech/badge/pytfi)](https://pepy.tech/project/pytfi)

## What's pytfi

Python command lins interface and library for TFI (Transport For Ireland).

## Usage

### CLI
```sh
pyctfi --help
```


### Python library
```python
from pytfi.cli import RadarrCli
radarr_cli = RadarrCli('http://192.168.0.199:7878', '5f5e32qf3ff8463e9f3d2388af0fd3e8')
radarr_cli.add_movie(imdb_id="tt1234", quality=1)
movie = radarr_cli.get_movie(12)
print(movie.title)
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
