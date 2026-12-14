import { expect, mock, test } from 'claude-code/testing'

// band.py's own rules are held in tests/test_band.py, under the repository's
// suite. These hold the module to drawing what band.py prints, to asking it
// about this session's transcript, and to handing the turn on as it came.

const PLUGIN = 'claim-ledger-band'
const TRANSCRIPT = '/home/u/.claude/projects/p/session.jsonl'
const SURFACES = ['terminal', 'desktop'] as const

const BAND = {
  plugin: PLUGIN,
  component: 'AbovePrompt',
  props: {
    hasSurvey: false,
    isCollapsed: false,
    isWorking: false,
    maxRows: 10,
    bodyColumns: 100,
    scroll: { offset: 0, bodyRows: 10 },
    view: {},
  },
} as const

const PANE = {
  plugin: PLUGIN,
  component: 'Pane',
  requestId: 'claim-ledger',
  props: {
    title: 'claim-ledger',
    isFocused: false,
    bodyColumns: 80,
    placement: 'dock',
    scroll: { offset: 0, bodyRows: 30 },
    view: {},
  },
} as const

const TURN = {
  answer: 'Done: the parser is fixed and the tests pass.',
  durationMs: 1200,
  isAborted: false,
  turnId: 't1',
  reason: 'answer',
} as const

const EXPANDED = [
  'claim-ledger',
  '',
  'STALE',
  '  "the tests pass"',
  '  make verify ok at 2026-11-21T10:00:00.000Z; src/a.py was modified after it ran',
  '',
  '1 verified, 2 unchecked · 1 check seen',
].join('\n')

const STALE = {
  band: 'claim-ledger · STALE 1 · 1 verified, 2 unchecked · 1 check seen',
  level: 'warn',
  appendix: EXPANDED,
}

const MISSING = { band: 'claim-ledger · UNKNOWN · no appendix for this turn', level: 'error', appendix: null }

type Ran = { exitCode: number; stdout: string; stderr: string; isStdoutTruncated?: boolean }
type Reply = Ran | { band: string; level: string; appendix: string | null }

// Stands for the engine: the session's transcript, band.py answering with
// `answers` in turn (the last one again once they run out), and the turn's own
// result. Its hooks go in before the test's first call on `$`, as the kit
// asks; `answer` changes what band.py prints after that. `runs` holds every
// argv band.py was run with.
function engine(on: Parameters<typeof mock.clock>[0], ...first: Reply[]) {
  const runs: (readonly string[])[] = []
  let answers = first
  let since = 0
  on('session.info', () => ({ value: { transcriptPath: TRANSCRIPT } }))
  on('process.run', (_, e) => {
    runs.push(e.argv)
    since += 1
    const answer = answers[Math.min(since, answers.length) - 1]
    const ran = answer && 'exitCode' in answer
      ? answer
      : { exitCode: 0, stdout: JSON.stringify(answer ?? {}), stderr: '' }
    return { value: { isStdoutTruncated: false, isStderrTruncated: false, ...ran } }
  })
  on('turn.complete', (_, e) => ({ text: e.answer }))
  return {
    runs,
    answer: (...next: Reply[]) => {
      answers = next
      since = 0
    },
  }
}

test('an answered turn shows band.py\'s line, and the turn goes on as it came', async ($, on) => {
  engine(on, STALE)

  const result = await $.turn.complete(TURN)
  expect(result.text).toBe(TURN.answer)
  expect((result.by ?? []).includes(PLUGIN)).toBe(false)

  for (const surface of SURFACES) {
    const ui = await $.ui.mount({ ...BAND, surface })
    const line = await ui.find({ type: 'Text', text: /STALE 1/ })
    expect(line?.text).toBe(`${STALE.band} `)
    expect(line?.props.color).toBe('warning')
    expect((await ui.find({ type: 'Button', key: 'open' }))?.props.label).toBe('Open')
    await ui.unmount()
  }
})

