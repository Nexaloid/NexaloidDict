"""Copy the dictionary into a Nexaloid checkout.

A Nexaloid build wants `data/dict/nexaloid.nxdict` next to its sources. This places the built
artifact and the sources there, either from `built/` or from a released version's artifact.

    python tools/sync_to_checkout.py --nexaloid ../Nexaloid
    python tools/sync_to_checkout.py --nexaloid ../Nexaloid --version 2026.1202.6 --artifact path.nxdict
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILT = ROOT / "built" / "nexaloid.nxdict"
SOURCES = ("nexaloid.tsv", "overlay.tsv", "demote.tsv")
GENERATED = ("traditional.generated.tsv",)

# The shipped Chinese profile folds with NFKC + case folding, and the runtime rejects
# a dictionary whose declared fold disagrees with the profile loading it. Copying an
# older header would replace a working dictionary with one that refuses to load, so
# check before writing.
EXPECTED_MAGIC = b"NXDICT4\0"
EXPECTED_FOLD = (2, 1)


def check_artifact(path: Path) -> None:
    header = path.read_bytes()[:10]
    if header[:8] != EXPECTED_MAGIC:
        raise SystemExit(
            f"{path} is not an NXDICT4 dictionary (magic {header[:8]!r}); "
            "rebuild it: python tools/nxdict_builder.py dict/nexaloid.tsv built/nexaloid.nxdict"
        )
    if tuple(header[8:10]) != EXPECTED_FOLD:
        raise SystemExit(
            f"{path} declares fold {tuple(header[8:10])}, but the shipped profile needs "
            f"{EXPECTED_FOLD} (NFKC + casefold)"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nexaloid", required=True, type=Path)
    parser.add_argument("--artifact", type=Path, help="defaults to built/nexaloid.nxdict")
    parser.add_argument("--no-sources", action="store_true", help="copy only the built artifact")
    args = parser.parse_args()

    target = args.nexaloid / "data" / "dict"
    if not (args.nexaloid / "core").is_dir():
        raise SystemExit(f"{args.nexaloid} does not look like a Nexaloid checkout")

    artifact = args.artifact or BUILT
    if not artifact.is_file():
        raise SystemExit(
            f"missing {artifact}; build it first (python tools/build_release.py --version <v>) "
            "or pass --artifact"
        )
    check_artifact(artifact)
    target.mkdir(parents=True, exist_ok=True)
    shutil.copy2(artifact, target / "nexaloid.nxdict")
    print(f"copied {artifact.name} -> {target / 'nexaloid.nxdict'} ({artifact.stat().st_size / 1e6:.1f} MB)")

    if not args.no_sources:
        for name in SOURCES:
            source = ROOT / "dict" / name
            if source.is_file():
                shutil.copy2(source, target / name)
                print(f"copied {name}")
        for name in GENERATED:
            source = ROOT / "dict" / "generated" / name
            if source.is_file():
                (target / "generated").mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target / "generated" / name)
                print(f"copied generated/{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())