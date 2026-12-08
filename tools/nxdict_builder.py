"""Compile the dictionary sources into the runtime format.

The writer lives with the format. This module delegates to
`Nexaloid/tools/nxdict_builder.py` instead of keeping a second copy, so the dictionary
repository cannot drift from the runtime that loads it: the core owns the header, the
fold declaration, and the trie layout, and this repo only owns the sources.

Locate the core checkout with `NEXALOID_DIR`, or by keeping `Nexaloid/` next to this
repository (the default workspace layout).

    python tools/nxdict_builder.py dict/nexaloid.tsv built/nexaloid.nxdict
    python tools/nxdict_builder.py dict/nexaloid.tsv out.nxdict --fold none --no-casefold
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _core_builder_path() -> Path:
    override = os.environ.get("NEXALOID_DIR")
    candidates: list[Path] = []
    if override:
        candidates.append(Path(override) / "tools" / "nxdict_builder.py")
    candidates.append(ROOT.parent / "Nexaloid" / "tools" / "nxdict_builder.py")
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise SystemExit(
        "cannot find Nexaloid/tools/nxdict_builder.py; set NEXALOID_DIR to a Nexaloid checkout"
    )


def _load(path: Path):
    spec = importlib.util.spec_from_file_location("nexaloid_core_nxdict_builder", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


_core = _load(_core_builder_path())

# Re-exported so this module keeps the surface the rest of the repository expects.
MAGIC = _core.MAGIC
LEGACY_MAGIC_V1 = _core.LEGACY_MAGIC_V1
LEGACY_MAGIC_V2 = _core.LEGACY_MAGIC_V2
FOLD_FORMS = _core.FOLD_FORMS
DEFAULT_FOLD = _core.DEFAULT_FOLD
DEFAULT_CASEFOLD = _core.DEFAULT_CASEFOLD
MAX_FILE_BYTES = _core.MAX_FILE_BYTES
MAX_LINE_BYTES = _core.MAX_LINE_BYTES
MAX_WORD_BYTES = _core.MAX_WORD_BYTES
MAX_CODEPOINTS = _core.MAX_CODEPOINTS
MAX_STATES = _core.MAX_STATES
MAX_ENTRIES = _core.MAX_ENTRIES
MAX_FLOAT32 = _core.MAX_FLOAT32
POS_TAGS = _core.POS_TAGS
POS_INDEX = _core.POS_INDEX
apply_fold = _core.apply_fold
build = _core.build
build_dat = _core.build_dat
build_trie = _core.build_trie
fold_key = _core.fold_key
read_rows = _core.read_rows


def main() -> int:
    return _core.main()


if __name__ == "__main__":
    raise SystemExit(main())
