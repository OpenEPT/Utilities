#!/usr/bin/env python3

import argparse
import sys
from pathlib import Path

CONFIG_DIR = Path(__file__).resolve().parent.parent

sys.path.insert(
    0,
    str(CONFIG_DIR)
)

from system.gen import build_system_image
from filesystem.gen import build_filesystem_image

TOTAL_SIZE = 256 * 1024
SYSTEM_SIZE = 4096
FILESYSTEM_SIZE = TOTAL_SIZE - SYSTEM_SIZE


def build_memory_image(
    system_params,
    filesystem_root,
    output_file=None
):
    system_image = build_system_image(
        system_params
    )

    filesystem_image = build_filesystem_image(
        filesystem_root
    )

    if len(system_image) != SYSTEM_SIZE:
        raise ValueError(
            f"Invalid system image size: "
            f"{len(system_image)}"
        )

    if len(filesystem_image) != FILESYSTEM_SIZE:
        raise ValueError(
            f"Invalid filesystem image size: "
            f"{len(filesystem_image)}"
        )

    image = (
        system_image +
        filesystem_image
    )

    if len(image) != TOTAL_SIZE:
        raise ValueError(
            f"Invalid complete image size: "
            f"{len(image)}"
        )

    if output_file is not None:
        Path(output_file).write_bytes(image)

    return image


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "system_params",
        type=Path
    )

    parser.add_argument(
        "filesystem_root",
        type=Path
    )

    parser.add_argument(
        "output",
        type=Path
    )

    args = parser.parse_args()

    image = build_memory_image(
        args.system_params,
        args.filesystem_root,
        args.output
    )

    print(f"Memory image created: {args.output}")
    print(f"Size: {len(image)} bytes")


if __name__ == "__main__":
    main()