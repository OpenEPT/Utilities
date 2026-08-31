#!/usr/bin/env python3

import argparse
import struct
import zlib
from pathlib import Path

SYSTEM_SIZE = 4096
MAGIC = 0xA5A6A7A8


def parse_system_region(data):
    if len(data) != SYSTEM_SIZE:
        raise ValueError(
            f"Invalid system image size: {len(data)}"
        )

    magic, payload_size = struct.unpack(
        "<II",
        data[:8]
    )

    if magic != MAGIC:
        raise ValueError(
            f"Invalid MAGIC: 0x{magic:08X}"
        )

    if payload_size == 0:
        raise ValueError("Empty system payload")

    if 8 + payload_size + 4 > SYSTEM_SIZE:
        raise ValueError(
            f"Invalid payload size: {payload_size}"
        )

    payload = data[
        8:
        8 + payload_size
    ]

    stored_crc = struct.unpack(
        "<I",
        data[
            8 + payload_size:
            8 + payload_size + 4
        ]
    )[0]

    calculated_crc = (
        zlib.crc32(payload) & 0xFFFFFFFF
    )

    if stored_crc != calculated_crc:
        raise ValueError(
            f"CRC mismatch: "
            f"stored=0x{stored_crc:08X}, "
            f"calculated=0x{calculated_crc:08X}"
        )

    try:
        text = payload.decode("ascii")
    except UnicodeDecodeError as error:
        raise ValueError(
            "System payload is not valid ASCII"
        ) from error

    params = {}

    for line in text.split("\r\n"):
        if not line:
            continue

        if ":" not in line:
            raise ValueError(
                f"Invalid parameter entry: {line}"
            )

        key, value = line.split(":", 1)

        params[key] = value

    return params


def write_system_params(params, output_file):
    output_file = Path(output_file)

    with output_file.open(
        "w",
        encoding="utf-8",
        newline="\n"
    ) as file:
        for key, value in params.items():
            file.write(f"{key}:{value}\n")


def extract_system_image(image_file, output_file=None):
    data = Path(image_file).read_bytes()

    params = parse_system_region(data)

    if output_file is not None:
        write_system_params(
            params,
            output_file
        )

    return params


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "image",
        type=Path
    )

    parser.add_argument(
        "output",
        type=Path
    )

    args = parser.parse_args()

    params = extract_system_image(
        args.image,
        args.output
    )

    print(f"System parameters extracted: {args.output}")
    print(f"Parameters: {len(params)}")


if __name__ == "__main__":
    main()