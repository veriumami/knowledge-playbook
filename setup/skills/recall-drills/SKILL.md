---
name: recall-drills
description: "Short spaced-recall drills built from the exact items in the person's own ingested sources: definitions, rules, holdings, formulas, key figures. Use when the user says 'drill me', 'flashcards', 'test my recall', 'review session', or wants a quick daily review before an exam. Needs sources that have been through ingest.py; says so if there are none."
---

# Recall drills

Ten to fifteen minutes. Retrieval, not teaching. Every card is an exact item from the learner's sources, so a wrong card cannot be invented.

## Cards

Build cards only from `accepted.json` in the project (items already matched to their page, made by `ingest.py`). One card per item:

- definition, rule, holding, statutory text: ask for it from its label or the term; the answer is the item's exact text with source and page.
- equation or formula: ask what it computes or ask for it from its name; the answer is the item.
- a figure: ask for the value from its description; the answer is the value with source and page.
- a case or citation: ask what it stands for only if a `holding` or `reasoning` item is linked to it; otherwise ask only for the citation.

If the project has no `accepted.json`, say: "Nothing has been ingested for this yet, so I have no checked items to drill. Run the ingestion first, or use learn-by-questions on general knowledge." Do not make cards from memory.

## Schedule

State lives in `<project>/learning/recall.json`: for each item id, `box` (1 to 5), `due` (date), `misses`. A correct answer moves the card up a box; a miss sends it to box 1. Intervals by box: 1, 2, 4, 8, 16 days. A session takes due cards first, then new ones, 15 at most.

## Running a drill

- One card at a time. Show the prompt, wait for the answer.
- Grade strictly against the item's text. Right, partly right (say what was missing), or wrong. Partly right counts as a miss for scheduling.
- After the answer, show the exact item with its source and page. One sentence of explanation at most.
- A card missed three times is listed at the end as "needs teaching, not drilling", with a pointer to the worked-example or question-led skill.

## End

Show: cards done, right first time, cards due tomorrow, and the "needs teaching" list. Write the state file.
