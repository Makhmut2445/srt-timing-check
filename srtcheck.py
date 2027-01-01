"""Offline SubRip timing checks for editors and CI."""
import argparse
import json
import re
from pathlib import Path

STAMP = r"([0-9]{2,6}):([0-5][0-9]):([0-5][0-9]),([0-9]{3})"
TIMING = re.compile(STAMP + r"\s*-->\s*" + STAMP + r"(?:\s+.*)?")


def millis(fields):
    h, m, s, ms = map(int, fields)
    return ((h * 60 + m) * 60 + s) * 1000 + ms


def blocks(text):
    rows = []
    for line, value in enumerate(text.splitlines(), 1):
        if value.strip():
            if not rows:
                first = line
            rows.append(value.strip())
        elif rows:
            yield first, rows
            rows = []
    if rows:
        yield first, rows


def check(text, min_ms=0):
    issues, intervals = [], []
    previous = -1
    count = 0

    def report(line, code, **details):
        issues.append(dict(line=line, code=code, **details))

    for count, (first, rows) in enumerate(blocks(text.lstrip("\ufeff")), 1):
        indexed = rows[0].isascii() and rows[0].isdigit()
        if not indexed or rows[0].lstrip("0") != str(count):
            report(first, "bad-index", expected=count)
        offset = int(indexed)
        line = first + offset
        match = TIMING.fullmatch(rows[offset]) if len(rows) > offset else None
        if not match:
            report(min(line, first + len(rows) - 1), "bad-timing")
            continue
        if len(rows) == offset + 1:
            report(line, "missing-text")
        for i, row in enumerate(rows[offset + 1:], 1):
            if TIMING.fullmatch(row):
                report(line + i, "missing-separator")
        start = millis(match.groups()[:4])
        end = millis(match.groups()[4:])
        if start < previous:
            report(line, "out-of-order")
        previous = start
        if end <= start:
            report(line, "nonpositive-duration")
            continue
        if end - start < min_ms:
            report(line, "short", duration_ms=end - start)
        intervals.append((start, line, end))

    if not count:
        report(1, "empty")
    # Keep the longest running cue to catch nested overlaps.
    latest_end = -1
    for start, line, end in sorted(intervals):
        if start < latest_end:
            report(line, "overlap", other_line=latest_line,
                   overlap_ms=min(end, latest_end) - start)
        if end > latest_end:
            latest_end, latest_line = end, line
    return sorted(issues, key=lambda item: item["line"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--min-ms", type=int, default=0)
    args = parser.parse_args(argv)
    if args.min_ms < 0:
        parser.error("--min-ms must be nonnegative")
    results = []
    status = 0
    for path in args.files:
        try:
            issues = check(path.read_text(encoding="utf-8-sig"), args.min_ms)
            status = max(status, int(bool(issues)))
        except (OSError, UnicodeError) as error:
            issues = [dict(line=0, code="read-error", reason=str(error))]
            status = 2
        results.append(dict(file=str(path), issues=issues))
        if not args.json:
            if not issues:
                print(f"{path} OK")
            for item in issues:
                info = " ".join(f"{k}={v}" for k, v in item.items()
                                if k not in ("line", "code"))
                print(f"{path}:{item['line']} {item['code']} {info}".rstrip())
    if args.json:
        print(json.dumps(results, indent=2))
    return status


if __name__ == "__main__":
    raise SystemExit(main())
