# What needs to be installed

Run `python3 setup.py check --profile <your profile>` to see which of these your answers need. Install only those.

| Program | What it enables | Without it | Install (macOS) | Password? |
|---|---|---|---|---|
| Claude Code | The assistant itself | Nothing works | https://code.claude.com/docs/en/setup | No |
| python3 | Every script in the kit | Nothing works | Comes with the Xcode command-line tools: `xcode-select --install` | The installer window may ask for your Mac password, to write to system folders |
| Homebrew | Installs the programs below | Install each by hand | https://brew.sh | Yes, once: it creates `/opt/homebrew` |
| poppler | Reads PDF text and makes page images | No PDFs can be read in | `brew install poppler` | No |
| tesseract | Finds headings on scanned pages | Scans are split into fixed 8-page sections instead of real ones. They are still read twice by Claude | `brew install tesseract` | No |
| pandoc | Reads Word and similar files | Save those files as PDF first | `brew install pandoc` | No |
| gh | Nothing by default. Catalog skills are fetched from public GitHub with no account | Only matters if GitHub refuses an anonymous read (about 60 an hour per network); then `gh` is used instead | `brew install gh`, then `gh auth login` | No Mac password; it opens a browser to sign in to GitHub |
| git | Version history for your vault | No history; everything else works | Comes with the Xcode command-line tools | No |

If you are Claude helping with this: say what each program is for before installing it, install only what `setup.py check` marks MISSING, and stop and tell the person when a step needs their password. Do not type passwords.

Optional: `source_check.py` looks up how widely cited a paper is, using the free OpenAlex index. It asks for a contact email in the environment variable `OPENALEX_MAILTO`. Set it yourself if you use that script; the kit never stores it.
