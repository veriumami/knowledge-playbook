# VERIFICATION · this repo audited by its own standard

This playbook argues for a no-inference discipline
([02-no-inference-protocol](02-no-inference-protocol.md)). It would be
self-defeating not to apply that discipline to itself. This is the ledger.

Audited 2026-07-10, re-run 2026-11-18 (after the kit 3.2 agent-policy change) and 2026-11-30 (counts below are from that run) by a script that walks the repo and checks that every
internal link, every GitHub citation (here and on the portfolio site), and
every `sources/` manifest entry resolves to a real file. A manual
spot-check then compared the specific figures quoted in the docs against
the source copies. No hand-typed pass marks; the link results are derived
from the tree.

## Second audit, 2026-11-30: claims, not only links

The link audit below proves that a citation points at a file. It does not prove the
file says what the chapter claims. On 2026-11-30 each chapter (01 to 10) was checked
claim by claim by a read-only verifier agent, one agent per chapter, against the files
it cites.

| Pass | Claims | Verified | Partial | Interpretation or labelled | Not verified |
|---|---:|---:|---:|---:|---:|
| First | 378 | 172 | 93 | 79 | 34 |
| After corrections | 430 | 260 | 20 | 142 | 8 |
| Third pass | 374 | 254 | 3 | 112 | 5 |

What the first pass found: quotations that were close but not verbatim, citations
pointing at the wrong source file, counts and dates with no file behind them. One
copied source excerpt was also trimmed of a detail that should not have been copied. 100
exact corrections were applied after their quoted evidence was matched to the source
files by script and by hand. The 20 partials and 8 unverified items from the second
pass were corrected or labelled, and a third pass was run the same day. It left 3
partials and 5 unverified items; ten further exact corrections were applied for those.
A fourth pass has not been run, so 8 rows are "corrected after the last check" rather
than re-verified. Claim counts differ between passes because each verifier splits a
chapter into claims in its own way. The verifier's verdicts are
themselves model output: two of its findings were spot-checked by hand on an earlier
trial and held, and every quotation it offered as evidence in the first pass was
searched for in the source files.

Also new: `sources/selftest.py` feeds each checking script known-good and planted-bad
input (34 checks; recorded output in `sources/selftest-2026-11-30.txt`).

## Link + citation resolution

| Check | Verified | Mismatch |
|---|---:|---:|
| Internal markdown links (relative paths, incl. `sources/`) | 180 | 0 |
| `sources/README.md` manifest entries exist | 31 | 0 |
| GitHub blob citations on the portfolio site HTML | 15 | 0 |
| **Total** | **226** | **0** |

Every "source →" link on the site and every cross-link in the docs points
at a file that exists in this repo. The portfolio site now spans eight pages
(home, method, playbook, projects hub, three project detail pages, and the
graph), all re-audited on 2026-07-10.

## Figure spot-checks (quoted claim → present in source copy)

| Claim in the playbook | Source file | Status |
|---|---|---|
| β_d moved from −0.20 to −3.29 | `sources/historiography.md` (Era IV) | VERIFIED |
| High-need retailer density 5.86 vs 2.86 | `sources/historiography.md` (Era II) | VERIFIED |
| DiD artifact corrected −22 → +3 | `sources/historiography.md` | VERIFIED |
| Borough-equity median 29,756 | `sources/verification-hub-README.md` | VERIFIED |
| Stale paper figure 50,915 (flagged MISMATCH by the auditor) | `sources/verification-hub-README.md` | VERIFIED |
| Brand-FK backfill 7,111 / 7,111 | `sources/tinytreads-pulse-excerpt.md` | VERIFIED |
| 2,838 variant weights enforced | `sources/staacked-pulse-excerpt.md` | VERIFIED |
| 64-zip × 3-platform delivery sweep | `sources/presentation-concept.md` | VERIFIED |
| Ground-truth hierarchy quoted verbatim | `sources/research-project-CLAUDE.md` | VERIFIED |
| "Output EVERY table in full" rule quoted | `sources/literature-verification-protocol.md` | VERIFIED |

## Claims deliberately marked NOT VERIFIED / attributed in the docs

Per the standard, claims that rest on the operator's account rather than a
contemporaneous file are labelled where they appear, not silently asserted:

- The **sourcing strategy** ("foundational / most-cited over top-of-feed")
  is visible in the outcome but was not written as a rule at the time. It
  is labelled NOT VERIFIED as a contemporaneous document in
  [04-adversarial-claude](04-adversarial-claude.md).
- The **specific Fable/Opus-per-task pairing** with Claude-in-Chrome is
  operator account. The delivery-sweep instance is file-documented; the
  general pairing is not. Labelled in [08-variations](08-variations.md).
- The **law starter kit** ([09-build-your-own](09-build-your-own.md)) is
  authored guidance built from the cited patterns. It is an application,
  not a documented prior practice, and says so.
- The court-sanctions reference for AI-fabricated citations in
  [02](02-no-inference-protocol.md) points to widely reported events but
  names no specific case; verify before citing one.

## Note on the "ultrareview" this replaces

`/code-review ultra` reviews a git branch or PR diff and is user-triggered.
It does not apply to a fresh documentation repo with no diff to review, and
cannot be launched by the assistant. This ledger is the substitute: the
package audited against the same rules it documents.

Result: **0 unresolved links, 0 figure mismatches.** The remaining
uncertainties are labelled in place, which is the honest state, not a clean
one.
