export const meta = {
  name: 'create-verify-fix',
  description: 'One item per agent: source-reader creates, verifier checks, exact replacements applied, changed rows re-verified',
  whenToUse: 'Batch runs of cited or source-derived work: a chapter of segments, a set of notes, a day of study blocks. Pass mode "verify-only" to check existing items without changing any file.',
  phases: [
    { title: 'Create', detail: 'source-reader, one segment each' },
    { title: 'Verify', detail: 'verifier, read-only, one item each' },
    { title: 'Apply', detail: 'exact replacements only' },
    { title: 'Re-verify', detail: 'verifier rechecks changed rows' },
  ],
}

// args = {
//   mode: 'full' | 'verify-only',          default 'full'
//   purpose: 'what the notes are for',
//   profile: 'verify-textbook' | null,     domain profile skill for the verifier
//   folder: 'path holding index.md / known-issues.md' | null,
//   items: [{ id, source, pages, output }] source = file, pages = '12-30' or section id,
//                                          output = note path (existing item in verify-only)
// }
const a = args || {}
const items = Array.isArray(a.items) ? a.items : []
if (!items.length) {
  return { error: 'No items. Pass args.items = [{id, source, pages, output}, ...]' }
}
const mode = a.mode === 'verify-only' ? 'verify-only' : 'full'
const purpose = a.purpose || 'not stated'
const profileLine = a.profile
  ? `Use the ${a.profile} skill as the domain profile for this check.`
  : 'No domain profile was given; apply the general checks.'
const folderLine = a.folder
  ? `Folder files to read first if they exist: ${a.folder}/index.md and ${a.folder}/known-issues.md (or the index/ subfolder).`
  : ''

const ROWS = {
  type: 'object',
  properties: {
    rows: {
      type: 'array',
      items: {
        type: 'object',
        properties: {
          n: { type: 'number' },
          location: { type: 'string' },
          claim: { type: 'string' },
          status: { type: 'string', enum: ['VERIFIED', 'PARTIAL', 'NOT VERIFIED', 'INTERPRETATION', 'NEEDS SCRIPT', 'SOURCE TYPO'] },
          evidence: { type: 'string' },
          old_text: { type: 'string' },
          new_text: { type: 'string' },
        },
        required: ['n', 'location', 'claim', 'status', 'evidence'],
      },
    },
    pages_opened: { type: 'string' },
    could_not_check: { type: 'string' },
  },
  required: ['rows', 'pages_opened', 'could_not_check'],
}

const scope = it => `Single segment only. Segment id: ${it.id}. Source: ${it.source}. Pages or section: ${it.pages}.`

const createPrompt = it =>
  `${scope(it)}\nPurpose: ${purpose}.\nWrite the page-cited note to: ${it.output}\n` +
  `No-inference rules apply: anything not visible on the page is NOT VERIFIED. An independent verifier will check every line against the source.`

const verifyPrompt = (it, only) =>
  `Verify one item against its source. ${scope(it)}\nItem under review: ${it.output}\n${profileLine}\n${folderLine}\n` +
  (only ? `Recheck ONLY these rows, which were just changed: ${only}\n` : '') +
  `No-inference rules apply: default NOT VERIFIED; one claim at a time; you are not the creator and you do not edit. ` +
  `For anything wrong, give old_text and new_text exactly as they should be replaced.`

const count = rows => rows.reduce((m, r) => { m[r.status] = (m[r.status] || 0) + 1; return m }, {})

const results = await pipeline(
  items,
  // Stage 1: create (skipped in verify-only)
  async it => {
    if (mode === 'verify-only') return { created: false }
    const report = await agent(createPrompt(it), { label: `create:${it.id}`, phase: 'Create', agentType: 'source-reader' })
    return { created: true, createReport: report }
  },
  // Stage 2: verify
  async (prev, it) => {
    const v = await agent(verifyPrompt(it), { label: `verify:${it.id}`, phase: 'Verify', agentType: 'verifier', schema: ROWS })
    if (!v) throw new Error('verifier returned nothing')
    return { ...prev, first: v }
  },
  // Stage 3: apply exact replacements, then re-verify the changed rows
  async (prev, it) => {
    const fixes = prev.first.rows.filter(r => r.old_text && r.new_text && r.status !== 'VERIFIED')
    if (mode === 'verify-only' || !fixes.length) return { ...prev, applied: 0, second: null }
    const list = fixes.map(r => `Row ${r.n}:\nOLD: ${r.old_text}\nNEW: ${r.new_text}`).join('\n\n')
    const applyReport = await agent(
      `Mechanical edit only. In the file ${it.output}, apply each replacement below exactly: find the OLD text and replace it with the NEW text. ` +
      `Change nothing else. Do not reword, reformat or "improve" anything. If an OLD text is not found exactly once, do not apply that row and report it.\n\n${list}\n\n` +
      `Reply with the rows applied and the rows not applied.`,
      { label: `apply:${it.id}`, phase: 'Apply', effort: 'low' })
    const second = await agent(verifyPrompt(it, fixes.map(r => r.n).join(', ')),
      { label: `reverify:${it.id}`, phase: 'Re-verify', agentType: 'verifier', schema: ROWS })
    return { ...prev, applied: fixes.length, applyReport, second }
  },
)

const ledger = results.map((r, i) => {
  const it = items[i]
  if (!r) return { id: it.id, output: it.output, state: 'FAILED: a stage threw; rerun this item' }
  const open = (r.second ? r.second.rows : r.first.rows).filter(x => x.status !== 'VERIFIED')
  return {
    id: it.id,
    output: it.output,
    first_pass: count(r.first.rows),
    replacements_applied: r.applied,
    second_pass: r.second ? count(r.second.rows) : null,
    open_rows: open,
    pages_opened: r.first.pages_opened,
    could_not_check: r.first.could_not_check,
    state: open.length ? 'OPEN: not every row is VERIFIED' : 'ALL ROWS VERIFIED: main thread still spot-checks before sign-off',
  }
})
log(`${ledger.filter(l => String(l.state).startsWith('ALL')).length} of ${items.length} items fully verified`)
return { mode, ledger, note: 'NEEDS SCRIPT rows must be computed by a script the main thread runs. Agent verdicts are hypotheses until the spot-check.' }
