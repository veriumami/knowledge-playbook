# 05 · Agents with guardrails

> Parallel sub-agents multiply throughput. They also multiply hallucination
> surface. The system runs them under three controls: a structured brief
> going in, a watchdog while they run, and mandatory skepticism coming
> out. Research work used to ban them outright. It now runs them in
> create, verify, fix sequences over small segments.

## The asymmetry that decides everything

For practical work (scrapers, storefront fixes), a wrong agent verdict
costs a bad afternoon. For academic work it costs the integrity of the
paper. For legal work, worse. The cost of a silent error in the domain
decides how many rails an agent runs on.

- **Production engineering**: agents everywhere. Parallel investigation,
  parallel PRs, background research.
- **Research and cited work**: agents on rails. Every step is cut into
  small segments, and each segment goes through create, verify, fix
  (below).

## What changed: from a ban to create, verify, fix

The research paper was built under a flat ban. Its rule file says
`DO NOT USE AGENTS`, in caps
([sources/research-project-CLAUDE.md](sources/research-project-CLAUDE.md)).
By the operator's account, every source-touching step ran in the main
conversation where it could be watched. Kit versions through 3.1 carried a narrower
form of that ban: extraction could be delegated on rails, while
calibration, cited-text writing and the final citation audit stayed in
the main thread.

Kit 3.2 drops the ban. The operator's observation is that current models
(Claude Opus and Fable class) finish these sequences correctly when the
segments are small enough. The sequence:

1. **Create.** One agent, one segment (a chunk, a lesson, a section). It
   carries the no-inference brief verbatim and writes in small increments.
2. **Script gate.** Anything a deterministic check can prove is checked by
   a script, before any agent spends a verdict on it.
3. **Verify.** A different agent re-reads the segment against the source
   and writes a findings file. The creator never verifies its own work.
4. **Fix.** An agent corrects only what the findings file lists.
5. **Verify again**, then the main thread spot-checks against the source
   and signs off.

The evidence is a textbook-to-flashcard pipeline
([sources/ec-intermediate-README.md](sources/ec-intermediate-README.md)):
14 lessons, one creating agent per lesson reading 220 DPI page renders,
independent verify agents, fix agents, and script gates between stages.
Its recorded result is "2,348 independent verdicts (vocab, patterns,
sentences), **0 open flags**", and a five-row human spot-check against
the page images that matched.

Two limits, stated plainly. The evidence comes from language pipelines,
where a script can check much of the output. Extending the sequence to
long academic papers is the operator's judgment, and it is NOT VERIFIED
on a full paper in this repo yet. And the result belongs to the models it
was run on. The gate keeps the old policy one switch away
(`AGENT_GATE_STRICT=1`) for older ones.

What did not change: unrailed delegation is still refused by the gate,
every agent verdict is still a hypothesis, and the main thread still
checks against the source before anything is called done.

## Guardrail 1: the 7-section spawn brief (going in)

Vague agent prompts stall. The agent doesn't know what "done" looks like,
or doesn't know which files are load-bearing, and both failure modes look
identical from outside: "the agent is taking a while." The fix is a mandatory
brief with seven sections
([sources/agent-spawn-brief-template.md](sources/agent-spawn-brief-template.md)):

1. **Mission statement**: one sentence, the deliverable
2. **Reference docs**: exact paths the agent reads first
3. **Pointers to current code**: the files the agent will modify or touch
4. **Acceptance criteria**: concrete and self-checkable
5. **Hard constraints**: what NOT to touch, forbidden operations
6. **Output format**: the exit ceremony
7. **Budget**: line/time/call caps; the agent self-aborts instead of spinning

The note's own economics: the brief takes ~5 minutes to write and "saves
45+ minutes of stall recovery." Validated 2026-04-30 across a multi-agent
session with zero stalls, versus two stall incidents before the template.

For research agents, section 5 is where the no-inference rules go.
**Every pipeline agent carries the protocol of [02](02-no-inference-protocol.md)
verbatim in its brief**, or the gate refuses the spawn. A research-flavored spawn without the brief gets a warning and proceeds.

## Guardrail 2: the watchdog (while they run)

