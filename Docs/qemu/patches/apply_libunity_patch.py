#!/usr/bin/env python3
"""Apply the QEMU-TCG-safe libunity initializer patch.

Usage: apply_libunity_patch.py /path/to/libunity.so
"""
import hashlib
import pathlib
import sys

OFFSET = 12928884  # virtual address 0xC54774
EXPECTED = "0a2f0cf8ff3f2c38439dc078f46c9845c9d0dc1fea786c04768ceda2d7db26f1"


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    target = pathlib.Path(sys.argv[1])
    payload = pathlib.Path(__file__).with_name("safe_init_padded.bin").read_bytes()
    if len(payload) != 104:
        raise SystemExit("safe_init_padded.bin must be 104 bytes")
    if hashlib.sha256(payload).hexdigest() != EXPECTED:
        raise SystemExit("safe_init_padded.bin checksum mismatch")
    with target.open("r+b") as f:
        f.seek(OFFSET)
        f.write(payload)
    print(f"patched {target} at {OFFSET} (0xC54774), {len(payload)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