test('band.py is asked about this session\'s transcript and why the turn ended', async ($, on) => {
  const { runs } = engine(on, STALE)

  await $.turn.complete({ ...TURN, reason: 'aborted', isAborted: true })

  expect(runs.length).toBe(1)
  const [python, isolated, script, transcript, reason] = runs[0] ?? []
  expect([python, isolated, transcript, reason]).toEqual(['python3', '-I', TRANSCRIPT, 'aborted'])
  expect(script?.endsWith('/band.py')).toBe(true)
})

test('a subagent\'s turn is not read, and the band stays as it was', async ($, on) => {
  const { runs } = engine(on, STALE)

  await $.turn.complete({ ...TURN, agentId: 'a1' })

  expect(runs.length).toBe(0)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  expect(await ui.find({ type: 'Text', text: /claim-ledger/ })).toBeUndefined()
  await ui.unmount()
})

test('an answered turn with no appendix is looked at once more, then said as an error', async ($, on) => {
  const clock = mock.clock(on)
  const { runs } = engine(on, MISSING)

  const done = $.turn.complete(TURN)
  await clock.settle()
  expect(runs.length).toBe(1)
  await clock.advance(1_000)
  await done
  expect(runs.length).toBe(2)

  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const line = await ui.find({ type: 'Text', text: /no appendix/ })
  expect(line?.text).toBe(`${MISSING.band} `)
  expect(line?.props.color).toBe('error')
  await ui.unmount()
})

test('an appendix found on the second look is the one shown', async ($, on) => {
  const clock = mock.clock(on)
  const { runs } = engine(on, MISSING, STALE)

  const done = $.turn.complete(TURN)
  await clock.advance(1_000)
  await done

  expect(runs.length).toBe(2)
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  expect((await ui.find({ type: 'Text', text: /STALE 1/ }))?.text).toBe(`${STALE.band} `)
  await ui.unmount()
})

test('a band.py that fails, or prints what it never prints, is said as an error', async ($, on) => {
  const clock = mock.clock(on)
  const failures: [Ran, RegExp][] = [
    [{ exitCode: 0, stdout: JSON.stringify(STALE), stderr: '', isStdoutTruncated: true },
      /could not read this turn: .*truncated/],
    [{ exitCode: 1, stdout: '', stderr: 'Traceback (most recent call last):\nPermissionError: [Errno 13] no' },
      /could not read this turn: PermissionError: \[Errno 13\] no $/],
    [{ exitCode: 0, stdout: 'not json', stderr: '' }, /could not read this turn: /],
    [{ exitCode: 0, stdout: '{"band": "claim-ledger · fine", "level": "great"}', stderr: '' },
      /could not read this turn: band\.py printed something it never prints $/],
  ]
  const band = engine(on)
  for (const [ran, said] of failures) {
    band.answer(ran)
    const done = $.turn.complete(TURN)
    await clock.advance(1_000)
    await done

    const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
    const line = await ui.find({ type: 'Text', text: /could not read/ })
    expect(line?.text).toMatch(said)
    expect(line?.props.color).toBe('error')
    await ui.unmount()
  }
})

test('the band yields to a survey, and dims while a turn runs', async ($, on) => {
  engine(on, STALE)
  await $.turn.complete(TURN)

  const survey = await $.ui.mount({ ...BAND, props: { ...BAND.props, hasSurvey: true }, surface: 'desktop' })
  expect(await survey.find({ type: 'Text', text: /STALE/ })).toBeUndefined()
  await survey.unmount()

  const working = await $.ui.mount({ ...BAND, props: { ...BAND.props, isWorking: true }, surface: 'desktop' })
  expect((await working.find({ type: 'Text', text: /STALE/ }))?.props.dimColor).toBe(true)
  await working.unmount()
})

