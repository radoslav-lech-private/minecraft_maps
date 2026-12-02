from mca_reader import Region
import numpy as np
import pyqtgraph as pg
from pathlib import Path
import sys



MIN_COORDS = (-1900,-900)
MAX_COORDS = (300,100)

def find_relevant_regions(min_coords,max_coords,path):

    min_z = min_coords[0]//512+int(np.sign(min_coords[0]))
    min_x = min_coords[1]//512+int(np.sign(min_coords[1]))
    max_z = max_coords[0]//512+int(np.sign(max_coords[0]))
    max_x = max_coords[1]//512+int(np.sign(max_coords[1]))
    rel_files = []
    for file_name in path.glob("r.*.*.mca"):

        _, z, x = file_name.stem.split(".")
        x = int(x)
        z= int(z)

        if x>=min_x and x<=max_x and z>=min_z and z<=max_z:
            rel_files.append(file_name)

    return(rel_files)
        

def get_surface_blocks(chunk):

    surface = np.full(
        (16,16),
        "minecraft:air",
        dtype=object
    )

    # highest sections first
    sections = sorted(
        chunk["sections"],
        key=lambda s: int(s["Y"]),
        reverse=True
    )


    for section in sections:
        blocks, palette = decode_block_states(section)
        section_y = int(section["Y"])
        for z in range(16):
            for x in range(16):
                # already found surface
                if surface[z,x] != "minecraft:air":
                    continue
                # search inside section from top down
                for y in range(15,-1,-1):
                    block_index = blocks[y,z,x]
                    block = palette[
                        int(block_index)
                    ]
                    if block != "minecraft:air":
                        surface[z,x] = block
                        break


    return surface

def decode_heightmap(packed):

    bits = 9
    mask = (1 << bits) - 1

    values = []

    bit_index = 0

    # convert longs to unsigned 64-bit
    longs = [
        int(v) & 0xffffffffffffffff
        for v in packed
    ]

    for i in range(256):

        start_long = bit_index // 64
        start_offset = bit_index % 64

        value = (
            longs[start_long]
            >> start_offset
        )

        bits_read = 64 - start_offset

        # value crosses a long boundary
        if bits_read < bits:

            value |= (
                longs[start_long + 1]
                << bits_read
            )

        values.append(
            value & mask
        )

        bit_index += bits


    return values

def get_block_from_chunk(chunk, x, y, z):

    section_y = y // 16

    local_y = y % 16


    for section in chunk["sections"]:

        if int(section["Y"]) == section_y:

            blocks, palette = decode_block_states(section)

            block_id = blocks[
                local_y,
                z,
                x
            ]

            return palette[
                int(block_id)
            ]


    return "minecraft:air"


def get_surface_blocks_fast(chunk):

    surface = np.empty(
        (16,16),
        dtype=object
    )


    # Decode Minecraft heightmap

    heights = decode_heightmap(
        chunk["Heightmaps"]["MOTION_BLOCKING_NO_LEAVES"]
    )

    heights = np.array(
        heights
    ).reshape(
        (16,16)
    )


    # Cache decoded sections

    section_cache = {}
    

    for section in chunk["sections"]:
        section_cache[int(section["Y"])] = (
            decode_block_states(section)
        )


    for z in range(16):
        for x in range(16):

            # Minecraft heightmap is absolute Y


            min_y = int(chunk["yPos"]) * 16
            y = heights[z,x] - 1
            print(heights[z,x])
        
            # print(get_block_from_chunk(chunk,0,y,0))


            section_y = y // 16
            local_y = y % 16


            if section_y in section_cache:

                blocks, palette = section_cache[section_y]
                block_index = blocks[
                    local_y,
                    z,
                    x
                ]
                block = palette[int(block_index)]

                if block == "minecraft:air":
                    surface[z,x] = "minecraft:unknown"
                else:
                    surface[z,x] = block
            else:
                surface[z,x] = "minecraft:air"
    return surface

