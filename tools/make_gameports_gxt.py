#!/usr/bin/env python3
import struct
import sys
import numpy as np
from PIL import Image
import ispc_texcomp_py as texcomp

ROOT = "."
PNG = ROOT + "/shell/icons/cat_gameports.png"
TEMPLATE = ROOT + "/shell/rco/texture/cat_game.gxt"
OUTPUT = ROOT + "/shell/rco/texture/cat_gameports.gxt"

def spread(v):
    v = np.asarray(v, dtype=np.uint32)
    v = (v | (v << 8)) & 0x00ff00ff
    v = (v | (v << 4)) & 0x0f0f0f0f
    v = (v | (v << 2)) & 0x33333333
    v = (v | (v << 1)) & 0x55555555
    return v

def swizzle(data, w, h, bpe):
    y, x = np.indices((h, w), dtype=np.uint32)
    tile = min(w, h)
    idx = (
        ((x // tile) + (y // tile) * (w // tile)) * tile * tile
        + (spread(x % tile) << 1)
        + spread(y % tile)
    ).reshape(-1)
    src = np.frombuffer(data, dtype=np.uint8).reshape(-1, bpe)
    out = np.empty_like(src)
    out[idx] = src
    return out.tobytes()

def main():
    with open(TEMPLATE, "rb") as f:
        header = bytearray(f.read(64))

    if len(header) != 64 or header[:4] != b"GXT\0":
        raise RuntimeError("La plantilla cat_game.gxt no es válida")

    width, height = struct.unpack_from("<HH", header, 56)
    fmt = struct.unpack_from("<I", header, 52)[0]
    layout = struct.unpack_from("<I", header, 48)[0]

    if (width, height, fmt, layout) != (64, 64, 0x87000000, 0):
        raise RuntimeError(
            f"Formato de plantilla inesperado: {width}x{height}, "
            f"format={fmt:#x}, type={layout:#x}"
        )

    image = Image.open(PNG).convert("RGBA")
    image = image.resize((64, 64), Image.Resampling.LANCZOS)
    rgba = image.tobytes("raw", "RGBA")

    surface = texcomp.RGBASurface(rgba, 64, 64, 64 * 4)
    linear = texcomp.CompressBlocksBC3(surface)

    if len(linear) != 4096:
        raise RuntimeError(f"DXT5 inesperado: {len(linear)} bytes")

    payload = swizzle(linear, 16, 16, 16)

    struct.pack_into("<I", header, 16, len(payload))
    struct.pack_into("<I", header, 36, len(payload))

    with open(OUTPUT, "wb") as f:
        f.write(header)
        f.write(payload)

    print("GXT GAMEPORTS generado:", OUTPUT)
    print("Dimensiones: 64x64")
    print("Formato: DXT5 / BC3")
    print("Tipo de textura:", layout)
    print("Datos:", len(payload), "bytes")
    print("Tamaño total:", len(header) + len(payload), "bytes")

if __name__ == "__main__":
    main()
