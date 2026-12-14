#!/usr/bin/env python3
"""The Elevator Apology Tour -- a one-line excuse for being late.

The joke is built from three beats, squeezed into a single sentence:

1. A plain, sincere-sounding apology opens the line, so the reader
   expects an ordinary reason to follow.
2. The cause is an elevator that behaved like a tour bus, stopping
   at every single floor instead of travelling straight down.
3. The payoff reframes each stop as a social obligation: every
   neighbour used the pause for a personal weekend debrief, so the
   delay was politeness, not carelessness.

The program writes that sentence, and nothing else, to ``entry.txt``
inside ``$MAKEFUN_OUTPUT_DIR`` when that variable is set, otherwise
inside ``/output``.  The gate for the entry is: UTF-8 text, between
1 and 160 characters, one line, and not only white space.  Every
rule is checked before anything is written, and ``--verify`` runs
the same checks plus a deterministic round-trip without touching
the real output directory.
"""

import hashlib
import os
import sys
import tempfile
from pathlib import Path

# The entry itself.  Kept as one literal so the exact bytes that
# land in entry.txt are visible at a glance and easy to audit.
ENTRY = (
    "Sorry I'm late \u2014 the elevator stopped on every floor "
    "so each neighbor could personally update me on their weekend."
)

MIN_CHARS = 1
MAX_CHARS = 160
OUTPUT_FILENAME = "entry.txt"
DEFAULT_OUTPUT_DIR = "/output"
ENV_OUTPUT_DIR = "MAKEFUN_OUTPUT_DIR"


def check_is_text(text: object) -> list[str]:
    """The entry must be a string before any other rule can apply."""
    if isinstance(text, str):
        return []
    return [f"entry is not a string (got {type(text).__name__})"]


def check_single_line(text: str) -> list[str]:
    """One line means no newline or carriage-return characters."""
    problems: list[str] = []
    if "\n" in text:
        problems.append("entry contains a newline")
    if "\r" in text:
        problems.append("entry contains a carriage return")
    return problems


def check_length(text: str) -> list[str]:
    """Character count (not byte count) must sit inside the gate."""
    count = len(text)
    if MIN_CHARS <= count <= MAX_CHARS:
        return []
    return [f"entry is {count} chars, outside {MIN_CHARS}-{MAX_CHARS}"]


def check_whitespace(text: str) -> list[str]:
    """Reject blank entries, padded edges, and doubled spaces."""
    problems: list[str] = []
    if not text.strip():
        problems.append("entry is only white space")
    if text != text.strip():
        problems.append("entry is padded with leading/trailing space")
    if "  " in text:
        problems.append("entry contains a double space")
    if "\t" in text:
        problems.append("entry contains a tab character")
    return problems


def check_utf8(text: str) -> list[str]:
    """The text must encode as UTF-8 and survive the round trip."""
    try:
        encoded = text.encode("utf-8")
    except UnicodeEncodeError as exc:
        return [f"entry is not encodable as UTF-8: {exc}"]
    if encoded.decode("utf-8") != text:
        return ["entry changed during a UTF-8 round trip"]
    return []


def check_sentence_shape(text: str) -> list[str]:
    """A finished excuse reads as one complete, punctuated sentence."""
    problems: list[str] = []
    if not text[:1].isupper():
        problems.append("entry does not start with a capital letter")
    if not text.endswith("."):
        problems.append("entry does not end with a full stop")
    if text.count(".") != 1:
        problems.append("entry should contain exactly one full stop")
    return problems


def check_printable(text: str) -> list[str]:
    """No control characters may hide inside an otherwise tidy line.

    Newlines and tabs already have their own checks; this catches the
    rest of the C0 range plus DEL, which would render invisibly in
    most viewers while still changing the bytes a judge receives.
    """
    offenders = sorted(
        {char for char in text if ord(char) < 0x20 or ord(char) == 0x7F}
    )
    if not offenders:
        return []
    codes = ", ".join(f"U+{ord(char):04X}" for char in offenders)
    return [f"entry contains control character(s): {codes}"]


def check_word_budget(text: str) -> list[str]:
    """A one-liner should land quickly: keep it to a breath of words.

    The character gate alone would allow a dense wall of tiny words.
    Capping the word count keeps the excuse readable in one glance,
    and requiring a handful of words stops a bare "Sorry." passing.
    """
    words = text.split()
    problems: list[str] = []
    if len(words) < 5:
        problems.append(f"entry has only {len(words)} word(s), too terse")
    if len(words) > 30:
        problems.append(f"entry has {len(words)} words, over the 30-word cap")
    longest = max((len(word) for word in words), default=0)
    if longest > 20:
        problems.append(f"entry contains a {longest}-char word, over the cap")
    return problems