A dedicated skill (`agent-watchdog`) monitors background work. It was
built after an agent "silently stalled for 58 min while its edits were
correct and just needed committing." Its core rule is *investigate, don't
auto-kill*: check how long idle, what it was last doing, whether partial
work exists. Correct-but-unfinished work is usually salvageable, and
respawning costs more than finishing. The probe reads file metadata only,
never full transcripts, so monitoring can't blow up the parent's context.

## Guardrail 3: verdict-as-hypothesis (coming out)

Agent reports arrive in confident prose with TL;DRs, "structure that
primes acceptance"
([sources/skepticism-before-acceptance.md](sources/skepticism-before-acceptance.md)).
The rule: no agent verdict is acted on until checked against raw signal.
Three real cases from one day (2026-05-01):

| Agent verdict | The check | Reality |
|---|---|---|
| "Dick's IP is banned" | The operator's own browser, same IP, loaded the site fine | Not an IP ban. A client-fingerprint block. Wrong fix avoided. |
| "VPS scraper fleet paused" | One database query | Five scrapes had run that day. Verdict false. |
| A stale chip-registry note about two VPS cron jobs (a tracking note, not an agent verdict) | An agent verified both jobs were firing | The note was stale; jobs were fine. **Even your own notes age.** Re-validate before acting. |

And the converse case, same session: an agent's fix merged with 11 passing
tests still wasn't *done*. Unit tests "pin code behavior; they don't
prove the surrounding system (Akamai, browser, CDN, cron, OS) accepts the change"
([sources/global-claude-rules.md](sources/global-claude-rules.md)). The
rule for such a fix is to call it "preliminary" until consecutive
production runs confirm it; whether this one was later confirmed is
**NOT VERIFIED** in the copied sources.

## Verifiers: one discipline, several profiles

Added 2026-11-29 (gate support and the scripts below, 2026-11-30). A verifier is defined once as a custom agent
([sources/verifier-agent.md](sources/verifier-agent.md)). Its tool list
is read, search and nothing else, so it cannot edit the item it checks.
That is enforced by the tool grant, not requested in the prompt. It
returns one row per claim with a status, the source page, and exact
replacement text for anything wrong. The creator is a second agent
([sources/source-reader-agent.md](sources/source-reader-agent.md)).

What "verified" means differs by domain, so the domain lives in a
separate profile that the verifier loads on demand:

| Level | What it is | When |
|---|---|---|
| Generic verifier | The discipline: never the creator, read-only, default NOT VERIFIED, one claim at a time | Always |
| Domain profile | The domain's checks. The textbook profile exists ([sources/verify-textbook-SKILL.md](sources/verify-textbook-SKILL.md)): source IDs resolve, notation matches, one move per derivation line, numbers go to a script | Per domain |
| Named source verifier | A small agent file that preloads a profile and names one folder | A source used for weeks |

A verifier does not remember a book. It knows a folder through two
files kept in that folder: an index (what is on which page) and a
known-issues list (source typos). Profiles for legal briefs
and for investing are described here as a design, not as practice: they
are **NOT VERIFIED** in use, because neither has been built or run.

The efficient shape of the sequence, with the verifier read-only:
create, verify (returning exact replacements), apply the replacements
mechanically, script check, main-thread spot-check. That is two agent
runs per item when the main thread applies the replacements; the saved workflow uses an apply agent and a re-verify agent as well when there are fixes. A saved workflow encodes the order so the verify step
cannot be skipped
([sources/create-verify-fix-workflow.js](sources/create-verify-fix-workflow.js)).
Status: new in this revision (dates are in the commit history); **NOT VERIFIED** as reliable until it has
agreed with a manual check on at least three items.

### Recipe: a verifier for a new source

1. Extract the source by machine, one file per page.
2. Index it: one agent per chapter, recording only where things are.
3. Start an empty known-issues file. Add every source error found.
4. Pick or write the domain profile (this step is the playbook's own;
   the profile file lists the others).
5. Optional: a named agent file for a source used for weeks. Archive it
   when the course or matter ends.
6. Run it on three finished items and compare with a manual check
   before trusting it.

### A thousand-page source without a thousand verifier runs

Reading every page with a model and then checking every page with
another model is the most expensive route, and the model is doing
transcription, which is where it invents. The cheaper ladder:

