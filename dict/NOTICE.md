# Dictionary sources and their terms

`dict/` is generated from a base word list plus the overlays in this directory.

## Base word list

`tools/dict_builder.py` takes its base vocabulary from a jieba dictionary (`dict.txt`, MIT licensed,
from the jieba project) unless `--jieba-dict` names another file. The base words keep the
frequencies jieba ships, which is why scores run into the hundreds of thousands; the overlays apply
on top of them.

## Hand-maintained files

| File | Terms |
|---|---|
| `dict/overlay.tsv` | Apache-2.0, same as the rest of the project |
| `dict/demote.tsv` | Apache-2.0 |
| `dict/generated/traditional.generated.tsv` | generated from the OpenCC traditional-Chinese mapping, Apache-2.0 |

## What is distributed

The compiled `nexaloid.nxdict` is derived from the files above and carries their terms. It is
published as a release artifact of this repository, and packaged by the bindings as their data
distribution.

If you redistribute the dictionary, keep this notice with it.