def decode_block_states(section):

    import numpy as np

    block_states = section["block_states"]

    palette = block_states["palette"]

    palette_names = [
        str(block["Name"])
        for block in palette
    ]

    # Single block section (all air, all stone, etc.)
    if len(palette_names) == 1:

        return (
            np.zeros((16,16,16), dtype=np.uint16),
            palette_names
        )


    data = block_states["data"]

    bits = max(
        4,
        (len(palette_names)-1).bit_length()
    )

    mask = (1 << bits) - 1

    blocks = np.zeros(
        4096,
        dtype=np.uint16
    )


    values_per_long = 64 // bits


    index = 0

    for long_value in data:

        long_value = int(long_value)

        for i in range(values_per_long):

            if index >= 4096:
                break

            blocks[index] = (
                long_value >> (i * bits)
            ) & mask

            index += 1


    if np.max(blocks) >= len(palette_names):
        raise ValueError(
            f"Decoded invalid palette index "
            f"{np.max(blocks)} >= {len(palette_names)}"
        )


    # Minecraft order: Y, Z, X
    blocks = blocks.reshape(
        (16,16,16)
    )

    return blocks, palette_names


BLOCK_COLORS = {

    # Air / unknown
    "minecraft:air": (0, 0, 0),

    # Grass / vegetation
    "minecraft:grass_block": (127, 178, 56),
    "minecraft:short_grass": (127, 178, 56),
    "minecraft:tall_grass": (127, 178, 56),
    "minecraft:fern": (127, 178, 56),
    "minecraft:large_fern": (127, 178, 56),

    # Dirt family
    "minecraft:dirt": (151, 109, 77),
    "minecraft:coarse_dirt": (151, 109, 77),
    "minecraft:rooted_dirt": (151, 109, 77),
    "minecraft:podzol": (129, 86, 49),
    "minecraft:mycelium": (143, 119, 153),
    'minecraft:dirt_path': (210, 180, 140),

    # Sand / beaches / deserts
    "minecraft:sand": (218, 210, 158),
    "minecraft:red_sand": (190, 102, 33),
    "minecraft:gravel": (136, 136, 136),

    # Stone
    "minecraft:stone": (125, 125, 125),
    "minecraft:granite": (149, 104, 85),
    "minecraft:polished_granite": (149, 104, 85),
    "minecraft:diorite": (188, 188, 188),
    "minecraft:polished_diorite": (188, 188, 188),
    "minecraft:andesite": (127, 127, 127),
    "minecraft:polished_andesite": (127, 127, 127),

    # Deep underground
    "minecraft:deepslate": (80, 80, 80),
    "minecraft:tuff": (110, 108, 99),
    "minecraft:calcite": (220, 220, 210),

    # Ores (rarely visible on surface)
    "minecraft:coal_ore": (100, 100, 100),
    "minecraft:iron_ore": (216, 175, 147),
    "minecraft:copper_ore": (184, 115, 78),
    "minecraft:gold_ore": (220, 180, 50),
    "minecraft:diamond_ore": (85, 220, 220),
    "minecraft:emerald_ore": (50, 220, 100),

    # Water
    "minecraft:water": (38, 92, 230),
    "minecraft:ice": (160, 220, 255),
    "minecraft:packed_ice": (140, 200, 255),
    "minecraft:blue_ice": (110, 170, 255),

    # Snow
    "minecraft:snow": (240, 240, 240),
    "minecraft:snow_block": (240, 240, 240),

    # Leaves
    "minecraft:oak_leaves": (80, 160, 60),
    "minecraft:birch_leaves": (128, 167, 85),
    "minecraft:spruce_leaves": (70, 110, 50),
    "minecraft:jungle_leaves": (60, 170, 60),
    "minecraft:acacia_leaves": (100, 160, 60),
    "minecraft:dark_oak_leaves": (60, 110, 50),
    "minecraft:mangrove_leaves": (70, 140, 70),
    "minecraft:azalea_leaves": (100, 170, 80),
    "minecraft:flowering_azalea_leaves": (150, 170, 100),

    # Logs
    "minecraft:oak_log": (102, 81, 50),
    "minecraft:birch_log": (216, 207, 160),
    "minecraft:spruce_log": (90, 70, 45),
    "minecraft:jungle_log": (120, 90, 55),
    "minecraft:acacia_log": (170, 90, 45),
    "minecraft:dark_oak_log": (80, 60, 40),
    "minecraft:mangrove_log": (110, 55, 45),

    # Wood surfaces
    "minecraft:oak_planks": (162, 130, 78),
    "minecraft:birch_planks": (210, 190, 120),
    "minecraft:spruce_planks": (120, 90, 55),

    # Nether blocks
    "minecraft:netherrack": (110, 54, 50),
    "minecraft:soul_sand": (90, 70, 50),
    "minecraft:soul_soil": (80, 60, 50),
    "minecraft:basalt": (80, 80, 85),
    "minecraft:blackstone": (50, 45, 45),

    # End
    "minecraft:end_stone": (220, 220, 160),

    # Clay / mud
    "minecraft:clay": (160, 180, 180),
    "minecraft:mud": (90, 75, 65),
    "minecraft:muddy_mangrove_roots": (110, 90, 70),

    # Crops
    "minecraft:farmland": (120, 90, 50),
    "minecraft:hay_block": (190, 170, 50),

    # Structures
    "minecraft:cobblestone": (110,110,110),
    "minecraft:mossy_cobblestone": (90,120,90),
    "minecraft:brick_block": (150,80,70),
}

