# Role catalog

Built from safety scans on 2026-11-30. Pointers, not copies. **Rule:** install one skill folder at its pinned commit, never a whole plugin, and never a bundled connector unless the person asks for that service by name. Every install is recorded with `skills_status.py record`.

## Any student

| Offered | What it does | Needs |
|---|---|---|
| `learn-by-worked-examples` | Step-by-step blocks: full worked example first, then the learner's turn. | sources that have been through ingest.py, where the skill says so |
| `learn-by-questions` | Question-led tutor with saved progress (adapted from Jane Street's socratic-tutor, MIT). | sources that have been through ingest.py, where the skill says so |
| `recall-drills` | Spaced recall from the exact items in the person's own ingested sources. | sources that have been through ingest.py, where the skill says so |
| `verify-textbook` | What 'verified' means for textbook and lecture material; used with the verifier agent. | sources that have been through ingest.py, where the skill says so |

## Law student

**anthropics/claude-for-legal:law-student** at `4a6c651889` (Apache-2.0). Scan verdict: REVIEW; flags {'HIGH': 3, 'MEDIUM': 12, 'LOW': 13, 'INFO': 2}. Install single skills, not the plugin: the plugin bundles four remote connectors (Slack, Google Drive, CourtListener, Descrybe) and a plugin-wide instruction file that lets rules from the model's memory into output with no marker. Use these skills only on pasted or ingested sources; anything a skill tags as from model knowledge, or leaves untagged without a source in front of it, is NOT VERIFIED. Full report: `_meta/monthly-review/2026-11-scan/roles/legal-law-student.md`.

| Offered | What it does | Needs |
|---|---|---|
| `socratic-drill` | Asks hypos, pushes back, never states the rule; on a contradiction quotes the student's own notes back. | Nothing; student's own notes on disk improve it |
| `case-brief` | Gives a brief template, makes the student fill it, and extracts the court's own words from pasted case text. | Case text pasted for sourced output; nothing else |

| Optional, with the caution stated | Why only partial |
|---|---|
| `outline-builder` | partial — gap markers and source-extract mode fit, but unmarked 'confident' model rules are allowed (line 57), no page-level source cue, no handwritten-note handling |
| `flashcards` | partial — per-card Source field fits, but from-knowledge cards are tagged only when the model doubts itself |
| `exam-forecast` | partial — useful for finals and grounded in uploaded exams, but the template injects unsourced multipliers and percentage bands |
| `irac-practice` | partial — structure grading is useful; rule-accuracy grading is against model memory, not a source |
| `cold-call-prep` | partial — works, but aimed at in-class cold calls rather than finals |
| `study-plan` | partial — has a finals option but is bar-centred, and its phase splits and frequency claims are unsourced |
| `legal-writing` | partial — sound guardrails, but writing feedback is outside the finals workflow and carries honour-code risk on graded work |
| `session` | partial — only the flashcards route helps for finals; the default route is bar questions |
| `cold-start-interview` | partial — required by the other skills, but asks irrelevant company questions, writes a cross-plugin file, and lists materials rather than importing notes |
| `customize` | partial — housekeeping only; exposes the no-rewrite guardrail as a setting |

Not offered: `bar-prep-questions`.

## Investor-facing work: decks and financial documents

**anthropics/financial-services:plugins/vertical-plugins/financial-analysis** at `3e32c2287d` (Apache-2.0). Scan verdict: REVIEW; flags {'HIGH': 2, 'MEDIUM': 16, 'LOW': 9, 'INFO': 8}. Install single skills, not the plugin: the plugin bundles 12 remote data connectors, most needing paid subscriptions. Numbers must come from the user's own files; default ranges and tolerances written into the skills are not sources. Full report: `_meta/monthly-review/2026-11-scan/roles/finance-financial-analysis.md`.

**anthropics/financial-services:plugins/vertical-plugins/investment-banking** at `3e32c2287d` (Apache-2.0). Scan verdict: TEXT ONLY; flags {'INFO': 8, 'HIGH': 5, 'MEDIUM': 13, 'LOW': 12}. Nothing runs on install, but several skills push density and rounding over sourcing (for example a rule to round a market share of 21.4% to 20%). Offered: only the skills that require a source for each number. Full report: `_meta/monthly-review/2026-11-scan/roles/finance-investment-banking.md`.

**anthropics/financial-services:plugins/vertical-plugins/equity-research** at `3e32c2287d` (Apache-2.0). Scan verdict: REVIEW; flags {'INFO': 6, 'MEDIUM': 8, 'LOW': 7}. No hooks or connectors. Several skills produce ratings, price targets and trade ideas, which are out of scope; offered: the two that are user-fed and require sourcing. Full report: `_meta/monthly-review/2026-11-scan/roles/finance-equity-research.md`.

| Offered | What it does | Needs |
|---|---|---|
| `audit-xls` | Read-and-report audit of a spreadsheet: formula errors, hardcodes, balance-sheet and cash tie-outs, model-type bug list, severity-ranked findings tabl | An Excel file. Nothing else. |
| `clean-data-xls` | Finds and fixes messy tabular data (whitespace, casing, numbers stored as text, dates, duplicates), preferring helper-column formulas over overwrites. | An Excel file; openpyxl or the Excel add-in. |
| `deck-refresh` | Swaps old numbers for new across an existing deck, finds format variants, flags derived numbers, and requires approval of the full change list before  | A .pptx and an old-to-new value mapping from the user; an ask-user tool (availability NOT  |
| `datapack-builder` | Extracts financials from a CIM or filings into a standard 8-tab Excel workbook with documented adjustments and scenario cases. | Source documents (CIM, filings); a separate xlsx skill; optional web search or data connec |
| `teaser` | Drafts an anonymous one-page company summary for prospective buyers, with an anonymisation checklist. | Company facts and financials from the user; Word/PDF output tooling. No connectors. |
| `sector-overview` | Sector landscape report: market size, structure, trends, competitor table, valuation context. | Web search; market-size and multiples data (often paid); Word/PowerPoint/Excel for output |
| `thesis-tracker` | Maintains thesis pillars, a dated update log, a scorecard and catalysts for each name. | Nothing (user supplies data points) |

| Optional, with the caution stated | Why only partial |
|---|---|
| `ib-check-deck` | partial - right job and read-only, but the script's 5% tolerance and majority-vote logic mean a clean result proves little, and one style rule misattributes opinion to ma |
| `comps-analysis` | partial - strong on a source comment per input and step-by-step confirmation; weak on allowing commented assumptions as inputs, unsourced example company figures, and no  |
| `dcf-model` | partial - good checkpoints and comment rule, but many unsourced default ranges, a non-standard-looking WACC weighting and web-sourced inputs. Every assumption needs a tra |
| `3-statement-model` | partial - checks and confirm-each-statement flow are useful, but SBC-in-retained-earnings and the uncited NOL 80% rule need qualified review before use. |
| `competitive-analysis` | partial - requires a citation on every number and outline approval, but the citation format has no page, and it ships example figures and scenario probabilities with no b |
| `ppt-template-creator` | partial - useful once if the reader has a house template; creates and packages files, no figures involved. |
| `pitch-deck` | partial - closest to the reader's job and has 'do not fabricate' and 'validate against sources' rules, but its rounding and consensus rules (21.4% -> 20%, outlier-dropped |
| `strip-profile` | partial - good layout discipline and approval stops, but its top instruction is to maximise figures and 'add more' when sparse with no per-number source rule; usable only |
| `cim-builder` | partial - useful outline and vocabulary for a non-banker, but no citation rule, an industry section that invites unsourced market sizes, and an instruction to make the na |
| `earnings-analysis` | partial - strongest citation rules in the folder and matches earnings notes, but much heavier than an investor-update note, mandates rating/price target, and templates na |
| `earnings-preview` | partial - useful frame, but scenario and whisper numbers are unsourced by design |
| `model-update` | partial - the estimate-vs-actual table is useful; rating and price target steps are out of scope for investor updates |
| `catalyst-calendar` | partial - useful for planning updates; dates must be checked against IR pages (skill says so, line 79); positioning columns not relevant |

Not offered: `lbo-model`, `pptx-author`, `xlsx-author`, `skill-creator`, `process-letter`, `buyer-list`, `merger-model`, `deal-tracker`, `initiating-coverage`, `morning-note`, `idea-generation`.

## Executive assistant and operations

**anthropics/knowledge-work-plugins:productivity** at `5e504ae114` (Apache-2.0). Scan verdict: REVIEW; flags {'MEDIUM': 8, 'LOW': 9, 'INFO': 4}. The plugin bundles seven project-tracker and chat connectors, and its memory skill writes into CLAUDE.md, which conflicts with this kit's own memory rules. Offered: task list only. Full report: `_meta/monthly-review/2026-11-scan/roles/work-productivity.md`.

**anthropics/knowledge-work-plugins:operations** at `5e504ae114` (Apache-2.0). Scan verdict: REVIEW; flags {'MEDIUM': 11, 'LOW': 12, 'INFO': 1}. The plugin bundles six connectors; some skills have a publish-to-wiki step. Offered skills work from what the user supplies. Full report: `_meta/monthly-review/2026-11-scan/roles/work-operations.md`.

| Offered | What it does | Needs |
|---|---|---|
| `task-management` | Keeps a TASKS.md with Active / Waiting On / Someday / Done sections and rules for adding, completing and extracting tasks. | Nothing. It also copies the optional dashboard.html into the working folder on first use ( |
| `status-report` | Template for a leadership status report: summary, RAG status, KPI table, risks, decisions needed, next priorities. | Nothing. Optional: project tracker, chat, calendar connectors. |
| `process-doc` | Template for an SOP: purpose, scope, RACI, flow, detailed steps, exceptions, metrics. | Nothing. Optional: knowledge base, project tracker. |
| `runbook` | Template for a step-by-step runbook with prerequisites, expected results, failure actions, verification, rollback and escalation. | Nothing. Optional: knowledge base, ITSM. |

| Optional, with the caution stated | Why only partial |
|---|---|
| `memory-management` | Partial - matches 'memory of ongoing work', but writes to CLAUDE.md (:75), has no source or date fields, and is designed to restate remembered figures unchecked (:18-19,  |
| `start` | Partial - the interactive decode of an existing task list (:61-81) is useful and safe; the comprehensive scan and CLAUDE.md creation conflict with the reader's source-mat |
| `update` | Good for default mode as a daily update routine - confirmation-gated (:164) and quotes the originating message for suggested tasks (:125-127). Partial for --comprehensive |
| `change-request` | partial - useful only if the reader files change records; has the most write-to-outside-system lines. |
| `risk-assessment` | partial - small harmless reference that status-report points to; ratings are judgement, not sourced. |
| `process-optimization` | partial - adjacent to process docs; 'estimated impact' figures would be unsourced. |
| `capacity-plan` | partial - not the reader's core task; hard-coded utilisation benchmarks have no source. |

Not offered: `vendor-review`, `compliance-tracking`.

## Research and data analysis

**anthropics/knowledge-work-plugins:data** at `5e504ae114` (Apache-2.0). Scan verdict: REVIEW; flags {'MEDIUM': 3, 'LOW': 17, 'INFO': 1}. Mostly instructions. Charts need local Python with pandas and matplotlib. The dashboard skill invents sample data and is not offered. Full report: `_meta/monthly-review/2026-11-scan/roles/work-data.md`.

| Offered | What it does | Needs |
|---|---|---|
| `explore-data` | Profiles a table or file: nulls, cardinality, distributions, quality flags, suggested follow-up analyses. | Nothing; a CSV, Excel, Parquet or JSON file is enough. |
| `create-viz` | Writes Python chart code (matplotlib, seaborn, plotly), picks a chart type and saves a PNG. | Local Python with pandas, matplotlib, seaborn; plotly optional. |
| `validate-data` | QA checklist for an analysis (methodology, calculations, pitfalls, charts) ending in a 3-level share verdict. | Nothing. |
| `data-visualization` | Background reference: chart selection, matplotlib/seaborn/plotly code patterns, design and accessibility rules. | Python plotting libraries to run the examples. |

| Optional, with the caution stated | Why only partial |
|---|---|
| `analyze` | partial - sensible workflow but business-stakeholder framing and its validation is self-checking, not independent |
| `write-query` | partial - only useful if the course or project uses SQL (DuckDB and SQLite are listed) |
| `sql-queries` | partial - reference only; relevant only if SQL is used |
| `statistical-analysis` | partial - useful cautions but introductory, business-framed, loosely worded on p-values, and no regression or econometrics |

Not offered: `build-dashboard`, `data-context-extractor`.

## AI and robotics

No collection passes the reputation bar (the most-starred robotics skill found had 253 stars on 2026-11-29). The kit offers ingestion, the learning skills and source_check.py for papers, and nothing role-specific.