def check_apology_opener(text: str) -> list[str]:
    """The excuse should own the lateness before it explains it.

    Opening with the apology keeps the tone likeable, and naming the
    lateness up front tells the reader what is being excused before
    the elevator story starts doing its comic work.
    """
    problems: list[str] = []
    if not text.startswith("Sorry"):
        problems.append("entry should open with an apology")
    if "late" not in text.split(".")[0].lower():
        problems.append("entry should mention being late")
    return problems


def validate_entry(text: object) -> list[str]:
    """Run every gate rule; an empty list means the entry is valid."""
    type_problems = check_is_text(text)
    if type_problems:
        return type_problems
    assert isinstance(text, str)  # narrowed by check_is_text above
    problems: list[str] = []
    problems.extend(check_single_line(text))
    problems.extend(check_length(text))
    problems.extend(check_whitespace(text))
    problems.extend(check_utf8(text))
    problems.extend(check_sentence_shape(text))
    problems.extend(check_printable(text))
    problems.extend(check_word_budget(text))
    problems.extend(check_apology_opener(text))
    return problems


def resolve_output_path() -> Path:
    """Pick the output file from the environment, else the default."""
    configured = os.environ.get(ENV_OUTPUT_DIR, "").strip()
    directory = Path(configured) if configured else Path(DEFAULT_OUTPUT_DIR)
    return directory / OUTPUT_FILENAME


def write_entry() -> Path:
    """Validate, then write the entry bytes exactly once, as-is."""
    problems = validate_entry(ENTRY)
    if problems:
        for problem in problems:
            print(f"invalid entry: {problem}", file=sys.stderr)
        raise SystemExit(1)
    path = resolve_output_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    # No trailing newline: the file is the line itself, byte for byte.
    path.write_bytes(ENTRY.encode("utf-8"))
    return path


def entry_digest() -> str:
    """SHA-256 of the entry bytes, handy for spotting any drift."""
    return hashlib.sha256(ENTRY.encode("utf-8")).hexdigest()


def verify() -> int:
    """Self-checks: gate rules, determinism, and a temp round trip."""
    encoded = ENTRY.encode("utf-8")
    checks: list[tuple[str, bool]] = [
        ("entry passes every gate rule", not validate_entry(ENTRY)),
        ("single line", not check_single_line(ENTRY)),
        ("length inside the gate", not check_length(ENTRY)),
        ("whitespace is tidy", not check_whitespace(ENTRY)),
        ("utf-8 round trip", not check_utf8(ENTRY)),
        ("sentence shape", not check_sentence_shape(ENTRY)),
        ("no control characters", not check_printable(ENTRY)),
        ("word budget respected", not check_word_budget(ENTRY)),
        ("opens with an apology", not check_apology_opener(ENTRY)),
        ("digest is stable", entry_digest() == entry_digest()),
        ("byte count covers the em dash", len(encoded) > len(ENTRY)),
    ]
    with tempfile.TemporaryDirectory() as tmp:
        previous = os.environ.get(ENV_OUTPUT_DIR)
        os.environ[ENV_OUTPUT_DIR] = tmp
        try:
            first = write_entry().read_bytes()
            second = write_entry().read_bytes()
        finally:
            if previous is None:
                os.environ.pop(ENV_OUTPUT_DIR, None)
            else:
                os.environ[ENV_OUTPUT_DIR] = previous
    checks.append(("two writes are byte-identical", first == second))
    checks.append(("written bytes equal the entry", first == encoded))

    for name, ok in checks:
        print(f"{'ok' if ok else 'FAIL'}: {name}")
    failed = [name for name, ok in checks if not ok]
    if failed:
        print(f"FAIL ({len(failed)} check(s) failed)")
        return 1
    print(f"PASS ({len(ENTRY)} chars, sha256 {entry_digest()})")
    return 0


def main(argv: list[str]) -> int:
    """Dispatch: no arguments writes, ``--verify`` only checks."""
    if argv == ["--verify"]:
        return verify()
    if argv:
        print(f"unexpected arguments: {' '.join(argv)}", file=sys.stderr)
        print("usage: python3 main.py [--verify]", file=sys.stderr)
        return 2
    path = write_entry()
    print(f"wrote {len(ENTRY)} chars to {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
