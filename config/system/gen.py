#!/usr/bin/env python3

import argparse
import csv
import random
import struct
import zlib
from datetime import datetime
from pathlib import Path

MAGIC = 0xA5A6A7A8

SERIAL_DATABASE = (
    Path(__file__).resolve().parent
    / "serials"
    / "serialsInfo.csv"
)

CSV_FIELDS = [
    "Serial Number",
    "Type",
    "Creation Date",
    "Board",
    "Device Type",
    "Year",
    "Month",
    "Extra Data",
    "Device Number"
]

BOARD_NAMES = {
    "EPP": "Energy Profiler Probe",
    "CHR": "Charger",
    "CLP": "Compact Low Power",
    "CHP": "Compact High Power"
}


def generate_mac():
    return "02:%02X:%02X:%02X:%02X:%02X" % tuple(
        random.randint(0, 255) for _ in range(5)
    )


def ensure_serial_database():
    SERIAL_DATABASE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    if not SERIAL_DATABASE.exists():
        with SERIAL_DATABASE.open(
            "w",
            newline="",
            encoding="utf-8"
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=CSV_FIELDS
            )
            writer.writeheader()


def read_serial_database():
    ensure_serial_database()

    with SERIAL_DATABASE.open(
        "r",
        newline="",
        encoding="utf-8"
    ) as file:
        reader = csv.DictReader(file)

        if reader.fieldnames != CSV_FIELDS:
            raise ValueError(
                f"Invalid serial database format: "
                f"{SERIAL_DATABASE}"
            )

        return list(reader)


def find_device_record(
    records,
    board,
    device_number
):
    formatted_device_number = (
        f"{device_number:08d}"
    )

    for record in records:
        if (
            record.get(
                "Board",
                ""
            ).strip() == board
            and
            record.get(
                "Device Number",
                ""
            ).strip() == formatted_device_number
        ):
            return record

    return None


def get_next_device_number(
    records,
    board
):
    board_records = [
        record
        for record in records
        if record.get(
            "Board",
            ""
        ).strip() == board
    ]

    if not board_records:
        return 1

    last_record = board_records[-1]

    value = last_record.get(
        "Device Number",
        ""
    ).strip()

    if not value:
        raise ValueError(
            f"Last {board} serial database "
            f"entry does not contain "
            f"a Device Number"
        )

    try:
        last_device_number = int(value)
    except ValueError as error:
        raise ValueError(
            f"Invalid Device Number in "
            f"last {board} serial database "
            f"entry: {value}"
        ) from error

    next_device_number = (
        last_device_number + 1
    )

    if next_device_number > 99999999:
        raise ValueError(
            f"No more available Device Numbers "
            f"for {board}"
        )

    return next_device_number


def resolve_device_number(
    metadata,
    records
):
    board = metadata["DEVICE_TYPE"]

    if "DEV_NUMBER" in metadata:
        try:
            device_number = int(
                metadata["DEV_NUMBER"],
                0
            )
        except ValueError as error:
            raise ValueError(
                "@DEV_NUMBER must be "
                "a valid integer"
            ) from error
    else:
        device_number = (
            get_next_device_number(
                records,
                board
            )
        )

    if device_number < 1:
        raise ValueError(
            "Device Number must be "
            "greater than zero"
        )

    if device_number > 99999999:
        raise ValueError(
            "Device Number exceeds "
            "the 8-digit serial number field"
        )

    return device_number


def serial_number_exists(
    records,
    serial_number
):
    for record in records:
        if (
            record.get(
                "Serial Number",
                ""
            ).strip() == serial_number
        ):
            return True

    return False


def generate_serial(metadata):
    records = read_serial_database()

    board = metadata["DEVICE_TYPE"]
    extra_data = metadata["SERIAL_EXTRA_DATA"]

    if board not in BOARD_NAMES:
        raise ValueError(
            f"Unsupported DEVICE_TYPE: {board}"
        )

    if len(extra_data) != 7:
        raise ValueError(
            "SERIAL_EXTRA_DATA must contain "
            "exactly 7 characters"
        )

    device_number_value = (
        resolve_device_number(
            metadata,
            records
        )
    )

    existing_record = find_device_record(
        records,
        board,
        device_number_value
    )

    if existing_record is not None:
        serial_number = existing_record.get(
            "Serial Number",
            ""
        ).strip()

        if not serial_number:
            raise ValueError(
                f"Existing database entry for "
                f"{board} "
                f"{device_number_value:08d} "
                f"does not contain a Serial Number"
            )

        print(
            f"Existing device found: "
            f"{board} "
            f"{device_number_value:08d}"
        )

        print(
            f"Using existing serial number: "
            f"{serial_number}"
        )

        return serial_number, None

    now = datetime.now()

    device_type = "0"
    year = now.year % 1000
    month = now.month

    device_number = (
        f"{device_number_value:08d}"
    )

    serial_number = (
        f"OEPT"
        f"{board}"
        f"{device_type}"
        f"{year:03d}"
        f"{month:02d}"
        f"{extra_data}"
        f"{device_number}"
    )

    if serial_number_exists(
        records,
        serial_number
    ):
        raise ValueError(
            f"Serial Number already exists: "
            f"{serial_number}"
        )

    serial_info = {
        "Serial Number": serial_number,
        "Type": BOARD_NAMES[board],
        "Creation Date": now.strftime(
            "%Y-%m-%d %H:%M:%S"
        ),
        "Board": board,
        "Device Type": device_type,
        "Year": f"{year:03d}",
        "Month": f"{month:02d}",
        "Extra Data": extra_data,
        "Device Number": device_number
    }

    return serial_number, serial_info