test('the band\'s button opens the pane, which shows the appendix line by line', async ($, on) => {
  engine(on, STALE)
  const opened: unknown[] = []
  on('ui.open', (_, e) => {
    opened.push(e)
    return { value: { isPlaced: true } }
  })
  await $.turn.complete(TURN)

  const band = await $.ui.mount({ ...BAND, surface: 'desktop' })
  await band.press({ key: 'open' })
  expect(opened).toEqual([{ id: 'claim-ledger', title: 'claim-ledger' }])
  await band.unmount()

  for (const surface of SURFACES) {
    const pane = await $.ui.mount({ ...PANE, surface })
    const texts = (await pane.findAll({ type: 'Text' })).map(t => t.text)
    expect(texts).toEqual([STALE.band, ' ', ...EXPANDED.split('\n').map(l => (l === '' ? ' ' : l))])
    await pane.unmount()
  }
})

test('a one-line appendix is shown once in the pane, and before any turn it says so', async ($, on) => {
  const line = 'claim-ledger · 2 verified, 0 unchecked · 1 check seen · nothing unreported'
  engine(on, { band: line, level: 'quiet', appendix: line })

  const before = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect((await before.find({ type: 'Text' }))?.text).toBe('No turn has ended in this session yet.')
  await before.unmount()

  await $.turn.complete(TURN)

  const pane = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect((await pane.findAll({ type: 'Text' })).map(t => t.text)).toEqual([line])
  await pane.unmount()
})

test('a capped contradiction stays red through Open on both surfaces', async ($, on) => {
  // The reader's output for one failed check and one oversized HUMAN action.
  const trailer = '0 verified, 0 unchecked · 1 check seen · 1 entry dropped to fit'
  const appendix = [
    'claim-ledger',
    '',
    'CONTRADICTED',
    '  "the tests pass"',
    '  pytest -q failed at 2026-11-21T10:00:00.000Z',
    '',
    'UNREPORTED',
    '  … HUMAN from log 2',
    '',
    '  Shown/total · CONTRADICTED 1/1 · HUMAN 0/1',
    '  Local · session abc123 · turn 1',
    trailer,
  ].join('\n')
  const band = `claim-ledger · CONTRADICTED 1 · UNREPORTED 1 · ${trailer}`
  engine(on, { band, level: 'error', appendix })
  const opened: string[] = []
  on('ui.open', (_, e) => {
    opened.push(e.id)
    return { value: { isPlaced: true } }
  })
  expect((await $.turn.complete(TURN)).text).toBe(TURN.answer)
  for (const surface of SURFACES) {
    const ui = await $.ui.mount({ ...BAND, surface })
    const line = await ui.find({ type: 'Text', text: /CONTRADICTED/ })
    expect(line?.text).toBe(`${band} `)
    expect(line?.props.color).toBe('error')
    await ui.press({ key: 'open' })
    await ui.unmount()
    const pane = await $.ui.mount({ ...PANE, surface })
    const texts = await pane.findAll({ type: 'Text' })
    expect(texts[0]?.props.color).toBe('error')
    expect(texts.map(t => t.text)).toEqual([band, ' ', ...appendix.split('\n').map(l => l || ' ')])
    await pane.unmount()
  }
  expect(opened).toEqual(['claim-ledger', 'claim-ledger'])
})

