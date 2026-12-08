"""Tests for the dictionary source compiler and the format writer.

Ported from Nexaloid's regression suite: the checks that guard the format belong with the format.
"""
from __future__ import annotations

import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from nxdict_builder import MAX_LINE_BYTES, build, read_rows  # noqa: E402


class NxdictBuilderTests(unittest.TestCase):
    def test_strips_a_utf8_bom_from_the_first_line(self) -> None:
        """A BOM is not part of the first word.

        Windows PowerShell's `Set-Content -Encoding UTF8` writes one by default. If it reaches
        the trie, the first entry becomes unmatchable while looking fine in an editor, and the
        dictionary still declares a fold it applied — so nothing fails, it just never matches.
        """
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "words.tsv"
            # UTF-8 BOM, then the word.
            source.write_bytes(b"\xef\xbb\xbf" + "\u0532\u0561\u0580\u0565\u0582\t40\n".encode("utf-8"))
            rows = list(read_rows(source))
            self.assertEqual(len(rows), 1)
            word = rows[0][0]
            self.assertFalse(word.startswith("\ufeff"), word)
            self.assertEqual(word, "\u0532\u0561\u0580\u0565\u0582")

    def test_rejects_oversized_line(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "dict.tsv"
            source.write_bytes(b"word\t1\tn\n" + b"x" * (MAX_LINE_BYTES + 1) + b"\n")
            with self.assertRaises(ValueError):
                list(read_rows(source))

    def test_rejects_invalid_utf8(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "dict.tsv"
            source.write_bytes(b"\xff\xfe\t1\tn\n")
            with self.assertRaises(ValueError):
                list(read_rows(source))

    def test_rejects_duplicate_words(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "dict.tsv"
            source.write_text("词\t1\tn\n词\t2\tn\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                list(read_rows(source))

    def test_writes_expected_header(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "dict.tsv"
            source.write_text("南京\t10\tn\n南京市\t20\tn\n", encoding="utf-8")
            target = Path(directory) / "out.nxdict"
            entries, states, codepoints = build(source, target)
            data = target.read_bytes()
            self.assertEqual(data[:8], b"NXDICT4\0")
            # v3 and v4 declare the fold the keys were written with, before the counts.
            self.assertEqual(data[8:10], bytes((2, 1)))
            header_codepoints, header_states, header_entries = struct.unpack_from("<3I", data, 10)
            self.assertEqual(header_codepoints, codepoints)
            self.assertEqual(header_states, states)
            self.assertEqual(header_entries, entries)
            self.assertEqual(entries, 2)
            self.assertGreater(states, entries)
            # v4 starts every table on an eight-byte boundary. These three codepoints put the
            # table at byte 34, so the four bytes up to 40 must be zero padding rather than data.
            first_table = -(-(22 + 4 * codepoints) // 8) * 8
            self.assertEqual(first_table, 40)
            self.assertEqual(data[22 + 4 * codepoints : first_table], bytes(first_table - 22 - 4 * codepoints))


if __name__ == "__main__":
    unittest.main()