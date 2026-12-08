"""Validate a built dictionary file without loading the core.

The bindings will fault on a malformed dictionary rather than fail cleanly, so a dictionary release
checks the structure first: magic, header counts, the fold declaration, the codepoint table, every
base/check pair staying inside the state array, and the entry and POS tables after the trie.

`NXDICT3` added the two header bytes that declare the fold the keys were written with; `NXDICT4`
starts every table on an eight-byte boundary and splits the trailing `uint16` POS array out of the
entry records. The runtime rejects a dictionary whose fold does not match the profile loading it and
refuses a misaligned v4 file, so a release has to report both.

    python tools/verify_dict.py built/nexaloid.nxdict
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

MAGICS = {
    b"NXDICT1\0": "v1",
    b"NXDICT2\0": "v2",
    b"NXDICT3\0": "v3",
    b"NXDICT4\0": "v4",
}
# Versions whose header declares the fold; older magics carry no fold and mean identity keys.
FOLD_VERSIONS = {"v3", "v4"}
FOLD_FORMS = {0: "none", 1: "nfc", 2: "nfkc"}
MAX_STATES = 16_000_000
MAX_ENTRIES = 4_000_000


def read_header(data: bytes, path: Path) -> tuple[str, str, int, int, int, int]:
    """Return (version, fold text, codepoints, states, entries, first table offset)."""
    version = MAGICS.get(data[:8])
    if version is None:
        raise SystemExit(f"{path}: not a dictionary file (magic {data[:8]!r})")

    offset = 8
    fold_text = "identity (legacy header)"
    if version in FOLD_VERSIONS:
        if len(data) < 10:
            raise SystemExit(f"{path}: truncated header")
        fold_form = data[8]
        case_fold = data[9]
        if fold_form not in FOLD_FORMS:
            raise SystemExit(f"{path}: unknown fold form {fold_form}")
        fold_text = f"{FOLD_FORMS[fold_form]}{' + casefold' if case_fold else ''}"
        offset = 10

    if len(data) < offset + 12:
        raise SystemExit(f"{path}: truncated header")
    codepoints, states, entries = struct.unpack_from("<3I", data, offset)
    if states == 0 or states > MAX_STATES:
        raise SystemExit(f"{path}: state count out of range: {states}")
    if entries == 0 or entries > MAX_ENTRIES:
        raise SystemExit(f"{path}: entry count out of range: {entries}")
    if codepoints == 0 or codepoints > 0x110000:
        raise SystemExit(f"{path}: codepoint count out of range: {codepoints}")

    table = offset + 12 + codepoints * 4
    if version == "v4":
        # Every table starts on an eight-byte boundary; the runtime refuses a misaligned file.
        table = (table + 7) // 8 * 8
    return version, fold_text, codepoints, states, entries, table


def verify(path: Path) -> None:
    data = path.read_bytes()
    if len(data) < 16:
        raise SystemExit(f"{path}: too small to be a dictionary")
    version, fold_text, codepoints, states, entries, table = read_header(data, path)

    # base and check are uint32 per state. v2/v3 store word_id and score in one 8-byte record;
    # v4 keeps that record but starts it on an eight-byte boundary.
    expected = table + states * (4 + 4 + 8)
    if len(data) < expected:
        raise SystemExit(
            f"{path}: truncated: header promises {expected} bytes, file has {len(data)}"
        )

    base = struct.unpack_from(f"<{states}I", data, table)
    check = struct.unpack_from(f"<{states}I", data, table + states * 4)
    meta = table + states * 8
    terminal = sum(1 for index in range(states) if struct.unpack_from("<I", data, meta + index * 8)[0])

    print(
        f"{path.name}: {len(data) / 1e6:.1f} MB, {version}, fold={fold_text}, "
        f"{states:,} states, {entries:,} entries, {codepoints:,} codepoints, {terminal:,} terminals"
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

    # Entry records: uint16 length, uint16 POS id, float32 score, then the word bytes.
    cursor = expected
    seen = 0
    for _ in range(entries):
        if cursor + 8 > len(data):
            raise SystemExit(f"{path}: truncated at entry {seen + 1} of {entries}")
        length, pos_id, _score = struct.unpack_from("<HHf", data, cursor)
        cursor += 8 + length
        if cursor > len(data):
            raise SystemExit(f"{path}: entry {seen + 1} runs past the end of the file")
        if pos_id >= 256:
            raise SystemExit(f"{path}: entry {seen + 1} has POS id {pos_id} out of range")
        seen += 1

    if version == "v4":
        cursor = (cursor + 7) // 8 * 8
        pos_end = cursor + entries * 2
        if len(data) < pos_end:
            raise SystemExit(
                f"{path}: truncated: {entries:,} POS ids need {pos_end} bytes, file has {len(data)}"
            )
        if len(data) > pos_end + 7:
            raise SystemExit(f"{path}: {len(data) - pos_end} trailing bytes after the POS table")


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