test('failed, recovered and unknown checks keep their tones and detail through Open', async ($, on) => {
  const history = [
    { level: 'warn', color: 'warning', title: 'CHECK FAILURES', result: 'failed' },
    { level: 'note', color: undefined, title: 'FAILED THEN PASSED', result: 'failed → passed at log 2' },
    { level: 'error', color: 'error', title: 'CHECK UNKNOWN', result: 'unknown' },
  ].map(({ level, color, title, result }) => {
    const recovered = level === 'note'
    const trailer = '1 verified, 0 unchecked · ' + (recovered ? '2 checks seen' : '1 check seen')
    const events = [`  log 1 · ${result} · pytest -q at 2026-11-21T10:00:00.000Z`]
    if (recovered) events.push('  log 2 · ok · pytest -q at 2026-11-21T10:00:01.000Z')
    const appendix = [
      'claim-ledger', '', 'CHECK HISTORY', ...events, '',
      `  Shown/total · ${title} 1/1` + (recovered ? ' · PASSED 1/1' : ''),
      `  Attempts · ${events.length} total · ${level === 'error' ? '0 failed · 1 unknown' : '1 failed · 0 unknown'} · ${events.length - 1} passed · logs 1-${events.length}`,
      '  Local · session abc123 · turn 1', trailer,
    ].join('\n')
    const band = `claim-ledger · ${title} 1 · ${recovered ? 'PASSED 1 · ' : ''}${trailer}`
    return { wire: { band, appendix, level }, color }
  })
  engine(on, ...history.map(h => h.wire))
  const opened: string[] = []
  on('ui.open', (_, e) => {
    opened.push(e.id)
    return { value: { isPlaced: true } }
  })
  for (const { wire, color } of history) {
    expect((await $.turn.complete(TURN)).text).toBe(TURN.answer)
    for (const surface of SURFACES) {
      const ui = await $.ui.mount({ ...BAND, surface })
      const line = await ui.find({ type: 'Text', text: /claim-ledger/ })
      expect(line?.text).toBe(`${wire.band} `)
      expect(line?.props.color).toBe(color)
      await ui.press({ key: 'open' })
      await ui.unmount()
      const pane = await $.ui.mount({ ...PANE, surface })
      const texts = await pane.findAll({ type: 'Text' })
      expect(texts[0]?.props.color).toBe(color)
      expect(texts.map(t => t.text)).toEqual([wire.band, ' ', ...wire.appendix.split('\n').map(l => l || ' ')])
      await pane.unmount()
    }
  }
  expect(opened.length).toBe(history.length * SURFACES.length)
})

const RECEIPT = 'a'.repeat(64)
const RECOVERED = {
  band: 'claim-ledger · UNKNOWN · Primary delivery unconfirmed · local summary · 1 check seen',
  level: 'error',
  appendix: 'claim-ledger · UNKNOWN · Primary delivery unconfirmed · local summary · 1 check seen',
  recovered: true,
  receipt: RECEIPT,
}

test('a recovered summary reaches the display and a failed receipt cannot erase it', async ($, on) => {
  const clock = mock.clock(on)
  const { runs } = engine(on, RECOVERED, RECOVERED, { exitCode: 1, stdout: '', stderr: '' })
  const done = $.turn.complete(TURN)
  await clock.settle()
  expect(runs.length).toBe(1)
  await clock.advance(1_000)
  expect((await done).text).toBe(TURN.answer)
  expect(runs.length).toBe(3)
  expect(runs[2]?.slice(3)).toEqual([TRANSCRIPT, '--ack', RECEIPT])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const line = await ui.find({ type: 'Text', text: /local summary/ })
  expect(line?.text).toBe(`${RECOVERED.band} `)
  expect(line?.props.color).toBe('error')
  await ui.unmount()
})

test('a delayed primary wins and retires only its own receipt', async ($, on) => {
  const clock = mock.clock(on)
  const primary = { ...STALE, receipt: 'b'.repeat(64) }
  const { runs } = engine(on, RECOVERED, primary)
  const done = $.turn.complete(TURN)
  await clock.advance(1_000)
  await done
  expect(runs.length).toBe(3)
  expect(runs[2]?.slice(3)).toEqual([TRANSCRIPT, '--ack', primary.receipt])
  const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
  expect((await ui.find({ type: 'Text', text: /STALE/ }))?.text).toBe(`${STALE.band} `)
  expect(await ui.find({ type: 'Text', text: /local summary/ })).toBeUndefined()
  await ui.unmount()
})

test('a missing or malformed receipt cannot request deletion', async ($, on) => {
  const invalid = { ...STALE, receipt: 'bad' }
  const { runs } = engine(on, invalid)
  await $.turn.complete(TURN)
  expect(runs.length).toBe(1)
})

