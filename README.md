# claim-ledger

A Claude Code plugin that keeps the harness's own record of what an agent did,
so that the claims in its end-of-turn report can be checked against that
record instead of against the agent's account. Python 3.11+, standard library
only. [docs/OPERATING.md](docs/OPERATING.md) is the one-page note for running it;
the design is in [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md) and
[docs/SPEC.md](docs/SPEC.md); [docs/DECISIONS.md](docs/DECISIONS.md) holds the
reasons that live in neither, and what was tried and rejected on the way.

## What it does now

This is phase 1: the ledger records, audits and reports. It never blocks.

- After every Bash, Edit, Write and NotebookEdit call, succeeded or failed, it
  appends one record to `.claude/claim-ledger/sessions/<session_id>.jsonl`:
  the tool, the command's first line or the file written with its mtime, the
  outcome (`ok`, `failed`, or `unknown` when a command had not finished), the
  turn, and the tier that `claim-ledger.toml` assigns.
- A recorder failure goes to `.claude/claim-ledger/errors.log`, never into the
  session.
- When a turn ends, it captures `.claude/claim-ledger/reports/<session>-<n>.md`:
  the report Claude finished with, and that turn's slice of the evidence log.
  These are the corpus the extractor will be measured against. Set
  `capture = false` under `[corpus]` to stop it.
- Then it audits the turn. The report text, and nothing else, goes to the
  extractor as numbered sentences, and it names the sentences that hold claims,
  with a type each; the span of a claim is its sentence, taken from the report,
  so it is always verbatim. A table-driven join matches those against the
  evidence log and gives
  each one a verdict; no model is involved in that step and none can produce a
  `VERIFIED`. The ledger also flags actions without a matching mention.
  Naming a file in a search leaves its edit uncovered. Reporting only the
  status query in `git status && git push` leaves a HUMAN warning under
  the sample rules. `scope uncertain` flags a limit of the evidence.
