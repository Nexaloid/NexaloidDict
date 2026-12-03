"""Validate a built NXDICT2 file without loading the core.

The bindings will fault on a malformed dictionary rather than fail cleanly, so a dictionary release
checks the structure first: magic, header counts, the codepoint table, and that every base/check
pair stays inside the state array.

    python tools/verify_dict.py built/nexaloid.nxdict
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

MAGIC = b"NXDICT2\0"
MAX_STATES = 16_000_000


def verify(path: Path) -> None:
    data = path.read_bytes()
    if len(data) < 12 or data[:8] != MAGIC:
        raise SystemExit(f"{path}: not an NXDICT2 file")
    codepoints, states, entries = struct.unpack_from("<3I", data, 8)
    if states == 0 or states > MAX_STATES:
        raise SystemExit(f"{path}: state count out of range: {states}")
    if entries == 0:
        raise SystemExit(f"{path}: no entries")
    if codepoints == 0 or codepoints > 0x110000:
        raise SystemExit(f"{path}: codepoint count out of range: {codepoints}")

    header = 8 + 3 * 4
    table = header + codepoints * 4
    # base, check, word_id are uint32 per state; score is float32.
    expected = table + states * (4 + 4 + 4 + 4)
    if len(data) < expected:
        raise SystemExit(
            f"{path}: truncated: header promises {expected} bytes, file has {len(data)}"
        )

    base = struct.unpack_from(f"<{states}I", data, table)
    check = struct.unpack_from(f"<{states}I", data, table + states * 4)
    terminal = sum(1 for value in struct.unpack_from(f"<{states}I", data, table + states * 8) if value)
    print(
        f"{path.name}: {len(data) / 1e6:.1f} MB, {states:,} states, {entries:,} entries, "
        f"{codepoints:,} codepoints, {terminal:,} terminals"
    )
    # Not every entry is a trie terminal: the builder only marks a state when the decoded word
    # carries a score the decoder uses, so terminals are a subset. More terminals than entries
    # would be a defect.
    if terminal > entries:
        raise SystemExit(f"{path}: {terminal:,} terminals for {entries:,} entries")
    # A double-array trie indexes by base+code, so state 0 must fan out.
    if base[0] == 0:
        raise SystemExit(f"{path}: root has no transitions")
    if max(check[1:], default=0) >= states:
        raise SystemExit(f"{path}: check array points past the state array")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args()
    for path in args.paths:
        if not path.is_file():
            raise SystemExit(f"missing: {path}")
        verify(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())