1. **Extract by script, not by model.** The script picks the tool by
   format and tests each page's text; a page that fails is listed for
   the next rung instead of being trusted
   ([sources/extract.py](sources/extract.py)). On the operator's machine it
   flagged 5 of 5 pages of a scanned homework file and 0 of 12 of a
   text-layer lecture deck (2026-11-29; no log of that run is kept here,
   so **NOT VERIFIED** in this repo). What is recorded is the self-test
   ([sources/selftest-2026-11-30.txt](sources/selftest-2026-11-30.txt)):
   it rejects empty, doubled-glyph, scrambled-letter, no-vowel and
   symbol-heavy pages, and accepts two cases it cannot catch by design
   (real words in the wrong order, fluent text from the wrong page).
2. **Index by agent**, one chapter each: locations only.
3. **Deep notes only for what will be used**, one segment per agent.
4. **Script check first**: every number and quoted passage on a cited
   line of a note must be found on the page it cites
   ([sources/cite_check.py](sources/cite_check.py)). It proves presence,
   not support, and its first run on a real literature note found 77
   items on their cited page and 10 on a different page (operator's run,
   2026-11-30; the note and paper are not in this repo).
5. **Verifier agent for the remainder** (a division of labour this
   playbook proposes; the agent file itself checks every claim): scans,
   tables, figures, equations, and any interpretation.

For scans with no text layer: OCR by machine, an independent model read
of the same page image, and a script that compares the two. Only pages
where they differ go to a verifier. This scan route is a design and is
**NOT VERIFIED**: OCR is not installed on the operator's machine yet.

Agents do not make this cheap. Anthropic reports multi-agent runs at
about 15 times the tokens of a chat (external page, not copied here:
<https://www.anthropic.com/engineering/multi-agent-research-system>).
What a separate agent buys is a small window with the source in full
view when the claim is written. No study was found that measures loss
per level of agent depth, so the vault's "one level deep" rule is
reasoning and is labelled as such.

## The pattern in one sentence

**Brief them like contractors, monitor them like processes, audit them
like opposing counsel's citations.** And in domains where a silent error
is unaffordable, never let one agent both write and check: create,
verify, fix, on segments small enough to finish.

## Source

- [sources/agent-spawn-brief-template.md](sources/agent-spawn-brief-template.md): the 7 sections, stall economics, 2026-04-30 validation (original: `Knowledge/agents/agent-spawn-brief-template.md`)
- [sources/research-project-CLAUDE.md](sources/research-project-CLAUDE.md): the original NO AGENTS rule the paper was built under
- [sources/ec-intermediate-README.md](sources/ec-intermediate-README.md): the create, verify, fix pipeline and its verification status (original: `Knowledge/Chinese/ec-intermediate/README.md`)
- [setup/v3/INGEST.md](setup/v3/INGEST.md) and [setup/v3/no-inference.md](setup/v3/no-inference.md): the current rails. [setup/v3/KIT.md](setup/v3/KIT.md): policy history and the strict-mode switch
- [sources/skepticism-before-acceptance.md](sources/skepticism-before-acceptance.md): reference cases incl. Dick's IP-ban and VPS-paused (original: `Knowledge/patterns/skepticism-before-acceptance.md`)
- [sources/tinytreads-pulse-excerpt.md](sources/tinytreads-pulse-excerpt.md): the stale-chip-registry "skepticism win" and the awaiting-empirical-confirmation discipline, contemporaneous
- [sources/global-claude-rules.md](sources/global-claude-rules.md): tests-necessary-not-sufficient, N-consecutive-confirmations
- [sources/verifier-agent.md](sources/verifier-agent.md), [sources/source-reader-agent.md](sources/source-reader-agent.md): the two custom agents (originals: `~/.claude/agents/`)
- [sources/verify-textbook-SKILL.md](sources/verify-textbook-SKILL.md): the textbook profile and the new-source recipe (original: `~/.claude/skills/verify-textbook/SKILL.md`)
- [sources/extract.py](sources/extract.py): the extraction script and its page check (original: `Knowledge/_meta/tools/extract.py`)
- [sources/create-verify-fix-workflow.js](sources/create-verify-fix-workflow.js): the saved workflow (original: `Knowledge/.claude/workflows/create-verify-fix.js`)
- Watchdog: [setup/v3/skills/agent-watchdog/SKILL.md](setup/v3/skills/agent-watchdog/SKILL.md) (quoted verbatim; original: `~/.claude/skills/agent-watchdog/SKILL.md`)
