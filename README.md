# Minecraft Map Renderer

A from-scratch **renderer for top-down Minecraft world maps**. It reads the game's binary region files (`.mca`) directly, decodes the compressed chunk data, finds the top visible block in every column and paints it in a colour from a hand-tuned palette. The result is a full map image of the world that you can browse in an interactive viewer.

## How it works

### 1. Reading region files — `mca_reader.py`

A small parser for the **Anvil region format**:

- Each `r.<x>.<z>.mca` file holds 32 × 32 chunks. The 4 KiB header stores, for each chunk, a 3-byte sector offset and a sector count.
- The reader seeks to the chunk, reads its length and compression type, **decompresses it with zlib**, and parses the result as **NBT** with `nbtlib`.

### 2. Decoding block data — `save_world.py`

- **Packed block states**: each 16³ chunk section stores block IDs as palette indices packed into 64-bit longs, with `max(4, ceil(log2(palette size)))` bits per entry. The decoder unpacks them into a `(Y, Z, X)` NumPy array and checks every index against the palette.
- **Surface detection**: sections are scanned from the top down and, for each column, the first non-air block is taken as the surface.
- **Heightmap decoding**: an alternative, faster method decodes the 9-bit `MOTION_BLOCKING_NO_LEAVES` heightmap to jump straight to the surface block. This includes values that span two 64-bit longs.
- **Region selection**: only region files that overlap the requested world-coordinate window (`MIN_COORDS` / `MAX_COORDS`) are processed.
- Only fully generated chunks (`Status == minecraft:full`) are rendered.

### 3. Colouring and stitching

- `BLOCK_COLORS` maps around 80 block types (grass, dirt, sand, stone, ores, water, ice, snow, leaves and logs per tree species, Nether and End blocks, crops, structures) to RGB colours. Unknown blocks show up in **magenta**, which makes missing palette entries easy to spot.
- Each chunk becomes a 16 × 16 tile, each region a 512 × 512 tile, and the regions are placed on one world canvas by their coordinates. The canvas is saved as `world_img.npy`.

### 4. Viewing — `plot_world.py`

It loads the rendered map and opens it in a **pyqtgraph `ImageView`** (PyQt6), which pans and zooms smoothly on large images.

## Getting started

```bash
python -m venv minecraft_env
minecraft_env\Scripts\activate          # Windows
pip install numpy nbtlib pyqtgraph PyQt6
```

1. Set the world area to render with `MIN_COORDS` and `MAX_COORDS` in `save_world.py`.
2. Render and view, passing the path to your world's region folder
   (e.g. `<world>/region` or `<world>/dimensions/minecraft/overworld/region`; defaults to `./region`):

```bash
python save_world.py "path/to/world/region"    # decodes regions → world_img.npy
python plot_world.py    # opens the interactive viewer
```

## Project structure

```
Minecraft_map/
├── mca_reader.py     # Anvil (.mca) region reader: header, zlib, NBT
├── save_world.py     # block-state & heightmap decoding, colouring, stitching
├── plot_world.py     # interactive pyqtgraph viewer
├── playground.py     # scratch file for experiments
└── .gitignore        # excludes the venv, region files and rendered output
```

## Tech stack

Python · NumPy · nbtlib · zlib · bit-level binary parsing · pyqtgraph · PyQt6

## Roadmap

- [ ] Hill shading from the heightmap for a 3D relief effect
- [ ] Biome-tinted grass, leaves and water
- [ ] Multiprocessing across region files
- [ ] PNG export and a tiled web map viewer

## Author

**Radosław Lech** — [GitHub](https://github.com/radoslavlech)

*Not affiliated with Mojang or Microsoft.*
