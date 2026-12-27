#!/usr/bin/env python3
"""Reproduce the verified A31 radio metadata controller modification.

Target: Arylic Up2Stream AMP 2.1 / Linkplay A31
Firmware base: 4.6.415156 community repack

Usage:
    python patch_controller.py ORIGINAL_CONTROLLER MODIFIED_CONTROLLER

Requires Python 3.8 or later.
No third-party Python packages are required.

This script patches the controller executable only.
It does not create or install a complete firmware image.
"""

import argparse
import hashlib
from pathlib import Path

ORIGINAL_SHA256 = "835d646bb83d3cf8d26c2ce1a3d115aaa323f781e0e2e102a62f8a42520a283b"
MODIFIED_SHA256 = "4dece62bcdb8a74a6ca93c2ee1cd701e18724e356e4b0833b16208fe96aa4e91"

ORIGINAL_SIZE = 1614888
MODIFIED_SIZE = 1640052

SEGMENT_OFFSET = 0x00190000
PADDING_SIZE = 23512

# File offset, expected original bytes, replacement bytes.
PATCHES = (
    (0x00000134, "00", "01"),
    (0x0000013A, "00", "19"),
    (0x0000013E, "00", "5b"),
    (0x00000142, "00", "5b"),
    (0x00000144, "0000", "7406"),
    (0x00000148, "0000", "7406"),
    (0x0000014C, "00", "05"),
    (0x00000150, "04", "00"),
    (0x00000152, "00", "01"),
    (0x00046BCC, "1888", "2c87"),
    (0x00046BD0, "09f82003", "00c0160c"),
    (0x00046CA0, "249b998f24", "38c1160800"),
    (0x00046CA6, "a427", "0000"),
    (0x00046CD0, "a4fe1104", "14c1160c"),
    (0x00083038, "8bef1104", "02c0160c"),
    (0x0012BE41, "75706e703a636c6173733e6f626a6563742e6974656d2e", "6974656d2069643d222564223e0d0a3c75706e703a636c"),
    (0x0012BE59, "756469", "73733e"),
    (0x0012BE5D, "4974", "626a"),
    (0x0012BE60, "6d2e6d75736963547261636b3c2f75706e703a636c6173733e0d0a3c6974656d2069643d22256422", "63742e6974656d2e617564696f4974656d2e6d75736963547261636b3c2f75706e703a636c617373"),
)

