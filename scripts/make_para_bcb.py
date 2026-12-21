#!/usr/bin/env python3
"""Create the 512 KiB para image with a boot-recovery BCB for the ATOTO A5L.

The A5L GPT has no misc partition: LK reads the bootloader message from para.
Stock para is all zeros (sha256 07854d2f...); this image only sets
command = "boot-recovery" at offset 0 (sha256 6cbcf9c3...), so every boot
goes through the Magisk-patched recovery.
"""
import hashlib
import sys

SIZE = 524288
EXPECTED = "6cbcf9c3046983cd4738c9c1caf52a2f0640e3b48e7ae3935bb2e494bbcc310e"


def main():
    if len(sys.argv) != 2:
        sys.exit("usage: make_para_bcb.py <output.img>")
    img = bytearray(SIZE)
    img[:len(b"boot-recovery")] = b"boot-recovery"
    if hashlib.sha256(img).hexdigest() != EXPECTED:
        sys.exit("Internal error: unexpected image hash")
    with open(sys.argv[1], "wb") as f:
        f.write(img)
    print("wrote %s sha256=%s" % (sys.argv[1], EXPECTED))


if __name__ == "__main__":
    main()
