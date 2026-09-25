# diskrep-cli

`diskrep` reports how much space each direct child of a directory occupies.
It walks every subtree once, skips symbolic links, counts hard links a single
time, and prints the entries that clear a size threshold. Output is either a
fixed-width table or JSON for further processing.

## Quick start

python -m diskrep.cli /var --top 15 --min-mb 100

## Flags

| Flag | Default | Meaning |
| --- | --- | --- |
| `root` | `.` | Directory whose children are measured. |
| `--top N` | `15` | Keep only the N largest entries after sorting. |
| `--min-mb N` | `100` | Drop entries smaller than N mebibytes. |
| `--json` | off | Emit a JSON document instead of the table. |
| `-h`, `--help` | - | Show usage and exit. |

Exit codes: `0` on success, `2` for usage errors or an unreadable root.

## Sample output

    $ python -m diskrep.cli /var --top 3 --min-mb 1
    SIZE(MB)    FILES  PATH
    --------------------------------------
       842.3    19044  /var/lib
       131.0     2210  /var/log
         2.4       18  /var/cache
    ----------------------------------
       975.7           3 entries

The same scan as JSON:

    $ python -m diskrep.cli /var --top 3 --min-mb 1 --json
    {
      "entries": [
        {"files": 19044, "path": "/var/lib", "size_bytes": 883200000, "size_mb": 842.3}
      ],
      "root": "/var",
      "total_bytes": 883200000
    }

## Notes

- Sizes are file lengths, not allocated blocks, so sparse files read small.
- Hard links are counted once per device and inode pair, matching `du`.
- Symbolic links contribute nothing and are never followed.
- Unreadable subdirectories are treated as empty rather than aborting.
- Entries are sorted by size descending, then by path for stable output.

## Tests

python -m unittest discover -s tests -v
