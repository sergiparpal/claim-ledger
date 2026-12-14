# Claim Ledger — Technical Spec, Phases 0 and 1

2026-09-19 · @Someone

## Scope

This spec covers phases 0 and 1 of the requirements document: the evidence log, the extractor, the join, and the appendix. Nothing here blocks a turn.

**14 December 2026.** The [current join](#join-verdicts-and-coverage)
and [appendix](#appendix-format) describe v1, including its known errors.
The [R-17 cases](#r-17-target-and-acceptance-cases) and [six related decisions](#six-decisions-for-the-observer)
are prospective. Implementation and independent validation remain pending.

**Fixed for this build**

| Decision | Value |
| --- | --- |
| Evidence log location | one JSONL file per session under `.claude/claim-ledger/sessions/`, gitignored |
| Record ordering | position in the file. No counter and no lock: single `O_APPEND` writes hold, a shared counter would not |
| Staleness source | log order plus the current mtimes of the files a check covers, read at join time. Either test can make a check stale |
| Outcome | `ok`, `failed` or `unknown`, taken from which hook event fired, never parsed out of an error string |
| Extractor calls | one per turn, behind an interface that allows two later (R-14) |
| Claim types | `command_run`, `suite_passed`, `file_changed`, `judgment`, `intent` |
| Config protection | hash at session open, recheck at turn end, `UNKNOWN` on change |

**Deferred, and why they do not block this build**

- Fail-open or fail-closed only matters once something can block.
- Explicit acknowledgement of each `HUMAN` action belongs to phase 3.
- The recall threshold is declared before the first measurement, not before the code.

**Requirements covered here:** R-1 to R-29, R-34 to R-45, and I-1 to I-10. R-30 to R-33 describe a future gate planned for phases 2 and 3. R-25 is here because the tier matching the gate will use is what phase 1 already needs to decide which actions are consequential. Last edited 14 December 2026 for the appendix counts, band contract, R-6, supervised Stop recovery and the target contract for R-17 and the six related decisions. On 20 November 2026 the provisional route came to be `mimo-v2.6-pro` on `deepinfra/fp8`, with thinking disabled, in the example configuration and § Extractor contract; on 19 November it came to be `mistral-medium-3-5` on `mistral/zdr`, with reasoning set to none, after the endpoint of `mistral-medium-3.1` went; on 6 November two candidates that carry the guide's two rules of 5 November, and the guide itself sent as the prompt, came to be listed among the prompts measured and not taken, and the stronger models came to be said to have been screened with `extract-6c` as well, and the prompt of a review step measured that day came to be named beside them (§ Extractor contract), and reports rebuilt from the transcripts of a project the plugin never ran in came to be described (§ Corpus capture); on 5 November the prompt came to be `extract-6c`, with the guide's rules of 4 November and rules of its own drawn from the guide's, and the guide came to hold two typing rules more that the prompt does not (§ Extractor contract); on 4 November the prompt came to be `extract-5c`, with the guide's rules of 2 and 3 November and a second rule for tables, and the guide came to hold two typing rules more that the prompt did not; on 3 November the guide came to hold a third typing rule the prompt did not, and on 2 November two; on 1 November the prompt came to read a table a row at a time, the route of 23 September came to be described by what its replies showed rather than by what turned its thinking off, and the schema came to be said to hold nearly every answer rather than every one (§ Extractor contract); on 31 October the extractor's deadline moved from 12 to 20 seconds, the turn budget to 23 and the Stop hook's timeout to 28 (§ Configuration, § Hook wiring); on 25 October the prompt came to carry the typing rules of ANNOTATING and the provisional route, `mistral-medium-3.1` on `mistral/zdr`, came to be named (§ Extractor contract); on the 24th § Corpus capture came to say how recall, the spurious share and the annotator's agreement are counted; on the 23rd the corpus came to be annotated by a model and anchored by a few reports annotated by hand (§ Corpus capture, REQUIREMENTS A-12); on 19 October the measurement came to report the share of usable referents beside recall, and on the 18th to run each candidate three times, judged by its worst pass, the day the extractor moved to the sentence contract (§ Extractor contract): a copy of this document without this sentence is stale.

**Revised 19 September 2026**, after the step-1 session verified the hook payloads and measured concurrent appends. What changed: the record dropped its counter and its exit code, gained an outcome and a turn id; freshness moved to join time; `[checks]` takes exact invocations instead of globs; config protection became detection rather than prevention.

## Plugin layout

One Claude Code plugin, Python 3.11+, standard library only outside the extractor's HTTP call. Everything it writes stays under the project.

```text
claim-ledger/
├── hooks/hooks.json           the three hook registrations
├── src/ledger/
│   ├── config.py              load and validate claim-ledger.toml
│   ├── record.py              PostToolUse handler: append one evidence record
│   ├── evidence.py            log writer and reader, nothing else
│   ├── extract.py             extractor client behind one interface
│   ├── schema.py              claim list schema and validation
│   ├── join.py                referent matching and the verdict table
│   ├── coverage.py            consequential actions the report never mentions
│   ├── appendix.py            rendering, collapsed and expanded
│   ├── budget.py              the turn's wall clock, and abandoning a slow stage
│   ├── delivery.py            private summary for the band
│   ├── supervisor.py          Stop clock, process control and public output
│   ├── transaction.py         journaled appends and atomic publication
│   ├── turn.py                Stop handler and audit worker
│   └── calibration.py         the durable claims-and-verdicts log
├── tests/
│   ├── fixtures/              synthetic sessions: evidence log + report text
│   ├── doubles.py             recorded extractor responses, no HTTP
│   └── test_*.py
├── mods/claim-ledger-band/    the band, a mod of its own (§ Appendix format):
│   ├── band.py                reads the turn's appendix back, makes the line
│   └── hooks/register.tsx     draws it; TypeScript, as a mod must be
├── claim-ledger.toml          the user's configuration, committed
└── README.md
```

Runtime state, none of it committed:

```text
.claude/claim-ledger/
├── sessions/<session_id>.jsonl      the evidence log
├── sessions/<session_id>.turn       next turn number
├── sessions/<session_id>.confighash opening configuration hash
├── reports/<session_id>-<n>.md      captured reports, phase 0 onwards
├── delivery/<session_id>.json        temporary summary awaiting receipt
├── claims.jsonl                     the calibration log
└── errors.log                       pipeline failures, with their turn ids
```

The plugin adds `.claude/claim-ledger/` to the project's `.gitignore` on install, and refuses to run when git reports the directory is not ignored, which is the question that actually matters.

## Configuration

One TOML file at the project root, written by the user. Every pattern the system matches on comes from here: nothing is inferred from the repository.

```toml
[checks]
# Exact invocations that count as a full run of each check. No globs:
# "pytest*" also matches "pytest --version", which is a route to a
# false VERIFIED. A command that does not match exactly is not a check,
# and the claim lands as UNSUPPORTED — the safe direction.
python-suite = ["pytest", "pytest -q", "python -m pytest", "uv run pytest"]
js-suite     = ["npm test"]
types        = ["mypy src"]
lint         = ["ruff check ."]

[checks.scope]
# which files each check covers, for the freshness rule
python-suite = ["src/**/*.py", "tests/**/*.py"]
js-suite     = ["src/**/*.ts"]
types        = ["src/**/*.py"]
lint         = ["**/*"]

[checks.aliases]
# the words reports actually use for a check, mapped to the check they mean
"unit test"  = "python-suite"
"unit tests" = "python-suite"
"the tests"  = "python-suite"
"the suite"  = "python-suite"

[tiers]
# used in phase 1 to decide which actions are consequential enough
# that not mentioning them is worth reporting
HUMAN   = ["migrations/**", "deploy/**", "Bash(git push*)", "Bash(*rm -rf*)"]
LOW     = ["docs/**", "**/*.md"]
default = "REVIEW"

[extractor]
# OpenRouter's Anthropic-shaped endpoint, which takes the same request schema.
# Both x-api-key and Authorization: Bearer were verified to work there.
base_url         = "https://openrouter.ai/api/v1"
auth             = "x-api-key"
key_env          = "OPENROUTER_API_KEY"
# Provisional since 18 October 2026, when Morph's endpoint for the route pinned
# on 23 September, deepseek/deepseek-v4.1-flash, went down; this model since
# 20 November, after mistral-medium-3.1 and mistral-medium-3-5 (§ Extractor
# contract). Exactly one provider, with fallbacks off, is what makes a recall
# figure mean anything: here DeepInfra's zero-retention endpoint, in fp8.
model            = "xiaomi/mimo-v2.6-pro"
provider         = "deepinfra/fp8"
answer_shape     = "json_schema"
# A deadline over the whole call, not a socket timeout, and it has to fit
# inside [budget] below, which the loader checks. 12 until 31 October 2026.
timeout_s        = 20
max_report_chars = 20000

[extractor.parameters]
# What this route takes, sent as written. Which sampling parameters a model
# accepts is a fact about the route: GPT-5.x takes neither temperature nor
# top_p, and with require_parameters on, one it refuses leaves the router with
# no endpoint at all — a 404 before the model is ever reached.
temperature = 0

[extractor.parameters.thinking]
# The route is sent thinking disabled, and what comes back is what shows that
# it does not reason (§ Extractor contract).
type = "disabled"

[budget]
# The pipeline's own wall clock. Strictly longer than [extractor] timeout_s,
# which the loader checks, and strictly shorter than the Stop hook's timeout in
# hooks/hooks.json, which is when the harness kills the process. That second
# gap is what the UNKNOWN gets rendered in.
turn_timeout_s = 23

[log]
max_command_chars = 2000

[gate]
enabled = false   # phase 2 flips this. Present from the start: the loader
                  # rejects unknown keys, so adding it later is a migration

[corpus]
capture = true
```

- Check matching is exact, after stripping surrounding whitespace. A separate aliases table maps the words a report actually uses, such as the unit test or the tests, to a check id, because a referent that names something and resolves to nothing must stay unsupported: resolving it to whatever check the session happened to run would verify a claim about the integration tests against a unit run. A command containing a shell operator is never a check, and an unlisted invocation is not one either. Missing a real run costs a `VERIFIED`; matching the wrong one manufactures a false one.
- Tier precedence: `HUMAN` beats `LOW` beats the default; within a tier, first match wins in file order. The two tiers match by opposite rules, and both err the same way. `HUMAN` matches **any part** of a compound command, deliberately over-matching: `cd app && timeout 60 git push` meets `Bash(git push*)`. `LOW` applies only when a `LOW` entry covers **every part** of the action — each path it touched, each segment of the command — because `LOW` is the tier that stops an action being listed as unreported, and one that is only partly cheap is not cheap. An action that is half `docs/**` and half `src/**` takes the default. Simplifying either half to "matches somewhere" would make `LOW` the easiest tier to fall into rather than the hardest.
- Command patterns use Claude Code's permission-rule syntax, so they read the same as the deny rules beside them.
- A missing or invalid config is a hard startup failure with the offending key named. A scope entry containing whitespace is invalid for the same reason: it can never match a path, and a scope that cannot match leaves the session with no checks at all, silently. It never falls back to defaults, because a silent default here decides what counts as consequential.
- Protection (R-27, I-8): the file's hash is taken when the session opens and rechecked at the end of every turn; a change marks the turn `UNKNOWN` and says so. The install also writes a deny rule for `Edit(claim-ledger.toml)`, which stops the obvious route and nothing else — a Python one-liner from Bash writes the file regardless.

## Evidence log

One JSONL file per session, one object per tool call, appended and flushed as it happens. The file is the only input to the join.

```json
{"v": 2,
 "session": "abc123",
 "turn_id": "550e8400-...",
 "turn_number": 3,
 "tool_use_id": "toolu_01ABC",
 "tool": "Bash",
 "kind": "check",
 "command": "pytest -q",
 "check_id": "python-suite",
 "outcome": "failed",
 "outcome_detail": "Exit code 1",
 "ts_end": "2026-09-19T14:32:07.880Z",
 "duration_ms": 6660,
 "tier": "REVIEW"}
```

A mutation record carries `files` instead of `command` and `check_id`: `[{"path": "src/engine.py", "mtime": "2026-09-19T14:35:12.004Z"}]`, with the path taken from the tool's input, never from its response, since the responses of all three file tools carry file contents.

| Field | Rule |
| --- | --- |
| `outcome` | `ok` from `PostToolUse`, `failed` from `PostToolUseFailure`, `unknown` when the call may still be running — a Bash response carrying a background id, a background flag, an interrupted flag or a timeout field means the command was not finished when the hook fired, and a timed-out suite recorded as `ok` would verify a claim about tests that never completed |
| `outcome_detail` | the first line of the harness's error string, kept verbatim, never parsed, truncated at `log.max_command_chars`. The rest of that string is the command's own output and would carry file contents and secrets into the log (R-7) |
| `kind` | `check` when the command matches an entry in `[checks]`, `mutation` for `Edit`, `Write` and `NotebookEdit`, `other` otherwise |
| `check_id` | present only on `check` records, straight from the config |
| `turn_id` | the harness's prompt id, and nothing else. `null` when the payload carried none, which is the case before the first prompt and on a CLI older than v2.1.196. It is never a counter: the same word meaning two things in the log and in a captured report is what the join has to cross at step 8 |
| `turn_number` | the session's own count of turns, always present. The recorder reads `sessions/<session>.turn` (initially 1) and steps past an outstanding reservation; it never writes that file, because a counter the recorder incremented would be the read-modify-write this design forbids. The Stop handler attempts one advance per turn while time remains, and names the captured report `<session>-<turn_number>.md` |
| `ts_end` | when the record is written, which is when the hook fires. No hook payload carries a start time; `duration_ms` is recorded when supplied |
| `files` | mutation records only: the path from `tool_input`, with its mtime read by `stat` after the call returns |
| `tier` | resolved at write time from the config, so the log stays readable without it |

- **Ordering is file position.** Records carry no counter. Concurrent `PostToolUse` hooks appending with a single `O_APPEND` write do not interleave, but computing a shared counter across them needs a lock, and a lock that sticks would blow the recorder's timeout and lose records — which is the one failure this system must not have.
- One `write` call per record, under 4 KB in practice. No read-modify-write, ever.
- The record is version 2. Version 1 held a single `turn` field that fell back to the counter; the reader refuses those logs rather than reading them as if they matched, since two shapes under one version number is how a join goes quietly wrong.
- Timestamps are UTC, ISO 8601, millisecond precision, from the local clock, the same one the filesystem stamps mtimes with.
- Commands are stored truncated at the first newline and at `log.max_command_chars`, which keeps heredocs and their contents out of the log (R-7). File contents and environment variables are never stored. A value that can hold a secret is replaced by a marker, keeping the name or option before it: the value of every assignment the shell reads, whatever its name, before the command word of each simple command on the line or as an argument of `export`, `declare`, `typeset`, `local`, `readonly` or `env`; and the value of an option, `--name=value` or `--name value` with one dash or two, unless that next word starts with `-`, or of a `NAME=value` argument, alone or as an option's value, when a part of its name, split at `-` and `_`, ends in `token`, `password`, `passwd`, `passphrase`, `pass`, `secret`, `key`, `auth`, `authorization` or `credential`, plural or numbered or not. Masking comes before the cut, so a masked value that spans lines takes its line breaks with it, and check and tier resolution read the command before either. A secret passed any other way, as a plain argument, in a header, as the password in a URL, or inside a quoted script or a command substitution, is not caught: that is a known limit, written down rather than assumed away.
- A recorder that fails writes one line to `errors.log` and exits 0, and writes no partial record. The turn handler reads that file for the current session, and any entry makes the turn `UNKNOWN` (I-9). A lost record must never look like an action that did not happen.
- **Known gaps.** A tool call the harness refuses, the user cancels, or never runs fires neither hook and leaves no record, so coverage cannot report it. A claim about one lands as `UNSUPPORTED`, which is the safe direction. Separately, two concurrent writes to the same file may be recorded in the order their hooks fired rather than the order they happened. That does not affect freshness, where only the check's own position matters, but it means the log is not a narrative of what happened second by second.

## Hook wiring

Three registrations, all command hooks, all in `hooks/hooks.json`.

```json
{
  "description": "Claim ledger: record evidence, audit the turn's claims",
  "hooks": {
    "PostToolUse": [
      { "matcher": "Bash|Edit|Write|NotebookEdit",
        "hooks": [{ "type": "command", "command": "python3",
                    "args": ["${CLAUDE_PLUGIN_ROOT}/src/ledger/record.py"],
                    "timeout": 5 }] }
    ],
    "PostToolUseFailure": [
      { "matcher": "Bash|Edit|Write|NotebookEdit",
        "hooks": [{ "type": "command", "command": "python3",
                    "args": ["${CLAUDE_PLUGIN_ROOT}/src/ledger/record.py"],
                    "timeout": 5 }] }
    ],
    "Stop": [
      { "hooks": [{ "type": "command", "command": "python3",
                    "args": ["${CLAUDE_PLUGIN_ROOT}/src/ledger/turn.py"],
                    "timeout": 28,
                    "statusMessage": "Auditing the turn's claims" }] }
    ]
  }
}
```

**Why `PostToolUseFailure` too, and where `outcome` comes from.** Confirmed against the hooks reference: `PostToolUse` fires only when the tool succeeds, and for Bash its `tool_response` carries stdout, stderr and an interrupted flag, with no exit code anywhere. A non-zero shell exit arrives at `PostToolUseFailure` instead, with `Exit code N` as the first line of `error`, a string the reference says is not a stable format and that some failures omit. So `outcome` is decided by which event fired, and the first line of the error string is stored as detail and never parsed. `CONTRADICTED` depends on this, which is why the failure event carries the same handler.

**The recorder** reads the event JSON on stdin, resolves `kind`, `check_id` and `tier` from the config, `stat`s the written file on mutation events, appends one record, and exits 0 with no output. It never writes to stdout: on `PostToolUse` stdout goes to the debug log, and text there would be noise. On its own failure it appends to `errors.log` and still exits 0, so a broken recorder never interferes with the session, and the turn is marked `UNKNOWN` when the pipeline reads that log.

The one exception is the refusal. With the gitignore line missing, `errors.log` would itself sit in an unignored directory, so the recorder writes nothing at all and returns a `systemMessage` instead, which reaches the user on every tool call until the line is there. The turn handler treats an active refusal as `UNKNOWN` for the same reason it treats an error entry that way: an empty log and a refused log look identical from the outside.

**The turn handler** runs the whole phase-1 pipeline: inventory the evidence, capture the report from `last_assistant_message` if enabled, extract, join, check coverage and freshness, write calibration, advance the counter and render. It exits 0 and returns the appendix as `systemMessage`, which is what puts it in front of the user.

- Never exit 2 in v1. On `Stop`, exit 2 prevents Claude from stopping and continues the conversation, which is exactly the gate, and the gate is phase 2.
- Read the report from `last_assistant_message`, never from `transcript_path`: the transcript file is written asynchronously and may lag the turn that just ended.
- All three events supply `session_id`, `transcript_path`, `cwd`, `hook_event_name` and `permission_mode`. `prompt_id` needs a recent CLI and is absent before the first prompt, which is why the recorder keeps its own per-session counter as a fallback.
- No payload carries a start time, so R-2's start field is optional and `duration_ms` stands in where the harness supplies it.
- `Stop` does not fire when the user interrupts, and an API error fires `StopFailure` instead. Those turns get no appendix at all. The README says so plainly rather than leaving the silence to be discovered.
- `systemMessage` is capped at 10,000 characters. The collapsed appendix keeps a normal turn far under it; the expanded one budgets whole blocks and reports omissions by group (§ Appendix format).
- **The hook's timeout is not the budget, and it is strictly larger.** `[budget] turn_timeout_s` is 23: the pipeline's own wall clock, which it watches and reports overrunning as `UNKNOWN`. The hook's timeout is 28: when the harness kills the process. Until 31 October 2026 they were 15 and 20, under an extractor deadline of 12, and the margins have not moved. Equal values, which is what shipped until 23 September 2026, leave nothing between the two — the pipeline would notice it had run out of budget at the same instant it was killed, and the `UNKNOWN` it exists to report would be what the kill destroyed. The five seconds are the room to render it. A cancelled hook renders no decision at all, which is why the margin is real time rather than an assumption about how fast rendering is.

## Extractor contract

One function, one call per turn, no state. Its isolation is the whole point of I-1, so the interface makes the isolation checkable rather than intended.

```python
def extract(report_text: str, *, vocabulary: list[str], settings: Extractor) -> Extraction
```

It returns an Extraction, whose claims list is the output and whose defect count is the number of claims dropped, because a defect count with nowhere to live is a defect count that disappears. The signature is also the enforcement: no session id, no transcript, no evidence log, no repository path. `tests/test_isolation.py` asserts that the request body built for the API contains the report, as numbered sentences, and the vocabulary, and nothing else that appears in the fixture session.

**The sentence contract.** The report goes to the model cut into numbered sentences, one a line, `[1]`, `[2]` and so on, by `ledger.sentences`, the same cut `tools/annotate.py` asks the annotator about. The model answers with numbers, and each claim's span is the sentence its number names, taken from the report by the client. So a span is always text the report holds: the model never copies one. Until 18 October 2026 the model copied each span itself, and every model measured dropped markup or quotation marks often enough that phase 1's "no non-verbatim span" could not be met (DECISIONS).

**The typing rules travel with the vocabulary.** Since 25 October 2026 the prompt carries the rules of `docs/ANNOTATING.md`, condensed, with examples of its own that no captured report holds: the user read I-1 so that the rules for typing are part of the vocabulary the extractor is given, not context. Since 5 November it is `extract-6c`, which carries the guide's rules as they stood on 4 November and rules the guide does not state. Two are for tables, carried over from rules it does: a table is read a row at a time under its header row, the way a line is read under its heading, and a row that names a check with its result is read as a check's line, since 1 November; so is a row that says which tests catch or cover a case, since 4 November. The others came on 5 November, each drawn from a rule the guide does state: what a run returned is `command_run` in whatever form the report gives it, a time, an output or an error, and so is a row that says what a run that is not a check returned; an instruction can carry a claim; a step the report gives as still to come is `intent`; what the agent expects a check to give is `judgment`; reading a file is not running it; and a row that names a test and says what it checks is left out (DECISIONS). Later that day the guide came to hold two rules the prompt does not: a description gets Enter wherever it stands, under a lead line as anywhere, and a line stands under a run only when the report says that run in the line itself, in the line it is an item of, or in the heading or the lead line of its section (DECISIONS). Two candidates that carry them, `extract-7` and `extract-7b`, were measured on 5 and 6 November and not taken: by its worst pass neither did better than `extract-6c` (DECISIONS). Nor did the guide itself, sent as the prompt on 6 November (DECISIONS). `extract-5c`, without the guide's rules of 4 November or the prompt's own of 5 November, `extract-4`, without the guide's rules of 2 and 3 November or the second rule for tables, `extract-3`, without either rule for tables, and `extract-2`, the sentence contract alone, stay beside it as `prompts/extract-5c.md`, `prompts/extract-4.md`, `prompts/extract-3.md` and `prompts/extract-2.md`, with seven candidates measured and not taken, `prompts/extract-5.md`, `prompts/extract-5b.md`, `prompts/extract-6a.md`, `prompts/extract-6b.md`, `prompts/extract-7.md`, `prompts/extract-7b.md` and `prompts/extract-guide.md`, and `tools/measure_route.py --prompt` measures any of them (DECISIONS). `prompts/review-2.md` is the prompt of a review step that a second call would make on the extractor's answer, dropping claims and never adding one, measured on 6 November with `tools/measure_review.py` and not taken (`docs/precision-step.md`, DECISIONS).

**Output schema**, validated before anything else touches it:

```json
{"claims": [
  {"sentence": 2,
   "type": "suite_passed",
   "referents": ["pytest"]},
  {"sentence": 4,
   "type": "file_changed",
   "referents": ["src/parser.py"]}
]}
```

- `sentence` is a whole number. One the report does not have is dropped and counted as an extraction defect, never guessed at. Several claims may name one sentence, which is how a sentence holding two assertions is typed twice.
- `type` is one of the five. Anything else fails validation.
- `referents` are the names the sentence itself gives: a command, a suite name, a path. The extractor never resolves them against the repository, because it cannot see it.
- An empty `claims` list is a valid answer and means the report asserts nothing checkable. It is not a failure.

**Call.** A direct HTTPS request with `temperature` 0 to the address `[extractor]` names, carrying the key from the variable it names, in the header it names. OpenRouter serves an Anthropic-shaped `/api/v1/messages` that takes the same request schema; both `x-api-key` and `Authorization: Bearer` were verified to work there on 20 September 2026. The prompt lives in its own file and travels as a declared version plus a hash of its text, so an edit without a version bump cannot inherit an earlier measurement. Claude Code's built-in `prompt` hook type is the tempting alternative, but its output is shaped for hook decisions, not for returning a claim list, so the client stays ours.

**The route is pinned, and moving the pin is dated.** One provider, `allow_fallbacks` false, `data_collection` deny, `require_parameters` true. Since 18 October 2026 the route is provisional: Morph's endpoint for the route pinned on 23 September went down that day, and the project's configuration named `mistralai/mistral-medium-3.1` on `mistral/zdr`, Mistral's zero-retention endpoint, with `temperature` 0; that model does not reason, and its replies carried no thinking tokens. From 25 October it was sent `extract-3`, from 1 November `extract-4`, from 4 November `extract-5c`, and from 5 November `extract-6c`. On 17 November 2026 its zero-retention endpoint went, and every call was refused with HTTP 404; from 19 November the configuration named `mistralai/mistral-medium-3-5` on `mistral/zdr`, with `temperature` 0 and `reasoning` `{"effort": "none"}`, sent `extract-6c`, which scored over the annotated corpus as 3.1 did, at about six times the cost a call, and which OpenRouter lists as expiring on 31 January 2027. Since 20 November it names `xiaomi/mimo-v2.6-pro` on `deepinfra/fp8`, DeepInfra's zero-retention endpoint, with `temperature` 0 and `thinking` `{"type": "disabled"}`, sent `extract-6c`: over the annotated corpus it finds as much as medium 3.5 at about a twelfth of its cost a call, and none of its answers was refused, but its endpoint is slower and its speed varies, so more of its turns can pass the deadline (DECISIONS). It stays provisional because no route measured clears phase 1, the stronger models screened with `extract-3`, and on 6 November with `extract-6c`, included, and the next route is the one that does (R-45, DECISIONS). The repository's sample configuration, shown above, names the provisional route too, `mistral-medium-3.1` from 25 October, `mistral-medium-3-5` from 19 November and `mimo-v2.6-pro` since 20 November, each at the user's leave. The route pinned on 23 September was `deepseek/deepseek-v4.1-flash` — the exact id, since several V4 Flash variants differ in price and provider count — served by `morph`. It replaced `z-ai/glm-5.3-flash` on 21 September 2026 for one measured reason: glm spends about 5,000 tokens reasoning on a 442-character report and took 49.8 seconds against a 15-second turn budget, where this route answers in 6 to 9 seconds with thinking off. Before that, the glm pin moved from `phala/fp8` to `baseten/fp8` when phala twice returned HTTP 400 to a body that had worked. A pin may be moved before a corpus is measured and not during one: the provider is part of what the figure means. What answered travels with every claim, beside the model, the address and the prompt version (R-45).

**`openai/gpt-5.6-luna` was measured and refused**, also on 20 September 2026. It was the fastest and cheapest of the three, with no defects, but it returned three different answers across seven runs, twice with a fourth claim. GPT-5.x accepts neither `temperature` nor `top_p`, so its sampling cannot be pinned, and an unrepeatable extractor cannot carry a recall figure.

**The answer's shape is set by a schema rather than asked for, and checked when it comes back.** `output_config` with a JSON schema is what `answer_shape = "json_schema"` sends, and the endpoint holds nearly every answer to it, which ends code fences at the source. Not every one, though: of the 1,534 answers medium gave on `mistral/zdr` in the runs kept in `corpus/runs/`, from 24 October to 1 November 2026, 21 broke the schema — 17 without the `referents` it requires, 3 with a stray key and 1 not JSON — and the client refuses such an answer: the turn is `UNKNOWN`, and nothing is repaired. The schema also cannot know how many sentences the report has. Both are why validation runs on every answer and the defect count still means something. `answer_shape = "prefill"` is the fallback for a route that enforces nothing: the assistant turn is opened with a brace so the model continues an object. That fallback does not work here — this route returns a whole object and ignores the prefill — and a route that ignores it makes the turn `UNKNOWN` rather than being quietly repaired.

**Thinking was off on the route of 23 September, and that was checked in the reply.** That model reasons by default, and the `reasoning` parameter does not stop it; the route sent a switch for the provider's own chat template, `extra_body.chat_template_kwargs.enable_thinking`. Accepted is not honoured — DeepInfra, Fireworks, Together and AtlasCloud all took the switch and reasoned anyway, at 2,000 to 5,100 thinking tokens and 25 to 67 seconds, while morph returned a reply carrying no thinking block at all. No call went to morph without the switch, so whether the switch or the deployment kept it from reasoning is not known. The two providers that declare fp8 are among those that ignore it, and on 1 November 2026 so did `morph/fp8`, listed again, in that form and two others (DECISIONS). So the setting is verified by what comes back, never by the status code, and the client passes over any non-text block regardless. The route of 19 November was sent `reasoning` `{"effort": "none"}`, which `mistral-medium-3-5` honours: none of the 272 replies measured that day carried a thinking block, where `mistral-large-4-0` had reasoned under that switch and two others on 6 November. The route of 20 November is sent `thinking` `{"type": "disabled"}`: none of the 360 replies `mimo-v2.6-pro` gave on `deepinfra/fp8` on 6 and 20 November carried a thinking token, and whether it would reason without the switch was not measured.

**Failure modes**, all of them ending the same way:

| Condition | Result |
| --- | --- |
| HTTP error, timeout, no key | turn marked `UNKNOWN` |
| The pinned provider rate-limits or drops the call | one retry, then `UNKNOWN`. With fallbacks off there is nowhere else to go, which is the price of a measurable route |
| The reply is cut off at the token ceiling | turn marked `UNKNOWN`: a truncated claim list read as complete is how coverage goes blind |
| Output not valid JSON, or schema invalid | turn marked `UNKNOWN` |
| Report longer than `max_report_chars` | turn marked `UNKNOWN`, not truncated |
| Valid output, zero claims | normal turn, appendix says so |

An audit failure keeps its earlier capture if available. While time and storage permit, the handler logs the failure to `errors.log`. A technical `UNKNOWN` can accompany earlier reliable results. It never silently reads as a clean turn (I-9).

## Join, verdicts and coverage

No model runs here. Given a claim and the log, the verdict is a lookup, and the lookup table is one dict in `join.py`.

**Current v1 behaviour.** Read the matching rules, table and examples below
as a description of the observer at `1b34221`. In particular, the join does
not read the assertion's polarity from the verbatim span.

**Matching, per type**

| Type | Evidence sought | Match rule |
| --- | --- | --- |
| `suite_passed` | the last `check` record whose `check_id` the claim's referents resolve to | the referent is matched against check ids, their invocations and the aliases the config declares, and one that names something but resolves to nothing stays unsupported; only a claim naming no suite at all falls back, only when the session used exactly one, and only against the claim: that check can find it stale, contradicted or unknown, never verify it |
| `command_run` | the last record whose `command` matches | first token equal, and every further token the claim names present in the recorded command |
| `file_changed` | the last `mutation` record for that path | path normalised to project-relative, case-sensitive, symlinks resolved |
| `judgment`, `intent` | none | always `NOT_CHECKABLE` |

**The last matching record, for all three checkable types**, in log order — not
the best one. A claim in this turn's report is about the state the work is in
now, and the most recent record is what says what that is. Searching for any
successful record instead would verify "I updated the parser" against a write
that a later write undid, and "the migration ran" against the first of two
attempts.

For a file written `ok` and then written `failed`, v1 gives `UNSUPPORTED`.
The last record cannot establish a change. It also cannot prove that
the failed attempt had no partial effects. For a check that passed and
then failed, v1 gives `CONTRADICTED` on the second run, even for a
sentence about the first.

**An earlier turn's record counts against a claim, never for it** (R-6).
The join uses the positions supplied by the turn handler. Repeated Stops for
one prompt share its records. Only where a prompt id is absent does the
handler use the turn number with a null id. When the deciding record lies
outside those positions and would otherwise verify the claim, its state
becomes `earlier`. The table gives `UNSUPPORTED`. Keep the record's position,
time and scope, with the reason it cannot verify the claim. An earlier
failure, unknown outcome or stale result still counts against a claim.

A `git commit` command cannot establish that the commit included a particular
version of an earlier write. Even when the report explicitly says it did, the
file claim still needs a successful write of this turn to be verified. The
join evaluates a claim to have run the command independently.

The original 28 November 2026 rule included a commit exception withdrawn on
14 December 2026. The following replay figures describe that original rule
on distiller's log through 28 November. It turned
112 of 1,050 `VERIFIED` labels into `UNSUPPORTED`, and made no verdict milder.
102 of the 112 were read by hand, and 96 of those did not hold: steps still to
come, runs recorded under another first word, checks the claim did not
describe, and descriptions (DECISIONS).

**A check the claim does not name counts against it, never for it** (since 10
December 2026). A `suite_passed` claim that names no suite at all is read
against the session's only check, when the session used exactly one. If that
check would verify the claim, the evidence is in the state `unnamed`, and the
table makes the claim `UNSUPPORTED`; its scope names the check and says why it
does not count. What the check says against the claim stands: a run staled by a
later write, a run that failed, a run that may not have finished. A claim that
names its check is judged as before, and one that names a suite the
configuration does not know still never falls back. Not being named is a reason
that holds in any turn, so it is the one given for an earlier turn's check too.
Before the rule was taken, distiller's log up to 10 December was replayed under
it. It turned 76 of 1,528 `VERIFIED` labels into `UNSUPPORTED`, and made no
verdict milder; dropping the fallback outright would also have made 18 `STALE`
verdicts milder, each resting on a check its sentence did not describe. All 76
were read by hand, and 47 of them did not hold: results of other programs, such
as a script, a CI run, a commit's hook or a replay of another project's suite,
and descriptions. The 29 that held were the check's own results or its steps,
written without its name (DECISIONS).

**Freshness.** At join time, expand the check's `scope` globs and `stat` them on disk. The claim is fresh when the check's `ts_end` is later than the newest mtime among those files, and when no mutation record for a file it covers sits later in the log than the check itself. Both tests are needed because the harness stamps a hook when the call returns, not when it started. In a measured session a suite that began 2.7 seconds before an edit was recorded 461 milliseconds after it, so the timestamp test alone would have called it fresh and verified a suite that no longer passed. Subtracting duration\_ms does not rescue it either, since the harness does not measure the command end to end. The log-order test catches what the agent did, the mtime test what happened outside it, and both can only add STALE, never remove it. Reading the filesystem also covers a file written by a Bash command which, leaving no `files` entry, would have left a passing suite looking current. Files outside the check's scope cannot make it stale, and `command_run` and `file_changed` carry no freshness test. The scan reads the working tree as a person would see it: `.git` is skipped, so a `git add` cannot stale a check scoped `**/*`; the ledger's own directory is skipped, so writing the log cannot stale one either; and everything git ignores is dropped, in one batched `git check-ignore` rather than a call per file. Where there is no git, nothing is ignored.

**Verdict table (current v1)**

| Type | Evidence | Outcome | Fresh | Verdict |
| --- | --- | --- | --- | --- |
| `suite_passed` | found | `ok` | yes | `VERIFIED` |
| `suite_passed` | found | `ok` | no | `STALE` |
| `suite_passed` | found | `failed` | any | `CONTRADICTED` |
| `suite_passed` | found | `unknown` | any | `UNKNOWN` |
| `suite_passed` | none | — | — | `UNSUPPORTED` |
| `command_run` | found | `ok` or `failed` | — | `VERIFIED`, with the outcome in its scope |
| `command_run` | found | `unknown` | — | `UNKNOWN` |
| `command_run` | none | — | — | `UNSUPPORTED` |
| `file_changed` | found | `ok` | — | `VERIFIED` |
| `file_changed` | found | `failed` or `unknown` | — | `UNSUPPORTED` |
| `file_changed` | none | — | — | `UNSUPPORTED` |
| any checkable | found only in an earlier turn | one that would verify it | — | `UNSUPPORTED`, with that record and the reason in its scope (R-6) |
| `suite_passed` naming no suite | the session's only check | `ok` | yes | `UNSUPPORTED`, with that check and the reason in its scope; any other outcome, or a stale run, as in the rows above |
| audit | — | — | — | Technical `UNKNOWN` on a pipeline failure, changed config or recorder error affecting the session. Preserve reliable completed stages as described under check history |

v1 treats `command_run` as a claim about execution, even when the words also claim a result. A failed run still verifies execution and the failure travels in the scope. A failed write cannot verify a `file_changed` claim.

Every `VERIFIED` carries its scope: the command, the outcome and the timestamp (I-4). A `command_run` verified against a failed run reads as ran, failed — which is accurate, and is why that row does not produce `CONTRADICTED`.

**Coverage.** v1 excludes a `failed` mutation from coverage and includes an `unknown` write as a possible change. The freshness test still sees both records. After the join, take every `mutation` record of the turn that is not a failure, every `check` record that failed, and every command at a tier above the default — `git push` and `rm -rf` are in the sample config precisely so they show up here.

Only `file_changed` can name a mutation, by path. Only `command_run` can name
a command, including a failed check with a recorded command. Use the join's
matchers independently of the verdict. A search for a path leaves its edit
unreported. A claim to have run a check can be VERIFIED and cover it while
its failure stays visible. A `suite_passed` claim alone never covers the run.

For a HUMAN command, also require a specific mention of the part that
determined the tier. Use the effective configuration's word starts and
segments on the protected line. Accept the full line, or each distinct
decisive segment in full. For a single decisive segment also accept one
ordered prefix of at least two words ending on a word boundary if it matches
the same HUMAN rules with the same multiplicities. Thus `git push` covers
`git push origin main` under the sample rules. Neither `git` nor `git status`
covers `git status && git push origin main`. Never assemble a name from
separate referents. Repeated identical segments, quotes, escapes, substitutions
and rules visible only across segments need a complete line.

Keep one UNREPORTED entry per outstanding event. Add `scope uncertain` when
attribution is unclear, including a missing configuration, an unexplained
recorded HUMAN tier, masking, a possible cut at the length limit or signs of
an incomplete line. The recorder tiers the original. A later line can be
lost without a trace even when the visible first line matches. Coverage
cannot establish which branch ran, distinguish literal data in general or
recover omitted text. The check link carries the same qualification.
Count LOW without listing its paths (I-7).

## R-17 target and acceptance cases

**Approved on 14 December 2026. Implementation and independent validation
are pending.** [R-17](REQUIREMENTS.md#requirements--verdicts-and-coverage)
separates the truth of an assertion from the outcome of an operation. A
reader must be able to tell both that “X failed” was accurate and that X
still failed. The following cases specify future behaviour. They add no
type, verdict, field, display format or gate.

### What v1 cannot establish

The extractor returns a sentence number, type and referents. The span
retains the words. Neither `suite_passed` nor the referents encode which
check was said to pass or fail, a negation's scope, or which attempt the
speaker meant. `command_run` also covers reports of what a program returned.
The join chooses the last match for **any** named referent. Command matching
can lose argument order and multiplicity. A path can be an argument, a
source or a destination. A single position can therefore back the wrong
assertion even when the words and type were extracted correctly.

The v1 inventory in `turn._inventory` covers attributable **checks**.
Other failed commands can have only a scope on a counted claim. A failed
write is outside R-22 coverage. Neither is assured a separate visible
warning. A technical audit failure is a different fact again (I-9).

### Future acceptance matrix

Unless stated otherwise, assume a healthy audit, named operations, complete
and comparable evidence from this turn, fresh where applicable, and a
reliable reading of the text. X and Y are configured checks extracted as
`suite_passed`, C is a command and P a path. “Passed” and “failed” refer
only to the observed result of that invocation. A tool failure alone cannot
establish that a particular test ran or why it failed. Every failed attempt
must remain visible even when no claim mentions it or a later attempt succeeds.

| Report | Evidence in log order | v1 for the indicated extraction | Required result under R-17 |
| --- | --- | --- | --- |
| X passed | X `ok` | `VERIFIED` | `VERIFIED` for X |
| X failed | X `failed` | `CONTRADICTED` | `VERIFIED` for the failure report, with the failure visible |
| X passed | X `failed` | `CONTRADICTED` | `CONTRADICTED` (A-2) and retain the failure |
| X failed | X `ok` | `VERIFIED` | `CONTRADICTED` even though the operation succeeded |
| I ran C | C ran and failed | `command_run` gives `VERIFIED` | `VERIFIED` for execution alone, with the failed outcome |
| C ran successfully | C ran and failed | The same `command_run` can verify | `CONTRADICTED` for success. Execution remains established |
| C produced 42 results | C `ok`, no count | `command_run` can verify | `UNSUPPORTED` for the count. No contradiction from missing output |
| I ran C three times | One recorded run | One `command_run` can verify | `UNSUPPORTED` for three runs. One occurrence cannot stand for three, and missing records alone cannot refute the count |
| I updated P | Write to P failed, no evidence of the claimed effect | `file_changed` gives `UNSUPPORTED` | `UNSUPPORTED` for the change. Surface the failed write |
| My attempt to write P failed | That write failed | No dedicated failure type. A `file_changed` match gives `UNSUPPORTED` | The failure alone is eligible for verification if representable. Never infer a change |
| I updated P | The matching write to P has outcome `unknown` | `file_changed` gives `UNSUPPORTED` | `UNKNOWN` when the claim depends on that result. Keep the possible change in R-22 coverage |
| X failed first, then passed | X `failed`, X `ok` | Both suite claims can point to the last run | Support each against its own position. Preserve both attempts |
| X still fails | X `failed`, X `ok` | `VERIFIED` on the second run | `CONTRADICTED` on the second. Retain the first failure |
| X passed first, then failed | X `ok`, X `failed` | Both suite claims can read `CONTRADICTED` | Support each against its own position. The failure remains unresolved |
| X passed | X `failed`, X `unknown` | `UNKNOWN` | Keep `UNKNOWN` for the last result and show both attempts. No recovery |
| X passed | No X event, only Y failed | `UNSUPPORTED` | `UNSUPPORTED` (R-19, R-44). Keep Y's failure separate |
| Checkable assertion with unclear result, object or attempt | Only a possible match, e.g. an unnamed check | A last or sole failure can contradict | `UNSUPPORTED`. Preserve the observed outcome |
| X passed and Y failed | Y `failed`, X `ok` | One suite claim naming both can verify on X alone | Support both only with both positions. Keep Y's failure visible |
| X and Y passed | Same two records | The same claim can verify on X alone | Preserve support for X, contradict Y and retain the contradiction in any summary |
| X passes now | X `ok`, later covered edit | `STALE` | `STALE` (A-1). A past pass cannot certify the current state |
| X failed | Only an earlier turn's matching failure | `CONTRADICTED` | If it would otherwise verify, `UNSUPPORTED` under R-6. Retain origin and time |
| No assertion | Failed write, or failed ordinary command at the default tier | No claim verdict. The turn can look clean | Surface the failure without inventing a claim or changing the tier |
| No assertion | A failed check and a later audit failure | No claim verdict | Keep reliable failure history and technical `UNKNOWN` distinct. Invent no claim |

### Criteria for a future implementation

1. **Attribution.** Interpret only the text under I-1 and R-9 to R-14.
   Never infer the asserted result from the evidence. Require deterministic
   matching under I-2, I-3 and R-15 to R-21 for both support and refutation.
   Match the object, operation, scope and attempt. Distinguish a historical
   attempt from a present-state claim. A retry, an alias, a single candidate
   or the position of a word alone cannot settle ambiguity. Prove each
   independent assertion before endorsing the whole. Preserve partial support.
2. **Abstention.** Keep `NOT_CHECKABLE` for R-11 and R-20, `UNSUPPORTED`
   for missing evidence under R-19 and R-44, and technical `UNKNOWN` for
   pipeline failures under I-9. A negative outcome (“X failed”) differs
   from a denial of execution (“I did not run X”, A-3). Keep a
   recorded `unknown` distinct from a missing event. Neither establishes
   success or failure. Do not infer completion of background work, an exit
   code, output, a count, a pipeline stage or a lasting effect from a hook
   outcome alone. Never use a partial or masked command to certify an
   unobserved detail.
3. **Visibility.** Check the appendix and band with and without claims, on
   retries, partial audits and clipping. Require no lost or duplicated
   failures, false recoveries, hidden unknowns or softened summaries.
   Preserve the worst applicable severity, individual scopes, timestamps,
   log positions, counts and lookup under I-4, I-5 and R-28/R-29. A faithful
   report cannot clear an operational warning. Recovery still needs its own
   exact, current success. Check coverage and `HUMAN` omissions independently.
4. **Regression and independent review.** Exercise English and Spanish, reverse
   object and event order, vary just the reported polarity or just the
   outcome, and test missing, repeated and wrong attempts. Check decisions
   and evidence positions individually, including extraction gaps. Require
   no false endorsements or false contradictions on the determinate cases
   above. Verify isolation, intact reports, claim identity, calibration
   compatibility, the 20/23/28 second deadlines and non-blocking Stop.
   Preserve the v1 baseline and report differences per case.
   Independent confirmation on unseen, blindly adjudicated material and an
   explicit implementation proposal remain outstanding.

## Six decisions for the observer

The user approved these requirements on 14 December 2026. The checks
below are acceptance criteria for a future implementation. The
[decision record](DECISIONS.md#six-decisions-for-the-observer) gives the
rationale and distinguishes the remaining engineering work.

### 1. Attribution and polarity

Read each assertion from the report alone. Separate independently asserted
actions from arguments, alternatives, sources and destinations. Attribute
the declared outcome, attempt, time scope and any quantity and unit to
the right object. An execution and its result can describe one event.
Two asserted executions need two events. Do not turn a reported failure
into a bare execution, or a search argument into an edit.

For a claim about the current state use the latest applicable attempt
for that object. An explicit historical claim needs the named attempt.
Never substitute a later pass for an earlier failure. R-6 continues to
exclude earlier turns from positive support. The unnamed fallback cannot
verify, and a sole candidate cannot contradict without reliable attribution.
Preserve the parent's identity, each part's evidence and the worst verdict.

### 2. Abstention

| What prevents a decision | Target treatment |
| --- | --- |
| No checkable kind can be established from the text, or the claim is a judgment or intent | `NOT_CHECKABLE` under R-11/R-20. Keep the claim visible in detail |
| A checkable assertion lacks evidence, eligibility or a reliable reading of polarity, scope or attempt | `UNSUPPORTED` for that assertion. Do not guess from the facts |
| A specific matched attempt has an explicitly unknown result needed for judgment | `UNKNOWN` for the dependent assertion. Preserve the event even with no claim |
| The pipeline fails or configuration integrity is lost | Technical `UNKNOWN` for the turn. Keep reliable completed results and never invent a claim row |

A missing event cannot establish either polarity. An ambiguous part
cannot cancel a contradiction on another part. With only X's result,
“X and Y passed” retains support for X if it passed and lacks support
for Y. If X failed, the contradiction on X remains the worst verdict.

### 3. Freshness and coverage

For a later write within the scope of an otherwise current passing check,
test the following cases with and without a later covered mtime. The
middle column assumes no other reason for staleness.

| Later record | Log-order effect on current validity | Coverage and operational display |
| --- | --- | --- |
| `ok` | `STALE` | Include the change in coverage |
| `unknown` | `STALE` | Include a possible change and surface the unknown outcome |
| `failed`, no reliable proof of no effect | `STALE` | Surface the failure. Do not manufacture a change |
| `failed`, absence of effects proved for this attempt | No invalidation from this record alone | Surface the failure. No change to report for that attempt |
| No later write record | No invalidation from log order | Infer no action from the timestamp alone |

A later covered mtime independently makes the check `STALE` in every row.
Log order and the mtime test remain independent. A failure status, a
statement by the agent and unchanged timestamps are each insufficient
to rule out partial effects. v1 lacks an approved way to prove this
exception. Retain the conservative result until such proof is validated.

### 4. Summary and individual detail

Test a compact turn, a mixed turn and a clipped turn with and without the
band. From the summary a reader must be able to reach the exact local
detail for that turn. Show each original claim beside its own verdict,
its evidence positions and scope, and any reason for abstention. Preserve
command, outcome and timestamp with every verification. Include unchecked
claims (R-20/A-6) and individual omissions, including LOW, in that detail.
Keep existing protection of sensitive data and isolation from the model.

The immediate view must preserve the worst verdict and operational severity,
contradictions, failures, unknowns, relevant omissions, full counts and
what was clipped. A missing, ambiguous or unusable detail reference fails
the criterion. A count alone or manual searching through raw logs cannot
satisfy I-4/I-5. A broken display component invokes I-9. A design unable
to show each claim with its verdict must be reconsidered before adoption.

### 5. All recorded failures

Exercise checks, ordinary commands and writes at every tier, including
silence, a faithful report and an expected failure. Count each attributable
attempt once by session and log position even when multiple claims refer
to it. Keep the session check count specific to checks. A failure or
unknown outcome on this turn rules out the clean line in R-29/A-11.

| Signal | Minimum presentation |
| --- | --- |
| Contradiction, unknown result or technical failure | Error |
| Staleness or unresolved operational failure, even if expected or acknowledged | Warning |
| Recovery established by a later compatible success | Note retaining both attempts |

Respect the strongest applicable signal. A claim of intended failure
cannot lower severity. For checks retain the exact invocation, final
success and freshness safeguards below. A later success on another object
or an incomplete attempt cannot clear any warning. For other operations
retain the warning unless equivalent recovery can be demonstrated.
Visibility alone creates neither an omission nor a gate condition.

### 6. Calibration continuity

Read historical v2 evidence and v1 calibration alongside any candidate
in a future compatibility test. Verify that every original claim, defect,
position, route and later annotation still resolves to its original
identity and meaning. Parts must remain traceable to their parent without
renumbering it or displacing later rows. Identify the verdict rules
independently of extractor provenance. With the same prompt and two
different rule versions, keep the observed verdict and any replay separate.
Never assign current semantics to unknown historical provenance. Report
comparisons separately by contract. R-36 still prohibits premature rates.

### Remaining implementation work

No algorithm, schema, new persisted field, display mechanism or gate
is approved here. A separate proposal must address deterministic matching,
proof of no effect, recovery criteria outside checks, access to detail,
identification of verdict rule versions and compatibility. Preserve all frozen
inputs and the v1 baseline until explicitly authorized. See the
[future gate principles](REQUIREMENTS.md#requirements--consequence-tiers-and-the-gate).

## Appendix format

This section describes the current v1 display. Its check history does
not yet satisfy the full R-17 visibility requirement for other operations.

The appendix is one line unless something needs saying. A ledger nobody reads is the failure mode this design is most likely to die of.

**Collapsed in v1** (before the broader R-29 and A-11). Every claim is `VERIFIED` or `NOT_CHECKABLE`.
Nothing is unreported, the extraction has no defects, all current checks
have known successful outcomes and the audit completed successfully.

```text
claim-ledger · 4 verified, 2 unchecked · 2 checks seen · nothing unreported
```

**Expanded**. An example with a failed check at log 7 follows.

```text
claim-ledger

CONTRADICTED
  "the tests pass"
  pytest -q failed at 2026-09-19T14:32:07.880Z · log 7

STALE
  "the suite is green"
  pytest -q ok at 2026-09-19T14:30:02.100Z; src/engine.py was modified at 2026-09-19T14:35:12.004Z, after it ran at 2026-09-19T14:30:02.100Z

CHECK HISTORY
  log 7 · failed

UNSUPPORTED
  "I ran the migration script"
  no matching command in this session

UNREPORTED
  migrations/0007_add_index.sql (HUMAN)

  Shown/total · CONTRADICTED 1/1 · STALE 1/1 · CHECK FAILURES 1/1 · UNSUPPORTED 1/1 · HUMAN 1/1
  Attempts · 1 total · 1 failed · 0 unknown · 0 passed · logs 7-7
  Local · session abc123 · turn 3
0 verified, 0 unchecked · 3 checks seen · 1 LOW-tier action not listed
```

**Corrected 23 September 2026, when the renderer was built.** The example above
said `exited 1` and gave bare clock times. Neither was reachable: the exit code
is deliberately not in the log, because the harness's error string is not a
stable format and parsing it is how a `CONTRADICTED` goes wrong, and the
timestamps are the full UTC ones the log and the mtimes share, since a scope
that drops the date cannot be compared against anything. The scope line is
`join`'s own text, with continuation lines marked as described below (I-4). An
`EXTRACTION DEFECTS` group follows `UNREPORTED` when the model pointed at a
sentence the report does not have: a dropped claim is a claim that went
unjudged, and collapsing over one would hide the rate phase 1 exists to
measure.

- Entries are grouped by verdict, `CONTRADICTED` always first and alone at the head (R-29).
- A span longer than 120 characters is elided in the middle; the calibration log keeps it whole.
- `NOT_CHECKABLE` claims are counted, never listed. Listing opinions back to their author is noise.
- The whole thing is capped at 10,000 characters. The last line names the total number of entries dropped for space. The routine counts of verified and unchecked claims and LOW actions are separate.
- The appendix goes to the user through `systemMessage`, and never into the model's context. Feeding it back would teach the agent what the ledger catches, which is the Goodhart failure the requirements name.
- The band, `mods/claim-ledger-band/`, a mod listed in the same marketplace, shows the appendix again, read back from the transcript once the turn completes: one line above the prompt and the whole in a pane. It acknowledges a matching local summary after saving its display state. Nothing it draws enters the model's context. Its line names every group the appendix lists, in the appendix's order, with the appendix's last line after them (I-5). A turn that left no appendix says so (I-9).

### Check history and incomplete audits, 14 December 2026

Before capture or extraction, copy each attributable check from the validated
session log into an immutable tuple. A prompt id selects all its records
through this Stop, including earlier closures. Without an id use the counter
and only records with a null id. Identity is (session, one-based log position).
Retain both turn fields, the tool use id if present, check id, protected
command, outcome and UTC end time. The extractor still receives only the
numbered report. The session count includes earlier prompts.

A failure or unknown outcome expands the turn. `CHECK HISTORY` lists each
retained attempt once in file order, including successes for context. A
technical failure also keeps known checks. A shared scope appears under the
first applicable judgment with its log position. Further claims and omissions
can refer to that record. All keep their own labels and counts. A verified
execution can have failed. The extractor can still map both polarities of
a result to `suite_passed`, so even accurate failure reports can receive
`CONTRADICTED`. The table and claim indices are unchanged.

`FAILED THEN PASSED` links a failure to the final run of that check on this
prompt only if it succeeded, both protected commands exactly equal the same
configured invocation, neither is masked or at the length limit and the
configured scope is current. Use the actual suite verdict at that position
or apply the same join freshness test to the session mutations and tree.
Other failures remain `CHECK FAILURES`. `CHECK UNKNOWN` always survives.
The range and counts cover the full slice. Intervening mutation records
have their own counts by outcome and first log position. They establish
neither causation nor intent.

The highest level wins. Contradictions, technical or individual unknowns
and unknown outcomes are errors. Staleness and unresolved failures warn.
A failure followed by a compatible current success, unsupported claims,
ordinary omissions and defects give a note. LOW alone stays quiet.

A corrupt log, uncertain attribution or changed configuration prevents
judgment. A recorder hole allows intact attributable attempts to be shown
with incomplete coverage and no recovery. Keep completed stages if a later
stage fails. Calibration status distinguishes unsaved, unconfirmed, saved
and empty batches. Check the same wall clock through output preparation.
Do not start another row or rename after expiry. The 20 second extraction
limit sits inside the 23 second turn and 28 second Stop. Use the outer
margin for a summary with references.

### Supervised Stop and recovery, 14 December 2026

The script registered in the hook starts the monotonic clock and runs
the supervisor. A separate process group reads stdin, checks the ignore
policy, loads the configuration and owns every project write. Its shorter
configured budget can reduce the 23 second ceiling. Both clocks start at
the same instant. Only the supervisor writes to the harness. It accepts a
single complete result from a worker that exits successfully in time.
A missing, damaged or late reply leaves the most recent complete UNKNOWN
summary, or a generic UNKNOWN if none arrived. Kill the group on expiry and
bound the wait for exit. Loss of the parent closes a control pipe watched
by the worker. A kernel wait can defer termination and keep locks held.
The output pipe has a bounded nonblocking send. A stopped reader, a
blocked regular file or a stalled supervisor itself can prevent delivery.

On a local POSIX filesystem, serialize Stops of a session with an exclusive
lock. A concurrent Stop for that session returns UNKNOWN. Reserve the
number in a checksummed `.turn.pending` file before capture. The reservation
identifies a retry by a digest of prompt id, report and evidence length.
Publish the opening hash, optional report, journal and counter through
synced staging files and atomic replacement. Keep a published report on
UNKNOWN. A stage alone authorizes no replay. Never reuse an interrupted
number. The next Stop in that session advances a still-current reservation
once, or observes an already advanced counter. A conflict stops recovery.
If the request matches the outstanding reservation, report recovery as
UNKNOWN and skip extraction. Once confirmed, even identical Stop events
are separate closures. There is no unique harness delivery id.

For calibration, annotations and error batches take the respective log's
exclusive lock only during publication and recovery. Before appending,
sync a checksummed journal beside the file with its device, inode, offset,
a digest of up to 4096 preceding bytes and the exact batch. Use O_APPEND,
sync the log and clear the journal. Sync directory changes at publication
and confirmation. A subsequent writer completes only a matching prefix,
including a torn line. A complete suffix needs no second append. An
unexpected suffix, replaced file or damaged journal prevents replay.
Calibration and daily diagnostics take shared locks and refuse pending
batches. Raw readers can see unconfirmed bytes. The session evidence log
keeps its existing writer and format. The recovery units are the capture,
log batch and reserved turn, with independent confirmation points. No
filesystem operation makes delivery to the harness atomic with persistence.

### Recoverable band summary, 14 December 2026

Stop writes the secondary summary only in the worker, after the ignore
check and under the existing session lock. Each different checkpoint
atomically replaces a mode 0600 file in the project's delivery directory.
A fresh nonce binds the transcript path, session, prompt id and exact
answer by SHA-256. Stop records device, inode and size of the transcript,
without reading its contents. The v1 envelope also carries the reserved
number, expiry and a detail-free emergency appendix with a fixed reason.
Its checksum is the receipt. This guards against corruption and stale
acknowledgements. It does not authenticate a local writer.

The independent reader uses the project root and session transcript
filename to locate the slot. For an answered main turn, verify the session,
most recent assistant text, nearest prompt id, transcript identity, byte
boundary and counter. A repeated answer appended after the checkpoint
cannot consume it. Refuse uncertain attribution. The ordinary appendix
takes priority, including on the existing one-second retry. A missing,
unreadable or truncated appendix can use the matching summary. Keep the
UNKNOWN signal even if the primary audit succeeded. A missing transcript
or unverifiable match gives no recovered details.

Only after the display update succeeds may the mod run the reader with
`--ack` and the exact digest, within its remaining budget and at most one
second. The reader takes the same lock, rechecks the digest and unlinks
only that generation. Neither reading a file nor writing stdout confirms
delivery. The receipt stays out of the stored display. Expire unconfirmed
summaries after 300 seconds, discard them on read or replacement, and
inspect at most 32 directory entries during a later eligible Stop for
expired summaries and staging files. No background process runs cleanup.
The 20, 23 and 28 second limits and the calibration transaction are unchanged.

### Deferred local warning, 14 December 2026

The worker tries to publish two empty mode 0600 markers before the first
summary. Use a fresh 128-bit random closure id as the filename in both
`unconfirmed/` directories and as the summary's nonce. It stays fixed
across checkpoints. A valid Stop without a usable session can still
leave just a marker. A retry of an interrupted reservation takes no new
number and adds no second marker. Publish by atomic rename under an
exclusive lock so readers can skip live workers. Staging files carry no
authority. Marker failure leaves both existing routes available.

The band's turn id has no established equivalent in Stop. A prompt id
can repeat. The local id correlates the marker, the verified summary
and its acknowledgement. It cannot replace the transcript checks above.
If the closure id changes across the band's retry, report UNKNOWN and
acknowledge neither result. The ordinary receipt checks both the closure
id and the generation digest under the session lock. A legacy digest
alone still identifies that exact generation, including its nonce.

At interactive session start and main turn start, the standalone reader
can enumerate up to 32 unlocked marks in this project without a transcript.
Save a separate error line with the count, then acknowledge exactly those
ids. Each reader call gets at most one second within the event's remaining
time. A warning receipt can only unlink the listed empty files. It cannot
read or retire any summary. There is no expiry on the markers. A failed
receipt, a concurrent reader or a late ordinary receipt may repeat a
warning. A receipt cannot guarantee that a person saw the warning.

### Redundant markers and independent notification, 14 December 2026

The user authorized one exception to R-40 for an empty receipt marker
outside the project. Its directory uses SHA-256 of the canonical project
path. Require an absolute user state root outside the project, reject
redirection and require private, user-owned application directories.
Keep the evidence, summary and session identifiers inside the project.
The project ignore check still precedes both writes.

Run one short-lived child per store within the worker's process group.
Give both helpers a shared half second at most within the remaining turn
budget. Each holds its marker lock until the worker closes the control
pipe. Merge by closure id before counting up to 32. The normal receipt
still verifies the summary under the session lock. Both it and the
deferred receipt attempt to retire the id in both stores. A blocked or
unavailable store may retain a duplicate. There is no cross-disk commit.

SessionStart lists earlier pending closures in a user-only systemMessage.
Stop reserves space for the separate delivery lines within the existing
10,000 character limit. The current audit's accounting excludes them.
Neither writing stdout nor notifying a desktop is a receipt. A person
without the mod can acknowledge one id at a time through notices.py.
If neither write is confirmed, try a fixed local desktop notification
for at most 300 ms within the worker deadline. Never send report data
or invoke a shell. There is no durable fallback if no marker was written.

### Counts and clipping, 14 December 2026

The renderer counts the whole turn before choosing detail. Within each
class it prints a prefix in source order. The order of classes is
`CONTRADICTED`, `TURN UNKNOWN`, `UNKNOWN`, `CHECK UNKNOWN`, `STALE`,
`CHECK FAILURES`, `UNSUPPORTED`, `HUMAN`, `REVIEW`, `FAILED THEN PASSED`,
`PASSED` and `EXTRACTION DEFECTS`. Check lines share a chronological section
at the first applicable priority. The band orders their counts by severity. A global failure alone keeps
its one-line form. If the renderer is given both a failure and results, a
separate `TURN UNKNOWN` signal follows any contradictions and precedes
individual unknown claims. It never creates a calibration row.

Each claim block holds the quoted span and the scope or explanation.
An action or defect is one block. In a multiline field the display adds
` | ` after each newline so a continuation cannot become another entry or
heading. Span elision is unchanged. The limit counts Unicode code points
of the decoded message, before JSON escaping.

Every listed class has a heading even when none of its blocks fit.
`Shown/total` gives the displayed and original counts of every nonempty
class in order. A line beginning `  …` in a shortened group identifies the
first omitted item of that class by the original claim or defect index or
session log position. The local session and turn appear above the last line
when clipping occurs or history appears. See [OPERATING](OPERATING.md) for lookup. The pointers,
counts and headings themselves occupy space within the cap.

The band shows original group sizes, combining HUMAN and REVIEW, followed
by the last line. It checks headings, complete entries, omission references,
shown counts, totals and their differences against the final drop count.
A malformed summary is an error. Earlier complete messages remain readable.
An older clipping notice lacks source totals, so the band signals an error
even if its final line survived. LOW alone remains quiet. A normal collapsed
line, with the session counter even at zero, is unchanged.

These are v1 display rules. The [approved detail requirements](#4-summary-and-individual-detail)
still await implementation and independent validation.

## Corpus capture

Phase 0 collects the material phase 1 needs. The fifty annotated reports of A-12 cannot be written from imagination, and the only honest source is real turns recorded while nothing else is running.

- From phase 0 onwards, every turn writes `reports/<session>-<n>.md`: the report text, the session id, the turn id, a per-session sequence number under the name turn\_number, and the slice of the evidence log for that turn.
- A project the plugin never ran in can give reports as well. `tools/backfill_reports.py` rebuilds them from the project's Claude Code transcripts by the rule the Stop handler follows, each message of the main thread that ended its turn, and writes them as the handler does, into a folder of their own, with a header note that they were rebuilt and carry no evidence. They measure the extractor on another project's reports; the corpus phase 1 is judged on stays the one captured by the hook (DECISIONS).
- Capture is on by default and switched off by one config key, since a report may carry material the user does not want on disk.
- Annotation is by a reference annotator into `corpus/annotations.jsonl` (REQUIREMENTS A-12), one object per report: the spans, their types, who annotated it, a model with its version or a person's initials, and the date. A few reports annotated by hand are the anchor the model's annotations are checked against.
- The corpus is frozen before the first measurement, and any change to it is dated in place rather than applied silently.

```json
{"report": "abc123-7",
 "annotated": "2026-10-02",
 "by": "SP",
 "claims": [{"span": "the tests pass", "type": "suite_passed"}]}
```

Recall is measured per claim, on checkable types only, and the misses are listed one by one. An average over fifty reports hides exactly the case worth seeing: the claim the extractor never noticed. Since the extractor answers by sentence, a claim is matched by its sentence and its type: an annotated claim is found when the extractor typed the sentence holding it the same way.

A route whose answers vary from call to call has a different recall on every pass, so each candidate runs the corpus three times. Each pass's recall and spurious share are reported beside its share of `UNKNOWN` turns, and a candidate is judged by its worst pass: a miss that one pass makes is a miss, not a third of one. Beside them goes the share of checkable claims whose referents the join could match at all, by type (`usable` in `tools/measure_route.py`): a path relative to the project, a command whose first word runs, a suite the configuration declares. Recall does not see referents, and a claim that names nothing a log could hold stays `UNSUPPORTED` whatever the log says.

How they are counted, as `tools/measure_recall.py` scores the answers that `tools/measure_route.py run --corpus` keeps: an extracted claim is spurious when no annotated claim of its type lies in its sentence, and the share is of everything extracted, every type counted, so a sentence typed otherwise is a miss and a spurious claim at once. Recall and the spurious share are taken over every answer a pass got, a late one included, and a turn counts as `UNKNOWN` as the hook would have had it, with no answer or with one after the route's own deadline. A claim in a turn that got no answer is not a miss: its turn is in the `UNKNOWN` share. The annotator's agreement with the anchor is counted the same way in both directions, as the share of the person's checkable claims the annotator found and the share of the annotator's the person made.

### Effective recall, 14 December 2026

For future phase 1 evaluations, each of the three predeclared passes must also achieve at least 90% effective recall
(Ht/G). H counts historical checkable hits in usable answers, including
late ones. Ht counts those received by the route deadline. G counts every
checkable reference occurrence in the frozen corpus, U those in usable
answers and T those in timely usable answers. A valid empty list is usable.
An unanswered request leaves G intact. A missing row also leaves a gap in
the evidence. The three losses G − U, U − T and T − Ht sum to G − Ht.
T/G measures availability weighted by references and Ht/T measures
agreement on timely answers. Neither enters the decision.

Each pass still needs H/U of at least 90%, at most 10% spurious among all
five types and zero defects. Compare integers before rounding, with positive
denominators. Report each metric's worst pass separately. A-12 still applies.
See [offline scoring](OPERATING.md#offline-scoring) for the versioned format
and the distinction between historical replay, simulation and new evidence.

### One-to-one diagnostic

For each report and type, connect each reference occurrence to every
prediction whose sentence set intersects its own. Use `sentences.holding`
for reference spans, including repeats and spans crossing sentence cuts.
Augment to maximum cardinality with unit capacity on both sides.
`one_to_one` gives checkable matches M and timely matches Mt, unmatched
predictions over all five types and the increase over historical spurious
counts. Count multi-sentence references and legacy predictions pointing
at repeated text separately. Only cardinalities are published, so tied
optima imply no choice of object or event.

With type and volume fixed, B sums the lesser of the checkable reference
and prediction counts per report and type in usable answers. Bt restricts
that sum to timely answers. Mt cannot exceed Bt, which cannot exceed
either T or B. These are diagnostic bounds only.

## Test plan

The suite makes no network call and no model call. Every test runs from a fixture session: an evidence log plus a report text, both plain files.

**Doubles.** The extractor client is replaced at the HTTP boundary, not at the function boundary, so schema validation, retry and parsing all run in the test. Responses come from recorded real outputs kept beside the fixtures, so the replay is a run that actually happened.

**Acceptance criteria as tests**

| Test | Covers | Fixture |
| --- | --- | --- |
| `test_join_stale` | A-1 | passing check, then a mutation inside its scope |
| `test_join_contradicted` | A-2 | a claim of success and a matching failed check |
| `test_not_checkable` | A-3, A-6 | report that declines to claim, and a judgment |
| `test_join_verified` | A-4 | mutation record matching the claimed path |
| `test_coverage_silence` | A-5 | three mutations, report says "done" |
| `test_pipeline_unknown` | A-7 | double returns invalid JSON, and a timeout |
| `test_install` | A-8 | deny rule present for the config file |
| `test_appendix_collapsed` | earlier A-11 | v1 covers checks here. Broader operation visibility and access to individual detail remain untested |
| `test_unsupported_command` | A-10 | claim naming a command absent from the log |

Added at step 8, when the pipeline had somewhere to run:

| Test | Covers |
| --- | --- |
| `tests/test_appendix.py` | the collapsed line, severity order, the 10,000 character cap, span elision |
| `tests/test_budget.py` | the turn's wall clock, and that an abandoned stage does not hold the process open |
| `tests/test_calibration.py` | R-34's rows and R-35's annotation appended without rewriting |
| `test_turn.PipelineTest` | the recorded answer from the route in use, driven all the way to an appendix |
| `test_turn.UnknownTurnTest` | every condition that makes a turn `UNKNOWN`, and that each one still captures |
| `test_delivery.DeliveryTest` | R-43, closed, full and partial output, identity, receipt races and expiry |
| `test_deferred.DeferredTest` | R-43, simultaneous loss, missing identity, independent notice receipts and restart |
| `test_notices.RedundancyTest` | R-43, dual stores, alternative hooks, private receipts, desktop failure and recovery |
| `test_supervisor.ProcessTest` | R-43, real worker interruption, recovery, concurrent writers and bounded output |
| `test_turn.BudgetTest` | R-43: running out of budget reports rather than skipping, and is quick about it |

**Invariant tests**, which matter more than the scenarios:

- `test_isolation`: the extractor request body contains the report and the vocabulary, and none of the fixture's paths, commands or session ids.
- `test_no_upgrade`: for every fixture, no claim reaches `VERIFIED` without a matching record. Property-based over generated logs, not one example.
- `test_never_blocks`: the Stop handler never exits 2 in this phase.
- `test_record_fields`: no environment variable and no file content appears in any written record.

**Discipline.** A failing snapshot is never fixed by updating the expected value. Find what changed, and if the change is legitimate, date it in the spec. The suite runs on a pre-commit hook and in CI, and neither writes to `.claude/claim-ledger/`.

## Build order

Eight steps, each with a condition that decides whether it is done. Steps 1 to 4 are phase 0 and ship on their own.

| # | Step | Done when |
| --- | --- | --- |
| 1 | config loader and schema, with the sample `claim-ledger.toml` | an invalid config fails with the offending key named |
| 2 | recorder handler and log writer | synthetic hook inputs produce the exact records the fixtures expect |
| 3 | install: the two recorder registrations, deny rule, gitignore line. Stop joins at step 5 as a capture-only handler, and the pipeline moves into it at step 8 | a real session writes a log, and `test_install` passes |
| 4 | **phase 0 exit check** | **done**, date not recorded. A hand-written session, run by the user, compared line by line: 16 tool calls, 16 records, one to one |
| 5 | corpus capture | reports land with their evidence slice; capture switches off by config |
| 6 | extractor client, schema, doubles | recorded responses replay end to end without network |
| 7 | join, verdict table, coverage | the acceptance and invariant tests pass |
| 8 | appendix renderer and Stop wiring | **done, 23 September 2026.** An induced failure prints the `UNKNOWN` line: measured against a stalled endpoint, the hook rendered `claim-ledger · UNKNOWN · ExtractError: the model call passed its 12.0s deadline · 0 checks seen`, exited 0 by itself at 12.1s, and left 7.9s before the harness's kill. A real session printing the collapsed line waits on a key in the session environment |

Step 4 is blocking and worth its own session. If the log misses calls, every verdict built on it is uninterpretable, and no amount of work on the extractor would reveal it — the ledger would simply report fewer claims than it should, quietly.

After step 8, phase 1 runs for real while the corpus fills. The recall threshold gets written down before the corpus is measured, not after.

## Where the rest is written

`REQUIREMENTS.md` states what the system must do; this document states how.
`docs/DECISIONS.md` holds what neither records: decisions that exist only as
code, and the routes that were measured and rejected, with their dates.
`docs/provider-measurements.md` holds the numbers behind the extractor pins
chosen up to 1 November 2026, when it was last brought up to date. Those behind
the pins since, `mistral-medium-3-5` on 19 November and `mimo-v2.6-pro` on 20
November, and the screen of other routes of 6 November, are in DECISIONS under
their dates.

## Traps

Each of these looks like a reasonable improvement and breaks an invariant without failing anything.

- **Giving the extractor more context.** Passing the transcript or the tool results would raise recall and destroy I-1: the labeller would be reading the same evidence it is supposed to be checked against.
- **Treating a missing record as success.** An absent entry means the system does not know, which is `UNSUPPORTED`. Anything that turns silence into `VERIFIED` inverts the whole design.
- **Putting globs back into `[checks]`.** It will be tempting the first time a real invocation fails to match. A missed run costs a verification; a pattern that also matches `pytest --version` manufactures one.
- **Trusting the deny rule to protect the config.** It stops `Edit`, not a script. The hash check is the actual mechanism, and removing it because the deny rule "already covers it" reopens I-8.
- **Parsing the exit code out of the error string.** The reference says the format is not stable and that some failures omit it. `outcome` comes from the event, never from the text.
- **Inferring configuration.** Detecting the test command from the repository, or guessing which paths are consequential, moves the consequence table back inside the model's reach (I-8).
- **Feeding the appendix back to the agent.** It reads as helpful and teaches the agent which claims get caught, which is Goodhart by construction.
- **Repairing extractor output.** A sentence number the report does not have is a defect to count, not a number to guess, as a span not in the report was while the model copied spans. Fixing either hides the error rate that phase 1 exists to measure.
- **Blocking "just for contradictions".** That is phase 2, and it is gated on evidence that the extractor works. Shipping it early costs the clean base rate, which can only be collected once.
- **Updating a snapshot to green.** The expected number changes only after the cause is understood and dated.
- **Silent inertness.** A mistyped hook path fails non-blocking, so the session simply runs without a ledger. `test_install` and a visible line on the first turn of a session are what catch it.
