# Start here

For the person setting up, and for their Claude. If you are Claude: read this file, then `PREREQUISITES.md`, then walk the person through the four steps below. Run the commands yourself where you can; do not improvise folders or rules by hand, because the scripts build them the same way every time.

## What this kit does

It builds a folder (a "vault") in which Claude Code reads your sources carefully and says what it has not read.

- Every source that will be quoted or cited is read twice by two separate agents, and a script compares the reads.
- A script checks that each quoted passage and number is on the page it is cited to.
- What a script cannot check (whether a passage supports a claim) goes to a separate read-only checker.
- Very little is loaded into every session: one short map, and one line per skill and agent.

## The four steps

| Step | Do this | What happens |
|---|---|---|
| 1 | Open `wizard.html` in a browser | Six short questions. It saves `vault-profile.json`. Nothing is sent anywhere. |
| 2 | `python3 setup.py check --profile ~/Downloads/vault-profile.json` | Lists the programs your answers need and which are missing. |
| 3 | `python3 setup.py build ~/Documents/MyVault --profile ~/Downloads/vault-profile.json` | Builds the vault. Add `--dry-run` first to see the plan without writing anything. |
| 4 | `python3 setup.py inventory --profile ~/Downloads/vault-profile.json` | Shows what Claude already loads on this machine and what you could switch off. It changes nothing. |

Then open the vault: `cd ~/Documents/MyVault && claude`.

## What is in a built vault

| Path | What it is |
|---|---|
| `CLAUDE.md` | The map Claude reads at the start of every session: where things are, which script answers which question. |
| `.claude/rules/` | Five short rules. Each loads only when Claude works in a folder it applies to. |
| `.claude/agents/` | `source-reader` writes notes from one section of a source. `verifier` checks one item against its source and cannot edit. |
| `.claude/skills/` | Only what you chose in the wizard. |
| `.claude/settings.json` | Two hooks: long requests are restated before work starts; a blocked web page is retried in your browser. |
| `_meta/tools/` | The scripts. `CLAUDE.md` has the table of which to use when. |
| `_meta/kit/catalog.md` | The optional skills that were reviewed, with the version each is pinned to. |

## Common tasks

| You want to | Do this |
|---|---|
| Add a class or project | `python3 _meta/tools/new_project.py "Name" --type course` (types: course, research, writing, build, personal). It adds the folder, the map row and the rule entry. |
| Read a source in | Put the file in the project's `sources/` folder and ask Claude to pull it in. Claude runs `ingest.py`: map, outline, select, two reads. |
| Check a note | Ask Claude to check it. `cite_check.py` refuses a source that has not had both reads. |
| Add a skill later | `python3 <kit>/install_skill.py <name> --to .claude/skills` (one folder, at its reviewed version). |
| See what is installed | `python3 _meta/tools/skills_status.py` |

## Limits you should know

- Tested with Fable and Opus as the main session; the reader agents run on Sonnet. With Sonnet as the main session, second reads were skipped in testing on the law path.
- Agents run one level deep and at most 10 at a time. A long source uses many agent runs: `ingest.py outline` shows the count before anything is read, and you choose the sections.
- Scripts prove that text is on a page. They do not prove it means what a note says.
- macOS is what this was built and tested on.

The earlier installer is kept in `v3/` because the playbook chapters cite it. It is not used by anything above.
