"""Build the dictionary and write a release manifest.

A release is a directory of metadata plus the artifact. The artifact itself is not committed - it
is 78 MB and reproducible from `dict/`, so it belongs in the GitHub release for the version.

    python tools/build_release.py --version 2026.1202.6
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DICT_SOURCE = ROOT / "dict" / "nexaloid.tsv"
BUILT = ROOT / "built" / "nexaloid.nxdict"
RELEASES = ROOT / "releases"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def counts(built: Path) -> tuple[int, int, int]:
    header = built.read_bytes()[:24]
    if header[:8] in (b"NXDICT3\0", b"NXDICT4\0"):
        # v3 and v4 declare the fold before the counts.
        codepoints, states, entries = struct.unpack_from("<3I", header, 10)
    else:
        codepoints, states, entries = struct.unpack_from("<3I", header, 8)
    return codepoints, states, entries


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--source", type=Path, default=DICT_SOURCE)
    parser.add_argument("--skip-build", action="store_true")
    args = parser.parse_args()

    if not args.skip_build:
        BUILT.parent.mkdir(parents=True, exist_ok=True)
        result = subprocess.run(
            [sys.executable, str(ROOT / "tools/nxdict_builder.py"), str(args.source), str(BUILT)],
            check=False,
        )
        if result.returncode != 0:
            raise SystemExit("nxdict build failed")

    if not BUILT.is_file():
        raise SystemExit(f"missing built dictionary: {BUILT}")
    verify = subprocess.run(
        [sys.executable, str(ROOT / "tools/verify_dict.py"), str(BUILT)], check=False
    )
    if verify.returncode != 0:
        raise SystemExit("dictionary verification failed")

    codepoints, states, entries = counts(BUILT)
    directory = RELEASES / args.version
    directory.mkdir(parents=True, exist_ok=True)
    header = BUILT.read_bytes()[:10]
    fold = {
        "format": "NXDICT4",
        "form": {0: "none", 1: "nfc", 2: "nfkc"}.get(header[8], "unknown"),
        "case_fold": bool(header[9]),
    }
    manifest = {
        "version": args.version,
        "artifact": "nexaloid.nxdict",
        "artifact_bytes": BUILT.stat().st_size,
        "artifact_sha256": sha256(BUILT),
        "source": args.source.name,
        "source_sha256": sha256(args.source),
        "codepoints": codepoints,
        "states": states,
        "entries": entries,
        # The runtime rejects a dictionary whose declared fold disagrees with the
        # profile loading it, so every release records it.
        "fold": fold,
    }
    (directory / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (directory / "nexaloid.nxdict.sha256").write_text(
        f"{manifest['artifact_sha256']}  nexaloid.nxdict\n", encoding="utf-8", newline="\n"
    )
    print(json.dumps(manifest, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())