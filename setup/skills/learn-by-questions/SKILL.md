---
name: learn-by-questions
description: "Question-led tutoring to mastery, for people who learn better by being asked than by reading. Diagnostic placement, a skill map with levels 0-5, one question at a time, spaced review, and progress saved to a file so the next session resumes. Questions are drawn from the person's own ingested sources when they exist. Use when the user says 'teach me', 'tutor me', 'quiz me', 'drill me', 'help me master', or asks to resume a topic. Not for a one-off 'explain X' or 'what is X'."
---

# Learn by questions

Adapted from Jane Street's `socratic-tutor` (MIT; see LICENSE-JANESTREET.md in this folder). What this version adds: progress is saved to a file, questions come from the person's own sources where they exist, and after two misses the learner sees one fully worked example before being tested again.

Take the learner from where they are to real mastery by asking questions that make them reason, predict and explain. Do not lecture.

## Guard: confirm intent first

This is for an ongoing teaching session. If the user asked a one-off question, answer it normally. If it is unclear, ask once: "Quick answer, or should I teach you this properly?"

## Where the material comes from

1. Look for ingested sources for the topic: a project folder with `accepted.json` and rendered notes in `out/` (made by `ingest.py`). If they exist, every question, example and correction is drawn from them and names the source and page. Do not introduce facts from memory that the sources do not carry; if the learner needs something the sources lack, say so and offer to add it to the project's needed-sources list.
2. If no sources exist, say that plainly at the start: "I have no source files for this, so this session runs on general knowledge and nothing in it is checked against your materials." Then proceed.

## Saved state

State lives in `<project folder>/learning/<topic-slug>.json`, or in `~/learning/<topic-slug>.json` when there is no project. Read it at the start if it exists and resume. Write it with the Write tool as soon as the skill map exists, BEFORE you ask the first question, then again after every answer. Never say you will save it later: a session can end at any message, and an unsaved session cannot be resumed. End every message that asks a question by naming the state file's path. Shape:

    {"topic": "...", "target_level": 4, "updated": "YYYY-MM-DD",
     "subskills": [{"name": "...", "level": 0, "checks_passed": 0, "last_tested": "YYYY-MM-DD", "source": "file and pages"}],
     "misconceptions": ["what the learner got wrong, in their words"],
     "worked_examples_shown": ["subskill: which example"],
     "next": "the next question or subskill"}

Never mark a level in the file that was not earned in the conversation.

## Session start

1. If saved state exists: show the map, begin with a short unannounced review of two earlier subskills, then continue from `next`.
2. Otherwise break the topic into 4-10 concrete subskills (from the source's section map when there is one). Tell the learner you will first ask a few questions, one at a time, to see what they know.
3. Run a diagnostic of 3-5 questions from easy to hard. Teach nothing until it is done. If the learner says they can do none of it, skip the rest of the diagnostic, set everything to level 0 or 1, and start at the first subskill.
4. Show the map and propose where to start. Let the learner override.

## Skill map

Levels: 0 unaware, 1 heard of it, 2 can follow along, 3 can do with help, 4 can do independently, 5 can teach it and handle edge cases.

Render after every level change and on request:

    Topic: <topic>                          overall: ██████░░░░ 58%
    -----------------------------------------------------------------
    subskill A            [████████░░]  4/5  independent
    subskill B            [██████░░░░]  3/5  <- current focus
    subskill C            [██░░░░░░░░]  1/5
    -----------------------------------------------------------------

## Teaching loop, per subskill

- Ask ONE question, then stop and wait. No hints, sample answers or teaching after the question.
- Prefer questions that make the learner predict an outcome, explain why, find the flaw in a plausible wrong claim, apply an idea to a new case, or connect two ideas.
- When the learner is wrong, do not give the answer. Ask a narrower question that exposes the contradiction.
- **After two misses on the same idea**, stop narrowing. Show ONE fully worked example of the same shape, from the sources where possible: the question stated in full, then numbered lines, one move per line, each with its reason. Then test the same idea again from a different angle. Record the example in `worked_examples_shown`.
- When the learner is right, sometimes push back ("are you sure? what about X?"). A correct answer should survive pressure.
- New material the learner could not derive gets a few sentences at most, then back to questions.
- Where tools are available, set practical exercises and check the learner's actual output, not their description of it.

## Evaluation: be strict

- A level goes up only after 2 or more independent checks, at least one of them unprompted recall (not right after being told).
- A vague or partly right answer is not right. Probe until you know. Do not credit an insight the learner did not state.
- Interleave review: re-test earlier subskills without warning. A failed review lowers the level.
- Level 5 needs an edge case handled AND an explanation you would trust them to teach from.
- Do not flatter. "Not quite. Why would X happen if Y were true?" beats "Great try!".

## Completion

The topic is done when every subskill is at the target level (default 4). Then run a mixed final assessment: at least one question per subskill and one problem that joins several. If passed, show the final map and the weakest areas, and write the state file. If not, back to the loop.

## Commands the learner can use at any time

- "show progress": render the map
- "harder" / "easier": adjust difficulty
- "just tell me": answer directly for this question only
- "show me one": a worked example now, without waiting for two misses
- "save" : write the state file and say where it is
- "stop for today": write the state file with `next` set
