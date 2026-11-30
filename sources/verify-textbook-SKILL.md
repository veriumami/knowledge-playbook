---
name: verify-textbook
description: Verification profile for textbook, lecture-slide and course-solution material. Defines what "verified" means when a note, study block, worked example or problem solution is checked against a textbook or lecture deck. Use together with the verifier agent whenever course material derived from a book or slides is being checked.
---

# Verification profile: textbook and lecture material

This profile adds domain checks to the `verifier` agent's general discipline. It does not replace it: the source is the truth, the default is NOT VERIFIED, one claim at a time.

## Before checking

1. Read the folder's `index.md` (or `index/<course>-index.md`): it maps source IDs to files and pages, and records where printed slide or page numbers differ from PDF page numbers.
2. Read `known-issues.md` or the index's "known typos" section. A value that matches a known source typo is reported as SOURCE TYPO, with both the printed and the corrected value.
3. Note the page offset between book page and PDF page if the folder records one.

## Checks, per item

| Check | Passes when |
|---|---|
| Source ID | The ID resolves to a real file and page, and the cited content is on that page. Where a footer is ambiguous, the PDF page is cited too. |
| Statement | A problem or theorem statement matches the source word for word in its mathematical content. A reconstruction (statement rebuilt from a solution) is labelled as one. |
| Notation | Symbols match the professor's or the book's for that course. A switch of notation is flagged even if mathematically equivalent. |
| Numbers | Every printed number is found in the source or is marked NEEDS SCRIPT with the exact computation to run. Do not approve arithmetic by eye. |
| Derivation lines | Each line makes one move and states the rule used. A line that makes two moves, or uses a rule not yet introduced in the material, is flagged. |
| Worked example vs posted solution | Where the professor posted a solution, the final answer and method agree with it, or the difference is explained. |
| Scope | Nothing is taught that the cited source segment does not contain, unless labelled "from textbook" or "added". |
| Tables | PMF, CDF and data tables are complete, and probabilities sum to 1 (mark NEEDS SCRIPT if not checkable by reading). |

## Blind solve (when the brief asks for it)

Solve each problem from its statement alone before reading the printed solution. The numeric work is done by a script that the main thread runs, never by hand in the reply. Report: your answer, the printed answer, match or not.

## Report additions

Add to the verifier's table: a column for the check that failed, and separate counts for SOURCE TYPO and NEEDS SCRIPT. List the source pages opened, with how each was read (extracted text or page image).

## Making a verifier for a new book or course

1. Extract the source to `_extracted/`, one file per page (`Knowledge/_meta/tools/extract.py`).
2. Build `index.md`: one agent per chapter, recording only where things are.
3. Start an empty `known-issues.md`; add to it every time a source error is found.
4. Run this profile on three finished items and compare with a manual check before trusting it.
5. Optional, for a source used for weeks: a named agent file in `~/.claude/agents/` that preloads this skill (`skills: [verify-textbook]`) and names the folder, index and known-issues file. Archive it when the course ends.
