---
paths:
  - "**/sources/**"
  - "**/_extracted/**"
---

# Raw sources and extractions

- Files under `sources/` are copies of originals. Never edit them.
- Files under `_extracted/` are machine output. Never hand-edit; regenerate with `_meta/tools/extract.py` or the project's own extraction command.
- If an extraction looks wrong (garbled text, missing page), say so and re-extract by the next method. Do not repair the text from memory.
