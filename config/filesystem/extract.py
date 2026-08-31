#!/usr/bin/env python3

import argparse
import shutil
from pathlib import Path

from littlefs import LittleFS

BLOCK_SIZE = 256
BLOCK_COUNT = 1008
READ_SIZE = 1
PROG_SIZE = 256
CACHE_SIZE = 256
LOOKAHEAD_SIZE = 256
BLOCK_CYCLES = 100

FILESYSTEM_SIZE = BLOCK_SIZE * BLOCK_COUNT


def clone_filesystem(
    fs,
    output_root,
    fs_path="/"
):
    output_root = Path(output_root)

    for entry in fs.listdir(fs_path):
        source_path = (
            f"{fs_path.rstrip('/')}/{entry}"
        )

        destination_path = (
            output_root /
            source_path.lstrip("/")
        )

        try:
            fs.listdir(source_path)

            destination_path.mkdir(
                parents=True,
                exist_ok=True
            )

            clone_filesystem(
                fs,
                output_root,
                source_path
            )

        except Exception:
            destination_path.parent.mkdir(
                parents=True,
                exist_ok=True
            )

            with fs.open(
                source_path,
                "rb"
            ) as file:
                data = file.read()

            destination_path.write_bytes(data)


def extract_filesystem_data(
    data,
    output_dir
):
    if len(data) != FILESYSTEM_SIZE:
        raise ValueError(
            f"Invalid filesystem image size: "
            f"{len(data)}"
        )

    output_dir = Path(output_dir)

    if output_dir.exists():
        shutil.rmtree(output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    fs = LittleFS(
        block_size=BLOCK_SIZE,
        block_count=BLOCK_COUNT,
        read_size=READ_SIZE,
        prog_size=PROG_SIZE,
        cache_size=CACHE_SIZE,
        lookahead_size=LOOKAHEAD_SIZE,
        block_cycles=BLOCK_CYCLES
    )

    fs.context.buffer = bytearray(data)

    fs.mount()

    try:
        clone_filesystem(
            fs,
            output_dir,
            "/"
        )
    finally:
        try:
            fs.unmount()
        except Exception:
            pass


def extract_filesystem_image(
    image_file,
    output_dir
):
    data = Path(image_file).read_bytes()

    extract_filesystem_data(
        data,
        output_dir
    )


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "image",
        type=Path
    )

    parser.add_argument(
        "output_dir",
        type=Path
    )

    args = parser.parse_args()

    extract_filesystem_image(
        args.image,
        args.output_dir
    )

    print(
        f"Filesystem extracted: "
        f"{args.output_dir}"
    )


if __name__ == "__main__":
    main()