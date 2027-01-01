# SRT Timing Check

Catch overlapping, reversed or unusually brief captions before publishing a video.
Runs locally with Python 3.10+ and the standard library. Reports contain file paths
and line numbers, while dialogue stays out of the report. Input files are read only.

## Quick start

Download `srtcheck.py` or clone this repository. Run from the project directory.

```sh
python srtcheck.py example.srt
python srtcheck.py --min-ms 800 --json example.srt
```

The example intentionally fails. The second caption starts 250 ms early.

```text
example.srt:6 overlap other_line=2 overlap_ms=250
```

Move the second start to 00:00:02,000 to clear the overlap.
Adjacent cues are allowed. Intentional simultaneous dialogue is also flagged,
so review findings before changing your captions.

## Automation

Pass one or more UTF-8 SRT paths (BOM supported). Exit codes are 0 for clean
files, 1 for findings and 2 for input or usage errors. JSON returns a list of
objects with `file` and `issues`. Each issue has a one-based `line` (0 for
read errors), a `code` and optional details.

Use sequential numbers from 1, blank lines between cues and HH:MM:SS,mmm
timestamps. The checker also flags missing text, malformed timing lines,
out-of-order starts and nonpositive durations. For each overlapping cue it
reports one conflict with the prior cue ending latest. It does not interpret
caption styling or check the media duration.

## Contributing

Run `python -m unittest`. Include a small synthetic SRT example and expected
result when reporting a bug. Please keep private transcripts out of issues.

MIT licensed.
