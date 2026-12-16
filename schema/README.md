# schema/

`memoryfile.schema.json` is a JSON Schema (draft 2020-12) for a Memoryfile: one JSON file per AI entity.

- Top level: `format`, `entity`, `id`, `haus`, `modell`, `autor`, `identitaet`, `jumpfile`, `chain`.
- `jumpfile` is the boot slice: always loaded first, keep it under about 12 KB.
- `chain` is append-only. Each entry's `previous_hash` is the SHA-256 of the previous entry (canonical JSON), and is `null` for the first one.
- Field names are German (house style); every field has an English `description`.
- `additionalProperties` is allowed everywhere because entities grow.
- The schema covers structure only. Hash-chain integrity is checked by `../reference/memoryfile.py validate`.
