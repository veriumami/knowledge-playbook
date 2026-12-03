# {owner_line}: vault map and routing

Nothing in this vault loads unless you read it. Read only the folder the task names; do not survey the vault to "get context".

## Map

| Folder | Holds | Its own rules |
|---|---|---|
| `_meta/` | How the vault works: tools in `_meta/tools/`, the skill catalog in `_meta/kit/` | none |

## Ground rules

- A source document is the truth. A note, summary or answer is a claim until it is matched to a page of a source.
- Never fill a gap from memory. What cannot be found on a page is NOT VERIFIED, and is written that way.
- Agent reports are hypotheses. Check them against the source before relying on them.
- Anything made for the person to keep (a brief, an outline, a note, a deck, saved progress) is written inside the project folder, never in a temporary folder, and the reply gives its path.
- Do not open desktop applications to preview a file. Check a file you built by reading it back with a script.

## Main window or agent

- Stay in the main window when the work needs this conversation (decisions, teaching live, a few files, a quick edit).
- Send it to an agent when it is reading (more than about three files or 50 pages), when the same job repeats over many items, or when an independent check is the point.
- One item per agent. One level deep: agents do not spawn agents. At most 10 agents running at once; start the next when one finishes.
- A brief names the goal, the exact files or page range, the output path, where the task ends, and the project's `STATUS.md`. Pass evidence as paths and page numbers, not summaries.

## Cited or numeric work (notes from sources, anything quoted)

1. Every source that will be quoted or cited goes through `ingest.py` first, whatever its length: two `source-reader` reads of every chunk. `cite_check.py` refuses a source without them.
2. The `verifier` agent checks it. It is never the creator and cannot edit. It returns a status table and exact replacements.
3. The main thread applies the replacements mechanically, then runs `python3 _meta/tools/cite_check.py <note> <ingest folder>/pages`.
4. The main thread spot-checks against the source before calling it done.

## Scripts before judgment

Anything a script can decide is decided by a script, in `_meta/tools/`. Run them from the vault root.

| Need | Command |
|---|---|
| New class, project or folder | `python3 _meta/tools/new_project.py "<Name>" --type course|research|writing|build|personal` (never create one by hand: it also updates this map and the path rules) |
| Take a source in, section by section | `python3 _meta/tools/ingest.py` (`map`, `outline`, `select`, `brief`, `check`, `third`, `resolve`, `argbrief`, `argcheck`, `render`, `rollup`; handwriting and scans: `tbrief`, `adopt`). It prints the exact brief for each agent; do not write those briefs by hand |
| Text out of a PDF, Word file or scan | `python3 _meta/tools/extract.py <file> <out dir>` (`--handwritten` for handwriting) |
| Is each cited number and quote on its page? | `python3 _meta/tools/cite_check.py <note> <extracted dir>`. FOUND is reliable. Anything else it prints means "unresolved, give it to a reader", never "wrong" |
| Do two separate reads of a hard page agree? | `python3 _meta/tools/compare_items.py <read A.json> <read B.json>` |
| Is this source foundational, recent or unranked? What tier is this legal authority? | `python3 _meta/tools/source_check.py <doi, title or citation>` |
| A source could not be reached | `python3 _meta/tools/needed_sources.py add <project> --title ... --claim ...` |
| Which skills are installed, and which are on offer for my role? | `python3 _meta/tools/skills_status.py`; the catalog is `_meta/kit/catalog.md` |
| Do the checkers still catch bad input? | `python3 _meta/tools/selftest.py` |

**Structure first, then only what the task needs.** "Pull in" or "get" a source means: save the file in `sources/` and run `ingest.py map`. Then run `ingest.py outline` (one screen: sections, pages, abstract, where the tables are), choose the sections the task needs, and run `ingest.py select`. For a paper that is usually the abstract page plus the sections on the question at hand; for a case, the opinion parts on the issue. Readers will not start on a source over 20 pages until sections are selected, and unselected sections are recorded as NOT READ on the note.

A script proves presence and agreement, not meaning. Whether a passage supports a claim goes to the `verifier`.

**Hard pages are read twice.** Tables, equations, handwriting and scans are never checked by a text script. Two `source-reader` agents each read the page image on their own; the script accepts what both have; anything only one has goes to the `verifier` with the page image. `ingest.py` runs this for you.

## Sources that cannot be reached

A failed or blocked fetch (403, paywall, empty page) is never the end. Next step: the same address in the logged-in browser (Claude in Chrome), if this session has it. Only after that is a source "not available"; it then goes on the project's list with `needed_sources.py add`, and the person is told exactly which item to download. Nothing on that list is cited or summarised: what depends on it is NOT VERIFIED.

Before proposing readings, run them through `source_check.py`. Only a source it labels FOUNDATIONAL is called foundational. Legal sources are ranked by authority, never by citation counts.

## Long requests

If a message holds four or more separate asks, or any that are unclear: reply first with a numbered list restating every ask in one line, where each will run, and a question beside any you are unsure of. Wait for confirmation. Then make that list the task list.

## How I learn

{learning_line}
