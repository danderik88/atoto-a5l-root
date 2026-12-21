#!/usr/bin/env python3
"""Patch an ATOTO A5L (MT8163) lk.img to fake an unlocked bootloader.

Tested only on stock lk from build DS_2024.09.20.16_3_2226
(sha256 29accd52...); any other image is refused.

The two patches (same length, Thumb-2):
  0x34342  and sl, r3, #1  ->  mov.w sl, #1     (force ALLOW_VERIFICATION_ERROR)
  0x37818  lock state reader -> always return raw 3 (unlocked)
--nobanner also removes the 5 s "Orange State" warning:
  0x2fdbc  push {r3,lr}; bl ... -> movs r0, #0; bx lr
"""
import argparse
import hashlib
import sys

STOCK_SHA = "29accd52063f5b4ade2a54303bfb5ab3b7e5d4b8a96fb7b939d14c0392d2a78f"
SIZE = 393216
PATCHES = [
    (0x34342, bytes.fromhex("03f0010a"), bytes.fromhex("4ff0010a")),
    (0x37818, bytes.fromhex("30b501230f4c83b0"), bytes.fromhex("0321016000207047")),
]
NOBANNER = (0x2fdbc, bytes.fromhex("08b5f6f7"), bytes.fromhex("00207047"))
EXPECTED = {
    False: "5231bd2e5cbe8a9dc7bd550053d43738e6989da5ad1e18c77b2fee1d5062f1ad",
    True: "ef27f01db044c920031cf10fcadd37076959afbe077a0e1435959374826d78fe",
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", help="stock lk.img dumped from your own unit")
    ap.add_argument("output", help="patched image to write")
    ap.add_argument("--nobanner", action="store_true",
                    help="also suppress the Orange State banner (saves 5 s per boot)")
    a = ap.parse_args()

    data = bytearray(open(a.input, "rb").read())
    if len(data) != SIZE or hashlib.sha256(data).hexdigest() != STOCK_SHA:
        sys.exit("Refusing: not the tested stock lk.img "
                 "(expected %d bytes, sha256 %s)" % (SIZE, STOCK_SHA))

    edits = PATCHES + ([NOBANNER] if a.nobanner else [])
    for off, old, new in edits:
        if bytes(data[off:off + len(old)]) != old:
            sys.exit("Refusing: unexpected bytes at 0x%x" % off)
        data[off:off + len(old)] = new

    out_sha = hashlib.sha256(data).hexdigest()
    if out_sha != EXPECTED[a.nobanner]:
        sys.exit("Internal error: unexpected output sha256 %s" % out_sha)

    with open(a.output, "wb") as f:
        f.write(data)
    print("wrote %s sha256=%s" % (a.output, out_sha))


if __name__ == "__main__":
    main()
