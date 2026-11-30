# sources/ · curated copies of the canonical files

Every copy here exists so that citations in the playbook resolve to a real,
clickable file in this repo. Each is a verbatim copy (or marked excerpt) of
a file from the working system. The originals remain the ground truth. If a
copy and its original ever disagree, the original wins. That is the same
rule the system applies to PDFs vs markdowns.

| Copy in this repo | Original location | What it is |
|---|---|---|
| `research-project-CLAUDE.md` | `Knowledge/Research Project/CLAUDE.md` (snapshot from before 2026-11-29, kept as the historical record; the original's ban line was replaced with the rails that day) | The ground-truth rules: source hierarchy, never-infer, citation-audit and pipeline-audit prompt templates, no agents (the original rule, superseded in the kit by create, verify, fix), script-first |
| `literature-verification-protocol.md` | `Knowledge/Research Project/literature/Building Literature Reviews.md` | Literature Verification Protocol v2.5: the page-by-page, every-table-in-full method |
| `sample-literature-note-allcott-2019.md` | `Knowledge/Research Project/literature/2_allcott_2019_food_deserts.md` | A finished literature markdown: page-cited findings, no inference |
| `sample-math-reference-nested-logit.md` | `Knowledge/Research Project/literature/Math paper markdowns/REF_nested_logit_welfare_theory__SmallRosen1981_Train2009.md` | A math reference markdown: every equation with source, equation number, page; notation concordance |
| `verification-hub-README.md` | `Knowledge/Research Project/verification/README.md` | The verification hub: how every number in the paper is re-audited |
| `verification-resolutions.md` | `Knowledge/Research Project/build-story/VERIFICATION_RESOLUTIONS.md` | The twelve verification systems (R1–R12), each with when and why it was built |
| `historiography.md` | `Knowledge/Research Project/build-story/HISTORIOGRAPHY.md` | The five-era narrative of the build, from the documentary record |
| `session-index.md` | `Knowledge/Research Project/build-story/SESSION_INDEX.md` | The version-by-version timeline (v0.1→v3.2) with evidence pointers |
| `presentation-concept.md` | `Knowledge/Research Project/build-story/PRESENTATION_CONCEPT.md` | The design brief for the portfolio's flagship page (7 exhibits) |
| `skepticism-before-acceptance.md` | `Knowledge/patterns/skepticism-before-acceptance.md` | The verdict-as-hypothesis pattern, with the 2026-05-01 reference cases |
| `agent-spawn-brief-template.md` | `Knowledge/agents/agent-spawn-brief-template.md` | The 7-section brief that prevents agent stalls |
| `vault-README.md` | `Knowledge/README.md` | The vault's own README: three-layer memory, atomic-note discipline |
| `how-this-vault-works.md` | `Knowledge/_meta/how-this-vault-works.md` | Vault philosophy: the bar for entry, note shape, cross-linking |
| `alr-invocation.md` | `Knowledge/school/alr-final/INVOCATION.md` | A real exam-prep invocation block: parameters, source weighting, hard writing rules |
| `exam-prep-SKILL.md` | `~/.claude/skills/exam-prep/SKILL.md` | The exam-prep skill definition (BUILD / ANSWER modes) |
| `brain-SKILL.md` | `~/.claude/skills/brain/SKILL.md` | The brain skill definition (logbook, freshness checks, write-surface contract) |
| `global-claude-rules.md` | `~/.claude/CLAUDE.md` | The personal-layer rules: empirical-proof skepticism, reference cases |
| `ec-intermediate-README.md` | `Knowledge/Chinese/ec-intermediate/README.md` | The textbook-to-Anki pipeline: one agent per lesson, independent verify agents, fix agents, script gates, and the recorded verification status |
| `anki-bridge-SPEC-excerpt.md` | `Knowledge/Chinese/anki-bridge/SPEC.md` (lines 1–60) | **Excerpt.** The markdown-as-message-bus design |
| `tinytreads-pulse-excerpt.md` | `Knowledge/repos/tinytreads/pulse.md` (lines 1–45) | **Excerpt.** A real session snapshot with empirical validation notes |
| `staacked-pulse-excerpt.md` | `Knowledge/repos/staacked/pulse.md` (lines 1–35) | **Excerpt.** The storefront logbook with the v1.6 design trail |
| `verifier-agent.md` | `~/.claude/agents/verifier.md` | The read-only verifier agent definition |
| `source-reader-agent.md` | `~/.claude/agents/source-reader.md` | The creator agent for one source segment |
| `verify-textbook-SKILL.md` | `~/.claude/skills/verify-textbook/SKILL.md` | The textbook verification profile and the new-source recipe |
| `extract.py` | `Knowledge/_meta/tools/extract.py` | Machine extraction with a per-page sanity check |
| `compare_reads.py` | `Knowledge/_meta/tools/compare_reads.py` | Compares two independent reads of the same pages; numbers must match exactly |
| `cite_check.py` | `Knowledge/_meta/tools/cite_check.py` | Checks that every number and quotation on a cited line is on the page it cites |
| `new_project.py` | `Knowledge/_meta/tools/new_project.py` | Creates a project folder, its map row and its rule paths the same way every time |
| `selftest.py` | `Knowledge/_meta/tools/selftest.py` | Feeds every checker known-good and planted-bad inputs |
| `selftest-2026-11-30.txt` | output of `selftest.py`, run 2026-11-30 | The recorded result: 34 checks, 34 passed |
| `create-verify-fix-workflow.js` | `Knowledge/.claude/workflows/create-verify-fix.js` | The saved create, verify, apply, re-verify workflow |

Privacy note: personal workspaces (job applications, third-party documents)
are deliberately **not** copied here.
