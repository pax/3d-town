# 3D town renderer

## Quick start

From a clone to the synthetic fixture in the viewer. It needs `git`, `uv` (Python 3.12 comes through it), Node and `pnpm`. It needs no download of town data.

```sh
git clone <this repository> 3d-town && cd 3d-town
cd pipeline && uv run python -m pipeline --fixture      # writes viewer/public/towns/fixture-py and fixture-tiled
cd ../viewer && pnpm install && pnpm dev --port 5190
```

Open http://localhost:5190/#t=fixture-py (the tiled fixture: `#t=fixture-tiled`). You see nine synthetic buildings on a flat plot. A real town needs the data sources: see `docs/guide/README.md`, section 3.5. The two fixture manifests in git lack the key `stats.selections`, so `git status` shows two changed files after the first step. This is harmless.

Start with the [Brașov pilot decision summary](docs/pilot-decision.md).

[All data sources and city coverage](docs/data-sources.md) · [Height data, Google terms and heritage partnerships](docs/height-sources.md) · [Original brief](docs/romanian-town-maps.md) · [Printable PDF](docs/romanian-town-maps.pdf)

The report compares the ten references below, checks Romanian building data and proposes a Brașov pilot. The [evidence folder](docs/evidence/) contains both the OSM sample and the EUBUCCO height matches. The [audit scripts](scripts/) reproduce the checks. Earlier briefs and the Cartografia prototype are in [reference material](docs/reference/).

## Examples

- https://smallsf.com/about https://news.ycombinator.com/item?id=50603589
- https://p.migdal.pl/warsaw-vibe-voxel/ https://github.com/stared/warsaw-vibe-voxel https://news.ycombinator.com/item?id=50339221
- https://miniworld.marceloeduardo.com/ https://marceloeduardo.com/pixel-lora-training.html
- https://brajeshwar.com/misc/london-southbank/
- https://manipur.oinam.com/ https://manipur.oinam.com/about
- https://beta.streetsofprague.com/
- https://mnml.ro/stb
- https://isometricseattle.fun/
- https://tinyrj.com/
- https://bb.jest.pro/
