# NXDICT4 format

The compiled dictionary the core memory-maps at startup. Little-endian throughout; produced by
`tools/nxdict_builder.py`, read by `core/src/nexaloid_ffi.zig`.

## Layout

```
offset  size                contents
0       8                   magic "NXDICT4\0"
8       1                   fold form: 0 none, 1 NFC, 2 NFKC
9       1                   case folding: 0 no, 1 yes
10      4                   codepoint count  (uint32)
14      4                   state count      (uint32)
18      4                   entry count      (uint32)
22      ..                  zero padding up to the next eight-byte boundary
..      4 * codepoints      codepoint table: the sorted codepoints that appear as transitions
..      4 * states          base[]           (uint32, index into the state array)
..      4 * states          check[]          (uint32, parent state of that slot)
..      8 * states          metadata: (word_id uint32, score float32) per state
..      ..                  zero padding up to the next eight-byte boundary
..      variable            entry records, one per entry:
                              uint16 length, uint16 part-of-speech id, float32 score, word bytes
..      ..                  zero padding up to the next eight-byte boundary
..      2 * entries         POS table: uint16 part-of-speech id per entry, indexed by word_id - 1
..      ..                  zero padding up to the next eight-byte boundary
```

`word_id` in the metadata is `1`-based when the state terminates a word and `0` otherwise, and the
same value indexes the trailing POS table. The score lives in the entry record rather than in the
metadata so a decoder never needs the entry table to read a transition.

## Eight-byte alignment

Every table after the header starts on an eight-byte boundary, and the loader checks that instead of
assuming it. The v3 header ended at byte 22, which left the first table two bytes off: reading it
through an aligned slice is undefined behaviour — tolerated by x86, a `SIGBUS` on ARMv7. v4 pads each
table and refuses a misaligned file. The same padding covers element types wider than the four bytes
the layout happens to use today.

## Entry and POS tables

v2 and v3 kept `(part-of-speech id, score)` per entry and a trailing POS array cannot be located
without walking the variable-length records. v4 writes a fixed eight-byte record header (length, POS
id, score) followed by the word bytes, so a reader can walk the table once, then jump to the POS array
for `word_id - 1`.

## Folded keys

Keys are stored folded, and the header declares which fold was used. The runtime compares that
declaration with the language profile loading the dictionary and refuses a mismatch instead of
building a lexicon that matches nothing. The shipped Chinese profile folds with NFKC + case folding,
so `tools/nxdict_builder.py` defaults to `--fold nfkc --casefold`; a raw-codepoint dictionary needs
`--fold none --no-casefold` and a profile whose fold is the identity.

Folding can bring two source words onto the same key (`APP` and `app`, or a fullwidth and a halfwidth
form). The builder keeps one entry per key, the higher-scoring one.

NXDICT1 and NXDICT2 files predate the field and are read as identity-folded; they only load under a
profile whose fold is the identity.

## Why a double-array trie

A byte-oriented trie over 585,000 Chinese words needs a child lookup that is a single array index
rather than a scan or a hash. In a double-array trie a transition from state `s` on codepoint `c`
is `next = base[s] + code_id(c)`, valid when `check[next] == s`. That makes the hot loop two loads
and a compare, and it is what the tokenizer's scanner does for every candidate prefix.

The cost is size: 4,212,355 states at 16 bytes each is 67 MB of arrays. Compressed in transit it is
9.9 MB. It cannot shrink much without a different structure; a compact form would have to drop the
per-state `word_id` and `score` (only meaningful at word terminals) and pay an indirection at match
time.

## Invariants

`tools/verify_dict.py` checks these before a release:

- the file starts with a known magic and is long enough for the header and the fixed tables
- `states` is non-zero and within `MAX_STATES`, `entries` and `codepoints` are non-zero and in range
- the first table is eight-byte aligned (v4)
- `base[0] != 0`, so the root can fan out
- `max(check[1:]) < states`, so no slot points past the array
- every entry record parses inside the file and carries a POS id under 256
- the POS table is exactly `2 * entries` bytes after the entry records, with no trailing bytes

`check[0] == 0` marks the root. A state is a word terminal when `word_id[state] != 0`.

## Versioning

The magic is versioned (`NXDICT4`). Changing the layout requires a new magic and a reader that
accepts the older ones, because the bindings and the dictionary version independently:

| magic | fold declaration | alignment | entry records |
|---|---|---|---|
| `NXDICT1` | none (identity) | none | POS + score per entry |
| `NXDICT2` | none (identity) | none | POS + score per entry |
| `NXDICT3` | bytes 8–9 | none | POS + score per entry |
| `NXDICT4` | bytes 8–9 | every table | length + POS + score, plus a POS table |
