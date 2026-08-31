#!/usr/bin/env python3

import argparse
from pathlib import Path

from littlefs import LittleFS

BLOCK_SIZE = 256
BLOCK_COUNT = 1008
READ_SIZE = 1
PROG_SIZE = 256
CACHE_SIZE = 256
LOOKAHEAD_SIZE = 256

FILESYSTEM_SIZE = BLOCK_SIZE * BLOCK_COUNT


def copy_to_lfs(fs, host_path, lfs_path="/"):
    host_path = Path(host_path)

    for entry in sorted(host_path.iterdir()):
        lfs_entry = (
            f"{lfs_path.rstrip('/')}/{entry.name}"
        )

        if entry.is_dir():
            try:
                fs.mkdir(lfs_entry)
            except Exception:
                pass

            copy_to_lfs(
                fs,
                entry,
                lfs_entry
            )

        elif entry.is_file():
            data = entry.read_bytes()

            with fs.open(
                lfs_entry,
                "wb"
            ) as file:
                file.write(data)


def build_filesystem_image(input_dir=None, output_file=None):
    buffer = bytearray(
        [0xFF] * FILESYSTEM_SIZE
    )

    fs = LittleFS(
        block_size=BLOCK_SIZE,
        block_count=BLOCK_COUNT,
        read_size=READ_SIZE,
        prog_size=PROG_SIZE,
        cache_size=CACHE_SIZE,
        lookahead_size=LOOKAHEAD_SIZE,
        mount=False
    )

    fs.context.buffer = buffer

    fs.format()
    fs.mount()

    try:
        if input_dir is not None:
            input_dir = Path(input_dir)

            if not input_dir.is_dir():
                raise ValueError(
                    f"Invalid filesystem root: {input_dir}"
                )

            copy_to_lfs(
                fs,
                input_dir,
                "/"
            )
    finally:
        fs.unmount()

    image = bytes(buffer)

    if len(image) != FILESYSTEM_SIZE:
        raise ValueError(
            f"Invalid filesystem image size: {len(image)}"
        )

    if output_file is not None:
        Path(output_file).write_bytes(image)

    return image


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "output",
        type=Path
    )

    parser.add_argument(
        "input_dir",
        type=Path,
        nargs="?"
    )

    args = parser.parse_args()

    image = build_filesystem_image(
        args.input_dir,
        args.output
    )

    print(f"Filesystem image created: {args.output}")
    print(f"Size: {len(image)} bytes")


if __name__ == "__main__":
    main()