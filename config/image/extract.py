#!/usr/bin/env python3

import argparse
import shutil
import sys
from pathlib import Path

CONFIG_DIR = Path(__file__).resolve().parent.parent

sys.path.insert(
    0,
    str(CONFIG_DIR)
)

from system.extract import (
    parse_system_region,
    write_system_params
)

from filesystem.extract import (
    extract_filesystem_data
)

TOTAL_SIZE = 256 * 1024
SYSTEM_SIZE = 4096


def extract_memory_image(
    image_file,
    output_dir
):
    image_file = Path(image_file)
    output_dir = Path(output_dir)

    data = image_file.read_bytes()

    if len(data) != TOTAL_SIZE:
        raise ValueError(
            f"Invalid complete image size: "
            f"{len(data)}"
        )

    system_data = data[:SYSTEM_SIZE]
    filesystem_data = data[SYSTEM_SIZE:]

    params = parse_system_region(
        system_data
    )

    if output_dir.exists():
        shutil.rmtree(output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    write_system_params(
        params,
        output_dir / "systemParams.txt"
    )

    extract_filesystem_data(
        filesystem_data,
        output_dir / "fs"
    )

    return params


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

    params = extract_memory_image(
        args.image,
        args.output_dir
    )

    print(
        f"Memory image extracted: "
        f"{args.output_dir}"
    )

    print(
        f"System parameters: "
        f"{len(params)}"
    )


if __name__ == "__main__":
    main()