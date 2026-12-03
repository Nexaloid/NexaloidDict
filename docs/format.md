# NXDICT2 format

The compiled dictionary the core memory-maps at startup. Little-endian throughout; produced by
`tools/nxdict_builder.py`, read by `core/src/nexaloid.zig`.

## Layout

```
offset  size                contents
0       8                   magic "NXDICT2\0"
8       4                   codepoint count  (uint32)
12      4                   state count      (uint32)
16      4                   entry count      (uint32)
20      4 * codepoints      codepoint table: the sorted codepoints that appear as transitions
..      4 * states          base[]           (uint32, index into the state array)
..      4 * states          check[]          (uint32, parent state of that slot)
..      4 * states          word_id[]        (uint32, entry index, 0 when the state is not a word)
..      4 * states          score[]          (float32, decoder score, 0 when not a word)
..      variable            entry table: (part-of-speech id, score) per entry
```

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

- the file starts with the magic and is long enough for the header and all four arrays
- `states` is non-zero and within `MAX_STATES`, `entries` and `codepoints` are non-zero
- `base[0] != 0`, so the root can fan out
- `max(check[1:]) < states`, so no slot points past the array

`check[0] == 0` marks the root. A state is a word terminal when `word_id[state] != 0`.

## Versioning

The magic is versioned (`NXDICT2`). Changing the array layout requires a new magic and a reader that
accepts both, because the bindings and the dictionary version independently.