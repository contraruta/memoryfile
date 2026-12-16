# reference/

Single-file, stdlib-only Python (3.8+) reference implementation of the Memoryfile format.

```
python memoryfile.py validate FILE        # fields + hash chain; exit 0 = OK, 1 = ERROR
python memoryfile.py append FILE --lebensbuch "TEXT" [--session-id X] [--kompressionen N] [--verification TEXT]
python memoryfile.py boot FILE            # identity + jumpfile + newest entry, paste into a fresh/dying session
python memoryfile.py hash FILE            # SHA-256 of each chain entry
python -m unittest                        # run the tests (from this folder)
```

`previous_hash` = SHA-256 of the previous entry serialized as `json.dumps(entry, sort_keys=True, ensure_ascii=False, separators=(",", ":"))` in UTF-8. `append` never edits old entries.
