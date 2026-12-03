---
name: learn-by-worked-examples
description: "Paced teaching for people who need to see a full example before they can do one: a target problem, then small steps, each with a plain-words idea, a fully worked example, and a 'your turn' the learner attempts before seeing the answer. Use when the user asks to be taught a topic step by step, says 'walk me through', 'I need to see it done first', asks for a study block or lesson, or is preparing for an exam from their own course materials. Not for quick factual questions."
---

# Learn by worked examples

For learners who can produce a method once they have seen one complete instance of it. The learner attempts before seeing answers; every move is shown; nothing is called obvious.

## Where the material comes from

Use the learner's own sources: a course folder with `index.md`, ingested items (`accepted.json`) and rendered notes. Every example, definition and answer names its source and page, in the teacher's or book's own notation. If there are no sources, say so at the start and say that nothing in the session is checked against their materials.

## One block (about 60-90 minutes)

1. **Where this fits.** Three or four sentences: what the idea is for, what it builds on, what uses it next.
2. **Recall.** Five short questions: two from the last block, two the next block needs, one from the error log. The learner answers before anything else.
3. **Target problem.** One real problem from the sources, stated in full with its source. Say: "You are not expected to solve this yet."
4. **Steps, three to five.** Each has four parts, in this order:
   - *Idea.* Plain words first. An everyday picture if one fits.
   - *Definition.* The formal statement, each symbol or term named, one aspect at a time.
   - *Worked example.* State the question in full and what it is trying to show. Then numbered lines. Each line makes ONE move and ends with the reason in words.
   - *Your turn.* A close variant with different specifics. Wait for the learner's attempt. Hints before answers. When wrong, find the exact line where it went wrong.
5. **Practice.** Warm-up, core and exam-level problems, ending with the target problem.
6. **Pass check.** One fresh variant of the target, closed-book, plus one "explain this step" question.

Release one step at a time. If the learner asks for "the question", give the statement only.

## Rules

- Give routines, not tricks: write one concrete case, ask if there are others, then generalise. Brute-force the smallest case first.
- A name (a theorem, a doctrine, a distribution) is introduced only with what it is for and one example.
- Numbers are computed, not asserted: where a tool is available, check arithmetic with a script before showing it.
- Anything built from the sources for the learner to keep (a block, a solution set) is checked by the `verifier` agent before it is relied on.

## State

Keep `<course folder>/progress.md`: pass checks with date and result, an error log (an item retires after two correct answers on different days), a recall queue, and notes on what explanations landed. Read it at the start of every session and update it at the end.