def append_serial_to_database(
    serial_info
):
    records = read_serial_database()

    serial_number = serial_info[
        "Serial Number"
    ]

    board = serial_info[
        "Board"
    ]

    device_number = serial_info[
        "Device Number"
    ]

    for record in records:
        existing_serial = record.get(
            "Serial Number",
            ""
        ).strip()

        existing_board = record.get(
            "Board",
            ""
        ).strip()

        existing_device_number = record.get(
            "Device Number",
            ""
        ).strip()

        if existing_serial == serial_number:
            return

        if (
            existing_board == board
            and
            existing_device_number
            == device_number
        ):
            raise ValueError(
                f"Device already exists: "
                f"{board} {device_number}"
            )

    with SERIAL_DATABASE.open(
        "a",
        newline="",
        encoding="utf-8"
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=CSV_FIELDS
        )

        writer.writerow(
            serial_info
        )


def parse_system_params(path):
    metadata = {}
    raw_params = []

    with Path(path).open(
        "r",
        encoding="utf-8"
    ) as file:
        for line_number, line in enumerate(
            file,
            start=1
        ):
            line = line.strip()

            if not line:
                continue

            if ":" not in line:
                raise ValueError(
                    f"Invalid entry at line "
                    f"{line_number}: {line}"
                )

            key, value = line.split(
                ":",
                1
            )

            key = key.strip()
            value = value.strip()

            if not key:
                raise ValueError(
                    f"Empty parameter name at "
                    f"line {line_number}"
                )

            if key.startswith("@"):
                metadata[
                    key[1:]
                ] = value
            else:
                raw_params.append(
                    (key, value)
                )

    required_metadata = [
        "DEVICE_TYPE",
        "SERIAL_EXTRA_DATA",
        "SYSTEM_SIZE"
    ]

    for key in required_metadata:
        if key not in metadata:
            raise ValueError(
                f"Missing required metadata: "
                f"@{key}"
            )

    try:
        system_size = int(
            metadata["SYSTEM_SIZE"],
            0
        )
    except ValueError as error:
        raise ValueError(
            "@SYSTEM_SIZE must be "
            "a valid integer"
        ) from error

    if system_size <= 0:
        raise ValueError(
            "@SYSTEM_SIZE must be "
            "greater than zero"
        )

    metadata[
        "SYSTEM_SIZE"
    ] = system_size

    params = {}
    serial_info = None

    for key, value in raw_params:
        if value == "<gen>":
            if key in (
                "HW_SER",
                "HW_SERIAL"
            ):
                (
                    value,
                    serial_info
                ) = generate_serial(
                    metadata
                )

            elif key == "MAC_ADDRESS":
                value = generate_mac()

            else:
                raise ValueError(
                    f"No generator defined for "
                    f"parameter: {key}"
                )

        params[key] = value

    return (
        metadata,
        params,
        serial_info
    )


def build_system_region(
    params,
    system_size
):
    payload = "".join(
        f"{key}:{value}\r\n"
        for key, value in params.items()
    ).encode("ascii")

    crc = (
        zlib.crc32(payload)
        & 0xFFFFFFFF
    )

    header = struct.pack(
        "<II",
        MAGIC,
        len(payload)
    )

    crc_bytes = struct.pack(
        "<I",
        crc
    )

    region = (
        header
        + payload
        + crc_bytes
    )

    if len(region) > system_size:
        raise ValueError(
            f"System region overflow: "
            f"{len(region)} > "
            f"{system_size}"
        )

    return region + bytes(
        system_size - len(region)
    )


def build_system_image(
    params_file,
    output_file=None
):
    (
        metadata,
        params,
        serial_info
    ) = parse_system_params(
        params_file
    )

    image = build_system_region(
        params,
        metadata["SYSTEM_SIZE"]
    )

    if output_file is not None:
        Path(output_file).write_bytes(
            image
        )

    if serial_info is not None:
        append_serial_to_database(
            serial_info
        )

        print(
            f"New serial number created: "
            f"{serial_info['Serial Number']}"
        )

    return image


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "system_params",
        type=Path
    )

    parser.add_argument(
        "output",
        type=Path
    )

    args = parser.parse_args()

    image = build_system_image(
        args.system_params,
        args.output
    )

    print(
        f"System image created: "
        f"{args.output}"
    )

    print(
        f"Size: {len(image)} bytes"
    )

    print(
        f"Serial database: "
        f"{SERIAL_DATABASE}"
    )


if __name__ == "__main__":
    main()