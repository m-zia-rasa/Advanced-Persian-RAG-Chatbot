"""List the licence of every installed Python package (N12: check licences before adopting).

Usage: python scripts/licences.py            -> Markdown table on stdout
       python scripts/licences.py --check    -> exit 1 if a package has a non-permissive licence
                                               that is not on the reviewed list below
"""

from __future__ import annotations

import sys
from importlib.metadata import PackageMetadata, distributions

PERMISSIVE_HINTS = (
    "MIT",
    "BSD",
    "Apache",
    "ISC",
    "PSF",
    "Python Software Foundation",
    "Unlicense",
    "0BSD",
)
COPYLEFT_HINTS = ("GPL", "AGPL", "LGPL", "MPL", "EUPL", "SSPL")
OWN_PACKAGE = "persian-dari-rag-platform"  # licence of the platform itself is the owner's decision
# Copyleft licences that were reviewed and accepted, with the reason (add via DECISIONS.md).
REVIEWED = {
    "psycopg": "LGPL-3.0-only; used unmodified as a pip dependency (replaceable) - allowed",
    "psycopg-binary": "LGPL-3.0-only; same as psycopg - allowed",
    "pathspec": "MPL-2.0; file-level copyleft, unmodified dev-tool dependency - allowed",
    "certifi": "MPL-2.0; unmodified - allowed",
}


def licence_of(meta: PackageMetadata) -> str:
    expr = meta.get("License-Expression")
    if expr:
        return str(expr)
    classifiers = [c for c in (meta.get_all("Classifier") or []) if c.startswith("License ::")]
    if classifiers:
        return "; ".join(c.split("::")[-1].strip() for c in classifiers)
    text = str(meta.get("License") or "").strip().splitlines()
    return text[0][:60] if text else "UNKNOWN"


def main(argv: list[str]) -> int:
    rows = sorted(
        {
            (d.metadata["Name"], d.version, licence_of(d.metadata))
            for d in distributions()
            if d.metadata["Name"].lower() != OWN_PACKAGE
        },
        key=lambda r: r[0].lower(),
    )
    flagged: list[str] = []
    print("| Package | Version | Licence | Status |\n|---|---|---|---|")
    for name, version, lic in rows:
        permissive = any(h in lic for h in PERMISSIVE_HINTS)
        copyleft = any(h in lic for h in COPYLEFT_HINTS)
        if name.lower() in REVIEWED:
            status = "reviewed: " + REVIEWED[name.lower()]
        elif copyleft and not permissive:
            status = "REVIEW NEEDED"
            flagged.append(name)
        elif lic == "UNKNOWN":
            status = "UNKNOWN - check manually"
            flagged.append(name)
        else:
            status = "ok"
        print(f"| {name} | {version} | {lic} | {status} |")
    if "--check" in argv and flagged:
        print(f"\nNot reviewed: {', '.join(flagged)}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
