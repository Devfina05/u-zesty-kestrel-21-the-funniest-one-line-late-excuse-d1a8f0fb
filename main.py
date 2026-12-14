#!/usr/bin/env python3
"""The Elevator Apology Tour.

Writes a single-sentence excuse for being late to entry.txt in the
output directory: $MAKEFUN_OUTPUT_DIR if set, else /output.
Gate: UTF-8 text, 1-160 characters, not only white space.
"""

import hashlib
import os
import sys
import tempfile
from pathlib import Path

ENTRY = "Sorry I'm late — the elevator stopped on every floor so each neighbor could personally update me on their weekend."

MIN_CHARS = 1
MAX_CHARS = 160


def validate_entry(text: str) -> list[str]:
    """Return a list of validation problems; empty means valid."""
    problems: list[str] = []
    if not isinstance(text, str):
        return ["entry is not a string"]
    if "\n" in text or "\r" in text:
        problems.append("entry must be a single line")
    if text != text.strip() or not text.strip():
        problems.append("entry must not be blank or padded with whitespace")
    if not (MIN_CHARS <= len(text) <= MAX_CHARS):
        problems.append(
            f"entry length {len(text)} outside {MIN_CHARS}-{MAX_CHARS} chars"
        )
    try:
        text.encode("utf-8")
    except UnicodeEncodeError as exc:
        problems.append(f"entry is not encodable as UTF-8: {exc}")
    if "  " in text:
        problems.append("entry contains a double space")
    if not text.endswith("."):
        problems.append("entry must end with a full stop")
    return problems


def output_path() -> Path:
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    return Path(out_dir) / "entry.txt"


def write_entry() -> Path:
    problems = validate_entry(ENTRY)
    if problems:
        for problem in problems:
            print(f"invalid entry: {problem}", file=sys.stderr)
        raise SystemExit(1)
    path = output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    # Single line, UTF-8, no trailing newline beyond the line itself.
    path.write_bytes(ENTRY.encode("utf-8"))
    return path


def verify() -> int:
    """Self-checks: entry validity, determinism, and round-trip write."""
    encoded = ENTRY.encode("utf-8")
    checks: list[tuple[str, bool]] = [
        ("entry passes validation", not validate_entry(ENTRY)),
        ("single line", "\n" not in ENTRY and "\r" not in ENTRY),
        ("length in range", MIN_CHARS <= len(ENTRY) <= MAX_CHARS),
        ("not only whitespace", bool(ENTRY.strip())),
        ("utf-8 round-trip", encoded.decode("utf-8") == ENTRY),
        (
            "deterministic hash",
            hashlib.sha256(encoded).hexdigest()
            == hashlib.sha256(ENTRY.encode("utf-8")).hexdigest(),
        ),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["MAKEFUN_OUTPUT_DIR"] = tmp
        try:
            first = write_entry().read_bytes()
            second = write_entry().read_bytes()
        finally:
            os.environ.pop("MAKEFUN_OUTPUT_DIR", None)
    checks.append(("two writes byte-identical", first == second == encoded))

    failed = [name for name, ok in checks if not ok]
    for name, ok in checks:
        print(f"{'ok' if ok else 'FAIL'}: {name}")
    if failed:
        print(f"FAIL ({len(failed)} check(s) failed)")
        return 1
    print(f"PASS ({len(ENTRY)} chars, sha256 {hashlib.sha256(encoded).hexdigest()})")
    return 0


def main(argv: list[str]) -> int:
    if argv == ["--verify"]:
        return verify()
    if argv:
        print(f"unexpected arguments: {' '.join(argv)}", file=sys.stderr)
        return 2
    path = write_entry()
    print(f"wrote {len(ENTRY)} chars to {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