# Appended executable code and associated constants.
EXECUTABLE_SEGMENT = bytes.fromhex(
    "080020030000000090f7bd276c08bfaf6808bcaf6408a4af6008a5af5c08a6af"
    "5808a7af4100193c70a1393709f82003000000006808bc8f020008248b004814"
    "000000005800083c702f08354000098d86002011000000004000aa2725584001"
    "25600000d0070d2400002e910b00c011000000007d00a011ffffad253f000f24"
    "0200cf150000000001000c2400006ea101006b25f4ff00100100292573006a11"
    "00000000254040011a000b110000000000000e913f000f240300cf1126000f24"
    "1200cf1500000000237868010b00ef2d1000e015000000005b00093cab022925"
    "01000e250a000f24000038910000d9910600191701002925ffffef25faffe015"
    "0100ce2578001824010018a1e6ff00100100082523406a011800082d16000015"
    "00000000e8ff682500000e913f000f240300cf1126000f240f00cf1500000000"
    "5b00093c9c02292501000e250f000f24000038910000d9910700191701002925"
    "ffffef25faffe0150100ce25255800010500001000000e913f000e2402008011"
    "0000000026000e2400006ea101006b255b00093c9c0229250f000f2400002e91"
    "00006ea101002925ffffef25fbffe01501006b255c08a88f0000088d1c81093c"
    "c59d293500010a3c93014a3500000e910600c0110000000026482e0119002a01"
    "12480000f9ff00100100082508000f24027709000a00d82d020000173000ce25"
    "2700ce2500006ea100490900ffffef25f7ffe01501006b25000060a101000824"
    "1800a8af150008241c00a8af0d0008242000a8af100008242400a8af5c08a88f"
    "0000088d2800a8af2c00a8af4000a8273000a8af3400a8af6408a48f1800a527"
    "2800a62705000010040007246408a48f6008a58f5c08a68f5808a78f4700193c"
    "68ee393709f82003000000006808bc8f6c08bf8f0800e0037008bd276d657461"
    "646174615f747261636b3d5f6d63706d5f6969643d0000000000000000000000"
    "254080002548a000255000002558000000000c911600801100000000f0004d2d"
    "5600a011000000000d00601500000000200001240a0081150000000001000d91"
    "2d0001240600a1150000000002000d91200001240200a1150000000025580001"
    "0100082501004a25e9ff00100000000042004011000000002570000102004d2d"
    "0a00a01500000000ffffcc913b0001240600811500000000feffcc9127000124"
    "0200811500000000feffce250e0060110000000003006f252b68ee012f00a011"
    "000000002540800008000b110000000000000c9100002ca10100082501002925"
    "f9ff0010000000002578800020000c2400002ca12d000c2401002ca120000c24"
    "02002ca174000c2403002ca165000c2404002ca178000c2405002ca174000c24"
    "06002ca13d000c2407002ca122000c2408002ca1090029250a00ee1100000000"
    "0000ec91220001240c0081110000000000002ca10100ef2501002925f6ff0010"
    "0000000022000c2400002ca1010020a1010002240800e003000000000000a0a0"
    "251000000800e0030000000000000000c0febd273c01bfaf3801bcaf3401a4af"
    "e881888f0000088dc803088d0200092412000915000000005300053cd432a534"
    "249b998f09f82003000000003801bc8f0a004014000000003401a48f1000a527"
    "3cc1160c0000000009004010000000001000a42702000010000000003401a48f"
    "4400193c6467393709f82003000000003801bc8f3c01bf8f0800e0034001bd27"
    "2401a0a3249b998f2a1b11082400a427254080002548a0002550000025580000"
    "00000c911d00801100000000f0004d2d5400a011000000002700012405008115"
    "0000000001000d913b0001241300a111000000000d0060150000000020000124"
    "0a0081150000000001000d912d0001240600a1150000000002000d9120000124"
    "0200a11500000000255800010100082501004a25e2ff00100000000039004011"
    "00000000257000010e0060110000000003006f252b68ee013200a01100000000"
    "254080000b000b110000000000000c9100002ca10100082501002925f9ff0010"
    "00000000257880002b68ee012500a0110000000020000c2400002ca12d000c24"
    "01002ca120000c2402002ca174000c2403002ca165000c2404002ca178000c24"
    "05002ca174000c2406002ca13d000c2407002ca122000c2408002ca109002925"
    "0a00ee11000000000000ec91220001240c0081110000000000002ca10100ef25"
    "01002925f6ff00100000000022000c2400002ca1010020a1010002240800e003"
    "000000000000a0a0251000000800e00300000000"
)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def apply_patch(original):
    if len(original) != ORIGINAL_SIZE:
        raise ValueError("Unsupported original controller size")

    if sha256(original) != ORIGINAL_SHA256:
        raise ValueError("Unsupported original controller SHA256")

    result = bytearray(original)

    for offset, expected_hex, replacement_hex in PATCHES:
        expected = bytes.fromhex(expected_hex)
        replacement = bytes.fromhex(replacement_hex)

        if len(expected) != len(replacement):
            raise ValueError("Invalid replacement length")

        end = offset + len(expected)

        if result[offset:end] != expected:
            raise ValueError(
                f"Unexpected original bytes at 0x{offset:08X}"
            )

        result[offset:end] = replacement

    result.extend(b"\x00" * PADDING_SIZE)

    if len(result) != SEGMENT_OFFSET:
        raise ValueError("Invalid executable segment alignment")

    result.extend(EXECUTABLE_SEGMENT)

    if len(result) != MODIFIED_SIZE:
        raise ValueError("Unexpected modified controller size")

    if sha256(result) != MODIFIED_SHA256:
        raise ValueError("Modified controller SHA256 mismatch")

    return bytes(result)


def main():
    parser = argparse.ArgumentParser(
        description="Apply the verified A31 radio metadata patch"
    )

    parser.add_argument("original", type=Path)
    parser.add_argument("output", type=Path)

    args = parser.parse_args()

    try:
        if args.original.resolve() == args.output.resolve():
            raise ValueError("Input and output must be different files")

        original = args.original.read_bytes()
        modified = apply_patch(original)

        # Exclusive creation prevents overwriting an existing file.
        with args.output.open("xb") as output:
            output.write(modified)

        if sha256(args.output.read_bytes()) != MODIFIED_SHA256:
            raise ValueError("Written output failed verification")

    except (OSError, ValueError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")

    print("PASS: Original controller verified")
    print("PASS: Binary patch applied")
    print("PASS: Modified controller SHA256 verified")
    print(f"Output: {args.output}")
    print(f"SHA256: {MODIFIED_SHA256}")


if __name__ == "__main__":
    main()
