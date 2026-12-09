# NexaloidDict

The dictionary that Nexaloid tokenizes with: authoritative sources, the format they compile to,
and the released artifacts every binding consumes.

**English** · [中文](README.zh-CN.md)

## Why this repository exists

The built dictionary, `nexaloid.nxdict`, is 78 MB. It used to be committed to `Nexaloid` alongside
the sources, so every dictionary edit added another 78 MB blob to that repository's history and
every clone paid for it - 183 MB of history for a repository whose code is a few megabytes.

The built form is derived, reproducible from the sources in `dict/`, and needed at build time rather
than in source control. It lives here as a release artifact instead: sources in git, binary in
`releases/` and in the GitHub release for each dictionary version.

## Layout

| Path | Contents |
|---|---|
| `dict/nexaloid.tsv` | the dictionary proper: word, score, part-of-speech |
| `dict/overlay.tsv` | hand-maintained corrections applied last |
| `dict/demote.tsv` | base words whose score is lowered before the overlay applies |
| `dict/generated/traditional.generated.tsv` | generated traditional-Chinese overlay |
| `built/` | build output, not committed |
| `releases/<version>/` | manifest and checksums for a published dictionary |
| `tools/` | source builder and format compiler |
| `tests/` | format and rejection tests |
| `docs/format.md` | the NXDICT4 layout, including the declared fold |

## Building

```console
python tools/dict_builder.py            # regenerate dict/nexaloid.tsv from overlays
python tools/nxdict_builder.py dict/nexaloid.tsv built/nexaloid.nxdict
python tools/verify_dict.py built/nexaloid.nxdict
```

`dict_builder.py` needs a base word list: pass `--jieba-dict` or have `jieba` installed.

`tools/nxdict_builder.py` is a thin shim over `Nexaloid/tools/nxdict_builder.py`, found through
`NEXALOID_DIR` or a sibling `Nexaloid/` checkout. The writer lives with the runtime that loads it, so
the header, the fold declaration, and the trie layout cannot drift between the two repositories.
`tools/sync_to_checkout.py` refuses to copy an artifact that is not NXDICT4 with the fold the shipped
Chinese profile expects.

## How consumers use it

Nexaloid needs one file, `nexaloid.nxdict`, at build time. It resolves the dictionary in this order:

1. `NEXALOID_DATA_DIR` or `NEXALOID_DICT` pointing at a directory or file
2. `data/dict/nexaloid.nxdict` in the checkout, if a build placed it there
3. the released artifact for the pinned dictionary version

`tools/sync_to_checkout.py` in this repository copies a released artifact into a Nexaloid checkout,
which is what a local build wants:

```console
python tools/sync_to_checkout.py --nexaloid ../Nexaloid
```

## Releases

Published at <https://github.com/Nexaloid/NexaloidDict/releases>. Each `dict-v<version>` tag builds the dictionary in CI,
confirms a second build produces the same bytes, and attaches the artifact with a manifest
and SHA-256:

```console
gh release download dict-v2026.1202.6 --repo Nexaloid/NexaloidDict
```

`https://github.com/Nexaloid/NexaloidDict/releases/latest/download/nexaloid.nxdict`
always resolves to the newest artifact.

## Versioning

Dictionary versions are dated like the other packages (`2026.1202.6`) and are independent of the
core version: a word-list correction ships without a code release, and a code release does not
require a dictionary change. `releases/<version>/manifest.json` records the version, the entry and
state counts, and the SHA-256 of the artifact the bindings will load.

## Licences

`dict/` carries the licence terms of the sources it was built from; see `dict/NOTICE.md`. The
tooling is Apache-2.0, matching the rest of the project.