const START = { cwd: '/tmp/p', surface: 'terminal', isInteractive: true } as const
const NEXT = { text: 'go', turnId: 't2' }
const CLOSURE = 'c'.repeat(32)
const NOTICES = { exitCode: 0, stdout: JSON.stringify([CLOSURE]), stderr: '' }

test('a project reopening shows only a count and confirms the listed ids', async ($, on) => {
  const { runs } = engine(on, NOTICES, { exitCode: 1, stdout: '', stderr: '' })
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start(START)
  expect(runs.map(argv => argv.slice(3))).toEqual([['--notices'], ['--ack-notices', CLOSURE]])
  for (const surface of SURFACES) {
    const ui = await $.ui.mount({ ...BAND, surface })
    const line = await ui.find({ type: 'Text', text: /earlier audits/ })
    expect(line?.text).toBe('claim-ledger · UNKNOWN · earlier audits without band confirmation: 1')
    expect(line?.props.color).toBe('error')
    expect(await ui.find({ type: 'Button', key: 'open' })).toBeUndefined()
    await ui.unmount()
  }
})

test('notice and current audit remain separate across a main turn', async ($, on) => {
  const primary = { ...STALE, receipt: RECEIPT, closure: CLOSURE }
  const { runs } = engine(on, NOTICES, NOTICES, primary)
  on('turn.start', (_, e) => ({ turnId: e.turnId }))
  await $.turn.start({ ...NEXT, agentId: 'sub' })
  expect(runs.length).toBe(0)
  expect((await $.turn.start(NEXT)).turnId).toBe(NEXT.turnId)
  expect((await $.turn.complete(TURN)).text).toBe(TURN.answer)
  expect(runs[1]?.slice(3)).toEqual(['--ack-notices', CLOSURE])
  expect(runs[3]?.slice(3)).toEqual([TRANSCRIPT, '--ack', RECEIPT, CLOSURE])
  const ui = await $.ui.mount({ ...BAND, surface: 'desktop' })
  expect((await ui.find({ type: 'Text', text: /earlier audits/ }))?.props.color).toBe('error')
  expect((await ui.find({ type: 'Text', text: /STALE/ }))?.props.color).toBe('warning')
  await ui.unmount()
  const pane = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect(await pane.find({ type: 'Text', text: /earlier audits/ })).toBeUndefined()
  await pane.unmount()
})

test('a partial or invalid notice list cannot cause deletion', async ($, on) => {
  const { runs } = engine(on, { ...NOTICES, isStdoutTruncated: true },
    { ...NOTICES, stdout: '["wrong"]' }, { ...NOTICES, stdout: '[]' })
  on('turn.start', (_, e) => ({ turnId: e.turnId }))
  for (let i = 0; i < 3; i++) await $.turn.start(NEXT)
  expect(runs.map(argv => argv.slice(3))).toEqual([['--notices'], ['--notices'], ['--notices']])
})

test('two different closures on retry cannot confirm each other', async ($, on) => {
  const clock = mock.clock(on)
  const first = { ...RECOVERED, closure: CLOSURE }
  const second = { ...STALE, closure: 'd'.repeat(32), receipt: 'e'.repeat(64) }
  const { runs } = engine(on, first, second)
  const done = $.turn.complete(TURN)
  await clock.advance(1_000)
  await done
  expect(runs.length).toBe(2)
  const ui = await $.ui.mount({ ...BAND, surface: 'terminal' })
  expect((await ui.find({ type: 'Text', text: /UNKNOWN/ }))?.props.color).toBe('error')
  expect(await ui.find({ type: 'Text', text: /STALE/ })).toBeUndefined()
  await ui.unmount()
})

test('a noninteractive session leaves the deferred warning for a person', async ($, on) => {
  const { runs } = engine(on, NOTICES)
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('turn.start', (_, e) => ({ turnId: e.turnId }))
  await $.session.start({ ...START, isInteractive: false, surface: null })
  await $.turn.start(NEXT)
  expect(runs.length).toBe(0)
})