def surface_to_image(surface):

    img = np.zeros(
        (16,16,3),
        dtype=np.uint8
    )


    for z in range(16):
        for x in range(16):

            block = surface[z,x]

            img[z,x] = BLOCK_COLORS.get(
                block,
                (255,0,255)   # unknown blocks = pink
            )

    return img

def parse_region_coords(path):

    name = path.stem
    # r.-2.3

    _, rx, rz = name.split(".")

    return int(rx), int(rz)





# Path to the world's region folder, e.g. <world>/region or
# <world>/dimensions/minecraft/overworld/region
# Usage: python save_world.py [path/to/region]
region_folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("region")

# files = list(region_folder.glob("r.*.*.mca"))

files = find_relevant_regions(MIN_COORDS,MAX_COORDS,region_folder)

coords = [
    parse_region_coords(f)
    for f in files
]


xs = [c[0] for c in coords]
zs = [c[1] for c in coords]


min_rx = min(xs)
max_rx = max(xs)

min_rz = min(zs)
max_rz = max(zs)


world_img = np.zeros(
    (
        (max_rz-min_rz+1)*512,
        (max_rx-min_rx+1)*512,
        3
    ),
    dtype=np.uint8
)

n= len(files)
for i,file in enumerate(files):
    rx, rz = parse_region_coords(file)
    print(f"Processing {file.name} {i+1}/{n}")
    region = Region(str(file))
    region_img = np.zeros(
        (512,512,3),
        dtype=np.uint8
    )


    for cx in range(32):
        for cz in range(32):
            chunk = region.get_chunk(cx,cz)
            if chunk is None:
                continue
            if chunk["Status"] != "minecraft:full":
                continue       
            surface = get_surface_blocks(chunk)

            from collections import Counter

            missing = Counter()

            # for block in surface.flatten():
            #     if block not in BLOCK_COLORS:
            #         missing[block] += 1

            # print(missing.most_common(30))
            img = surface_to_image(surface)
            x0 = cx*16
            z0 = cz*16
            region_img[
                z0:z0+16,
                x0:x0+16
            ] = img
    # position in final map

    wx = (rx-min_rx)*512
    wz = (rz-min_rz)*512
    world_img[
        wz:wz+512,
        wx:wx+512
    ] = region_img

np.save("world_img.npy", world_img)