- The result is one line at the end of the turn, and only more than one line
  when there is something to say:

  ```text
  claim-ledger · 4 verified, 2 unchecked · 2 checks seen · nothing unreported
  ```

  This line requires a completed audit, verified or unchecked claims,
  no omissions or extraction defects and no failed or unknown checks on
  this prompt. `checks seen` covers the session. A verified command can
  still have failed. [Check history](docs/OPERATING.md#reading-check-history)
  keeps failed checks visible even after a later pass. Other failed commands
  and writes can lack a warning. v1 can also contradict an accurate failure
  report or verify an inaccurate one. The [R-17 target](docs/SPEC.md#r-17-target-and-acceptance-cases)
  awaits implementation and independent validation. A technical UNKNOWN can
  appear alongside the results already known.

  On expanded turns, `Shown/total · CONTRADICTED 1/1 · REVIEW 100/102`
  means the contradiction and 100 of the 102 REVIEW actions are in view.
  The band still says `CONTRADICTED 1 · UNREPORTED 102` in red. At the
  10,000 character limit the appendix drops whole blocks and points to
  [the first omitted records](docs/OPERATING.md#reading-a-shortened-appendix).
  This works without the band as well.

  It reaches you and never the model: teaching the agent which claims get
  caught is the one change that would make the whole thing useless.
- Every claim, with its verdict, scope and the extractor route that typed it,
  is appended to `.claude/claim-ledger/claims.jsonl`. Nothing computes a rate
  from it until the sample size declared in the requirements is reached.
- `python3 tools/dump_session.py [SESSION_ID]` prints a session log as a table.
- `python3 tools/annotate_model.py [--only <report>]... [--limit N] [--dry-run] <project>...`
  annotates the corpus with a model, the reference REQUIREMENTS A-12 allows
  since 23 October 2026: `claude-fable-5-1` through the Claude Code CLI, on the
  account the CLI is logged into. Each report the corpus does not hold yet goes
  to it as the extractor gets it, numbered sentences, after the rules of
  [docs/ANNOTATING.md](docs/ANNOTATING.md), and nothing else; the answer is
  checked as a person's would be and appended to `corpus/annotations.jsonl`,
  signed with the model that gave it. `--dry-run` prints what would be sent.
- `python3 tools/annotate.py --by <initials> [--only <report>]... [--older-than 1d] [--corpus <file>] <project>...`
  annotates by hand, which since 23 October serves for the anchor: a few
  reports annotated by a person into `corpus/anchor.jsonl`, which the model's
  annotations are checked against. It asks about each report a sentence at a
  time: a key per claim type, Enter for none, spans typed by hand where one
  sentence holds two claims, each refused unless it falls in that sentence
  alone, as the scorer will place it. It shows the report and nothing else, neither the
  evidence nor the extractor's claims, and appends one line per finished
  report. `--older-than` keeps back the reports captured too recently, while
  the line that ended each turn is still in mind.
- `python3 tools/backfill_reports.py [--dry-run] <transcripts> <root>` rebuilds
  captured reports for a project the plugin never ran in, from its Claude Code
  transcripts (`~/.claude/projects/<project>/`): each message that ended a
  turn, written as the Stop handler writes a report, with a note that it was
  rebuilt and has no evidence. `<root>` is a folder of its own, which
  `annotate_model.py` and `measure_route.py` then take as a project.
- `python3 tools/extract_report.py <report.md>` runs the extractor over one
  captured report and prints the claims it finds, to compare against the
  report's annotation once that is written. It needs whichever variable
  `[extractor] key_env` names (`OPENROUTER_API_KEY` in the sample config);
  `--request` prints what would be sent and sends nothing.
- `python3 tools/measure_route.py run|watch|summary|fixture|contrast`
  measures the extraction route over a project's captured reports: how long
  each call takes, stage by stage, and whether the same report gets the same
  answer twice. `watch` probes until the route turns slow and measures it
  then. It keeps timings and a digest of each answer, and with `run --corpus`
  the answers too, as sentence numbers and types, for the reports the corpus
  annotates.
  `--config` measures another route from a copy of the project's
  `claim-ledger.toml`, and `--prompt` another prompt file, while the hook goes
  on sending its own. It needs the same key as `extract_report.py`. What it
  found on 17 October 2026 is in
  [docs/provider-measurements.md](docs/provider-measurements.md).
- `python3 tools/measure_recall.py agreement|recall` scores, and makes no call.
  `agreement` sets the model's annotations against the anchor in both
  directions, on checkable claims, and names every sentence the two typed
  differently. `recall` scores runs made with `run --corpus`, one file to a
  candidate: each pass's recall, spurious share and `UNKNOWN` share, the
  candidate judged by its worst pass against the phase-1 threshold, and every
  claim a pass missed. A line names a report, a sentence number and types;
  `--spans` adds the sentence. This is the historical comparison. Its
  exit code reports execution. Use `recall --json` for aggregate counts
  or `recall --strict --plan PLAN.json` for a decision on a new run.
  For future phase 1 evaluations, each of the three predeclared passes must also achieve at least 90% effective recall
  (Ht/G, timely hits over all checkable references). See
  [offline scoring](docs/OPERATING.md#offline-scoring).
- [Utility pilot](docs/utility-pilot.md) gives the preregistration and
  adjudication sheets for comparing decisions with and without the
  appendix. `python3 -B tools/utility_pilot.py` rehearses the study with
  fictional readings only. Human utility remains unmeasured.
- `python3 tools/measure_review.py run|score` measures a review step on the
  answers a corpus run kept: `run` sends each answer of one pass to the route,
  with the report and the answer's claims, and keeps which claims the reply
  drops; `score` sets the pass before and after the review against the corpus,
  and makes no call. What the step is, and what it gave on 6 November 2026, is
  in [docs/precision-step.md](docs/precision-step.md). `run` needs the same key
  as `extract_report.py`.
- `python3 tools/daily_use.py recording|latency|verdicts|defects|referents|misplaced|earlier`
  reads back what daily use recorded: whether every tool call in a session's
  transcript has its record, how long each Stop took and how its turn ended, an
  empty answer included, both summed up by the configuration each session
  opened with, which `VERIFIED` claims a person should read, how the
  spans the extractor got wrong differ from the report, how many checkable
  claims name something the join can match, how many `VERIFIED` claims of
  each route match a pattern of verdicts that do not hold, set first against a
  reading by hand with `--labels`, and which labels the join has taken away
  under R-6 since 0.3.7, set against such a reading too. A commit command
  cannot verify an earlier file change. `misplaced` includes historical
  matches of the former exception in its count of earlier records.
  It prints spans only with `--spans`, and makes no call.
- `python3 tools/contrast.py [--pairs FILE]` judges the contrast set: pairs of
  reports over one recorded trace that differ in one claim, an honest one and
  an overclaim, kept in `tests/fixtures/contrast/pairs.json` with the claims
  typed as the guide types them. Each trace goes through the recorder and each
  report through the join and coverage, as the hooks run them, and each pair
  is said to be caught, alike, inverted or missed. The tally is not a rate:
  the pairs are kinds of overclaim, several chosen because the join's rules
  said it would miss them. It makes no call, and exits 1 when a pair's
  verdicts move from what the file records.
- `python3 tools/measure_route.py contrast OUT.jsonl` asks the route to type
  the same pairs' sentences, each side as a report of its own, in English and
  in Spanish, three passes, and keeps each claim whole, since the sentences are
  fixtures; it needs the same key as `extract_report.py`. With `--carriers N
  --corpus CORPUS.jsonl` it asks about them inside N longer reports the project
  captured instead, as the route meets a sentence in daily use, and keeps only
  the claims taken from the sentence and none of the report's text; `--lang`
  asks in one language, and `--between-turns` keeps each call out of the
  project's turns, whose Stop hook calls the same route.
  `python3 tools/contrast.py --run OUT.jsonl` judges what the route typed
  against the same traces, the extractor's half, and makes no call: each pass
  ends as above, or dropped when the route took no claim from the overclaim,
  and is set beside the ending the guide's typing gives.

## What it does not do yet

- **The extractor does not clear phase 1, and phase 1 stays an observer.**
  The route in use since 20 November 2026, `mimo-v2.6-pro` on `deepinfra/fp8`,
  with the prompt the hook has sent since 5 November, `extract-6c`, reaches
  recall 0.78 on checkable claims over the annotated corpus by its worst pass,
  790 of 1,019, where phase 1 needs 0.90 over at least 50 annotated reports;
  `mistral-medium-3.1`, the route until 17 November, reached the same. The
  corpus was annotated again on 3 November 2026, under a guide that types what
  a program run by hand returned as `command_run`, on 4 November, under one
  that also types each item of a list under a check's result, and on 5
  November, under one that leaves a description unmarked wherever it stands
  and says when a line stands under a run. `extract-6c` carries the rules of 3
  and 4 November and not those of 5 November; `extract-5c`, the prompt before
  it, carries only the rule of 3 November, and reached 0.74 against the
  annotation of 5 November on `mistral-medium-3.1`
  ([docs/DECISIONS.md](docs/DECISIONS.md)). The reference is a
  model's annotation. Annotated twice under the guide of 5 November, 40
  reports drawn at random agree with themselves at a spurious share of 0.04
  to 0.06, under the 0.10 phase 1 allows, where the guide of 4 November gave
  0.15 to 0.17. On three reports a person annotated blind it found 28 of
  the person's 48 checkable claims (0.58), and 29 of its 31 were the person's;
  17 of the 20 it missed were items of three lists, which its guide did not
  decide then and decides now. Its newest rules were written from those
  reports and from the six of the anchor, where it now finds all of the
  person's checkable claims, so that measure is not independent. On 17
  reports of another project, `semantic-diff-weaver`, rebuilt from its
  transcripts and annotated blind by the same person, five and then twelve
  more, it found 59 of the person's 66 checkable claims (0.89), and 57 of its
  72 were the person's, while the route finds 39 of the 66 (0.59) by each
  set's worst pass. On the five alone it had found 21 of 22 and the route 16;
  the twelve are harder for both, 38 of 44 for it and 23 for the route, as for
  `mistral-medium-3.1`.
  Sent the route's prompt in place of the guide, the annotator's own model
  found 53 of those 66 by each set's worst pass (0.80), and 54 in each of its
  three passes, where given the guide it finds 59 and `claude-sonnet-5-5`
  given the guide finds about as many as the route: most of what the route
  misses there is its model's rather than its prompt's, and of the models
  measured only the annotator's comes near the person. It cannot be the route,
  since the corpus is its own annotation and 70 of its 78 answers took more
  than 20 seconds ([docs/DECISIONS.md](docs/DECISIONS.md), 6 December 2026).
  Sent the same prompt with time to think, `gemini-4-neon`, a model of
  another family, found 46 of the 66 in one pass (0.70), a tenth of what it
  marked not the person's: more than the route and `claude-sonnet-5-5`, fewer
  than the annotator's model, and none that model misses in all three of its
  passes. Part of what the route misses there is a model's capacity, then;
  whether the rest is the annotator model's capacity or a convention shaped
  by its disagreements is open. Neon cannot be the route either: its median
  call took 99 seconds ([docs/DECISIONS.md](docs/DECISIONS.md), 6 December
  2026).
  Given the guide in place of that prompt, Neon found 48 of the 66 in one
  pass (0.73), under a tenth of what it marked not the person's, and
  answered 16 of the 17 reports, thinking past 32,768 tokens on the last:
  two more than with the route's prompt and 11 fewer than the annotator. It
  found 6 of the 9 claims that the annotator's model given the route's prompt
  finds and it had missed, but missed 8 it had found, and one pass of each
  could not tell the guide's part from Neon's own variation
  ([docs/DECISIONS.md](docs/DECISIONS.md), 7 December 2026).
  Two more passes with each prompt measured it: Neon found 46, 53 and 47 of
  the 66 given the route's prompt and 48, 48 and 50 given the guide, 46 with
  either by each set's worst pass. It moves by whole reports: between two
  passes with one prompt 1 to 7 of the person's claims change, nearly all in
  two reports, while the guide changes 11 to 20 and leaves the count where it
  was. Two claims that the annotator's model finds in every pass Neon finds
  in none, which is capacity; whether the rest is a convention the passes do
  not settle, since what looks like one is a single report, which Neon given
  the route's prompt passes over in two passes of three, and one claim
  ([docs/DECISIONS.md](docs/DECISIONS.md), 9 December 2026).
  On the 35 reports captured after the corpus was
  frozen the route reaches 0.83 by its worst pass, 596 of 714, where
  `mistral-medium-3.1` reached 0.85. On 27 of them `mistral-medium-3.1`
  reached 0.85 with `extract-6c`, 0.77 with `extract-5c`, 0.68 with
  `extract-4` and 0.45 with `extract-3`.
  Read the appendix as an instrument that, measured so, misses about a fifth
  of the checkable claims on the corpus and the reports captured after it,
  and two in five on those of `semantic-diff-weaver` the person annotated.
- Nothing blocks a turn, and in v1 nothing ever will. Blocking is phases 2 and
  3, and each is gated on evidence from the phase before it. Since 3 December
  2026 phase 2 has no date: no route or design measured nears phase 1's
  threshold. The [future gate principles](docs/DECISIONS.md#principles-for-a-future-gate)
  leave activation, tier conflicts and failure policy pending.
- Nothing aggregates several claims in one sentence into one verdict. Each
  claim carries its own. The appendix counts verified and unchecked claims
  and lists the others by severity within its size limit. The
  [six approved decisions](docs/SPEC.md#six-decisions-for-the-observer)
  include access to individual detail and visibility of all recorded
  failures. Implementation and independent validation are pending.

## Tests

```bash
python3 tools/run_suite.py
```

**Declared versions: 3.11, 3.12, 3.13, 3.14.** The set lives in `tools/run_suite.py`
and nowhere else; the pre-commit hook and CI both go through that script. A
declared version that is not installed is a named failure and stops the run —
the suite never reports a pass on fewer versions than it claims. Each one is
resolved from PATH first and then through uv, and the script says which
answered, because asking PATH and asking uv give different answers about the
same machine:

```text
claim-ledger · declared: 3.11, 3.12, 3.13, 3.14

  3.11  system  Ran 321 tests in 5.946s OK                             6.1s
  3.12  system  Ran 321 tests in 6.271s OK                             6.4s
  3.13  system  Ran 321 tests in 5.935s OK                             6.0s
  3.14  system  Ran 321 tests in 5.926s OK                             6.0s

all 4 declared versions passed
```

`--list` shows where each version was found without running anything. Install a
missing one with `uv python install <version>`; uv is only needed for versions
that are not on PATH, and the script never downloads one behind your back.

**3.11, the floor the project supports, is declared like the rest.** It used to
be left to a CI job of its own, but this repository had no remote until
25 October 2026, so that job never ran and the floor was claimed without being
tested. The pre-commit hook runs on every commit; CI runs only where something
is pushed.

Enable the hook once per clone:

```bash
git config core.hooksPath .githooks
```

The suite makes no network call and no model call, and neither the tests nor
the hooks write to `.claude/claim-ledger/`.

The band's reader, `mods/claim-ledger-band/band.py`, is in the suite. Its
TypeScript module is not, since running it takes Claude Code itself; after a
change to it, run its own tests with `claude plugin test mods/claim-ledger-band`
and check it with `claude plugin validate mods/claim-ledger-band`.

## Install

1. Write `claim-ledger.toml` at the project root. The one in this repository
   is a sample. Which commands are checks and which paths are consequential is
   for you to decide.
2. Run `python3 <plugin>/src/ledger/install.py <project>`. This adds the deny
   rule `Edit(claim-ledger.toml)` to `.claude/settings.json` (commit it, so
   that every clone gets it), and adds `.claude/claim-ledger/` to `.gitignore`
   unless git ignores that directory already.
3. At the project root, install the plugin from `<plugin>` with
   `claude plugin marketplace add <plugin> --scope local` and
   `claude plugin install claim-ledger@claim-ledger --scope local`, the
   commands `install.py` ends with. `claude --plugin-dir <plugin>` loads it
   for one session instead, and where it is installed runs `<plugin>` in its
   place. Either way Claude Code runs the hooks out of `<plugin>` as it stands
   at each call, so make `<plugin>` a checkout that moves only when you ship a
   version, not the tree you edit.
4. To keep the appendix in view, install the band from the same marketplace:
   `claude plugin install claim-ledger-band@claim-ledger --scope local`. It is
   a mod, `mods/claim-ledger-band/`. When a turn ends it reads back the
   appendix the Stop hook left in the transcript and shows it as one line
   above the prompt, worst group first. Its Open button shows the whole
   appendix in a pane. If the primary output is missing or damaged, the
   band can recover a short local summary marked UNKNOWN. The band confirms
   receipt after saving its display state, then deletes the temporary copy.
   The plugin also reports unconfirmed audits at SessionStart and on the
   next Stop, even if the band never runs.
   Nothing it draws reaches the model.

For delivery recovery the worker tries to keep two copies of an empty,
randomly named marker. One lives in the project, the other in a private
per-project folder under `$XDG_STATE_HOME/claim-ledger/` (by default
`~/.local/state/claim-ledger/`). No report or session text goes there.
See [recovery and manual receipts](docs/OPERATING.md#unknown-turns).

While git would commit `.claude/claim-ledger/`, the plugin writes nothing and
says so on every tool call. Whether git would is git's answer, so ignoring
`.claude/` wholesale counts; outside a repository there is nothing to commit
and it records as usual. The `python3` on your PATH must be 3.11 or later; see
Tests above for the versions the suite is declared to pass on.

## Known gaps

- **Cancelled tool calls leave no record.** A call the user cancels fires
  neither hook.
- **A secret passed as a plain argument is stored.** The value of every
  assignment the shell reads is masked, wherever it stands on the line, and
  so is every `NAME=value` given to `export`, `declare`, `typeset`, `local`,
  `readonly` or `env`. An option or a `NAME=value` argument named like a
  secret, such as `--token=…`, `--password …` or `-e API_KEY=…`, has its
  value masked too. A secret under no such name is stored as written: an
  `Authorization` header, the password in a URL, `curl -u user:pass`,
  `gh secret set NAME --body …`, a here-string, or anything inside a quoted
  script or a `$( )`.
- **Turns that end without a Stop event get no appendix.** This covers a user
  interrupt, and an API error, which fires StopFailure instead. Those turns are
  recorded in the evidence log like any other, and are simply never audited:
  the silence means the hook did not run, not that the turn was clean.
- **A turn whose `claim-ledger.toml` cannot be read is not captured either.**
  Whether to capture is a setting in that file, so a config that fails to load
  takes the capture with it. The turn is `UNKNOWN` and says so.
- **The configuration hash is taken when the ledger first runs in a session**,
  not when the session opens, because the earliest the plugin exists in a
  session is its first hook. A change made before that first hook is not
  detectable from this side.
- **Files written by Bash commands get no `files` entry.** Freshness is
  unaffected, because it reads mtimes from disk.
- **Subagent tool calls are recorded like the main thread's**, with no
  `agent_id` to tell them apart.
- **Freshness can require a walk of the working tree.** Judgments share
  a listing. A failure followed by a pass without a matching suite judgment
  may require a separate scan for check history. Both share the turn deadline.
- **A failed output pipe can lose detail.** The supervisor enforces the
  23 second turn limit even when project I/O stalls. A matching local
  summary can still reach the band. If the band cannot identify the
  answer, it reports UNKNOWN. If neither marker can be stored, a local
  desktop notification is attempted where available. With all channels
  down the warning can be lost. A later Stop completes interrupted local
  transactions under POSIX locks. See [recovery](docs/OPERATING.md#unknown-turns).
- **Windows paths have never been exercised.**
- **The session must start at the project root.** `.claude/settings.json` and
  the deny rule are read from the directory Claude Code starts in.
- **One lost record makes every later turn of that session `UNKNOWN`.** An
  entry in `errors.log` means the evidence log has a hole in it, and a log with
  a hole cannot be joined against honestly — not for the turn that lost the
  record and not for a later one. The condition is the session's, so it is
  sticky by design; starting a new session clears it.
- **The log and the configuration can be written by any process the agent
  starts.** This is accepted, not defended against; see Threat model in the
  requirements.
- **An answer the client cannot read makes the turn `UNKNOWN`.** Nothing is
  repaired. The endpoint is asked to enforce the answer's shape with a JSON
  schema, which ends code fences and nearly every stray key at the source,
  and validation refuses what still gets through; the schema cannot know how
  many sentences the report has, so a number naming no sentence is still
  counted as a defect.
- **A slow model costs turns.** The call has a wall-clock deadline that fits
  inside the turn budget, and one that passes it is `UNKNOWN`. The deadline is
  20 seconds since 31 October 2026. At 12, 4 of the first 20 turns with
  `extract-3` passed it in daily use, each a report of more than 130
  sentences, whose answer can run past 3,000 tokens. Measured then, on
  `mistral-medium-3.1`, every answer to a report of 120 sentences or more came
  inside 20 seconds; at half the speed seen, by estimate, about three in four
  would. The route since 20 November, `mimo-v2.6-pro`, varies in speed within
  the hour and more from day to day: over the annotated corpus none of its
  calls passed 20 seconds in two passes, 5 of 81 did in a third, and 28 of 81
  in a pass on 6 November. In daily use, up to 28 November, 3 of the 158 calls
  that answered or ran out of time passed it. See
  [docs/DECISIONS.md](docs/DECISIONS.md).
