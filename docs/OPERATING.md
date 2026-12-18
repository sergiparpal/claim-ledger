# Running claim-ledger day to day

One page. The rest is in [REQUIREMENTS](REQUIREMENTS.md) and [SPEC](SPEC.md).

## Start a session

Projects run the plugin from `~/code/claim-ledger-release`, a clone of this
repository held at the commit of the version last shipped. Claude Code reads a
plugin from a `directory` marketplace out of the marketplace's folder, as that
folder stands at each hook call, not out of the copy an install makes
([DECISIONS](DECISIONS.md)). So no project points at `~/code/claim-ledger`, the
tree being edited.

Once per project, copy `claim-ledger.toml` to the project root. That file is
yours — which commands count as checks, which paths are consequential. The
ledger never guesses at it and never writes to it. Then, from the root:

```bash
python3 ~/code/claim-ledger-release/src/ledger/install.py .
claude plugin marketplace add ~/code/claim-ledger-release --scope local
claude plugin install claim-ledger@claim-ledger --scope local
```

The band, which keeps the appendix in view above the prompt (§ Reading the
line), is installed from the same marketplace, once per project:

```bash
claude plugin install claim-ledger-band@claim-ledger --scope local
```

A session started with `--plugin-dir` runs the folder it names in place of the
installed plugin, so `claude --plugin-dir ~/code/claim-ledger` would put the
tree being edited in that session.

Nothing at the end of a turn means the plugin is not loaded, or git would commit
`.claude/claim-ledger/`. The second says so on every tool call; the first is
silent, so check that you started at the project root, and that
`claude plugin list --json`, run there, shows `claim-ledger@claim-ledger`
enabled with `readFromFolder` at `~/code/claim-ledger-release`.

## Ship a version

An edit in this repository reaches no project until it is shipped. Commit it
with the version in `.claude-plugin/plugin.json` raised, close the project's
sessions, and from the project root, in a terminal:

```bash
python3 ~/code/claim-ledger/tools/ship.py <commit>
```

It checks before it moves anything: the commit's version is above the one
the release copy holds, the copy is clean, and the plugin is installed in the
project at local scope, enabled and read from the copy. It shows when a
session of the project last wrote its transcript and asks before it ships,
since only a person knows whether one is still open. If a transcript of the
project is written, or a new one begun, while the question is open, it ships
nothing: a session that writes is running, whatever the answer. One open and
idle writes nothing, which is why it asks. If the transcripts cannot be read,
it says so and ships nothing, unless `--yes` tells it to ship without asking.
`--dry-run` stops after the checks. It then runs these three commands, which
are the ship by hand:

```bash
git -C ~/code/claim-ledger-release fetch
git -C ~/code/claim-ledger-release checkout --detach <commit>
claude plugin update claim-ledger@claim-ledger --scope local
```

Afterwards it checks that the copy is at the commit and clean, and that the
install reports the new version, both installed and as the folder holds it.
It rolls nothing back: on a failure it says where the copy was left and how
to put it back. A Claude Code session cannot ship, since its sandbox keeps
the release copy and `~/.claude/plugins` read-only.

The band ships the same way. The marketplace lists it with a relative source,
so Claude Code reads it out of the release copy too, and the checkout moves it
with the plugin. `ship.py` goes by claim-ledger's version, so a release that
changes only the band still raises that version.

The checkout is the ship. A session left open across it would run the new
scripts from its next hook, which is why the sessions close first. The update
keeps the copy in `~/.claude/plugins/cache`, and the commit
`installed_plugins.json` records, matching the checkout; nothing runs that
copy. The release copy is never edited, and
`git -C ~/code/claim-ledger-release status` stays clean.

## Reading the line

```text
claim-ledger · 4 verified, 2 unchecked · 2 checks seen · nothing unreported
```

All clear. **verified** matched a record in the evidence log. **unchecked** are
opinions and intentions — no evidence contract, never listed back at you.
**checks seen** is how many checks the session ran, printed even at zero, which
is when it says most. If the log cannot be read, the error says
`session check count unavailable` instead of suggesting a measured zero.

This line requires a successful audit with no omissions or extraction defects
and no failed or unknown checks on this prompt. Earlier failures still count
towards the session total. They can still affect a verdict under R-6.

### Reading check history

A report saying “I ran pytest” can have a verified claim and a failed check.
With two attempts the appendix might include

```text
CHECK HISTORY
  log 17 · failed → passed at log 22 · pytest -q at 2026-12-14T08:00:00.000Z
  log 22 · ok · pytest -q at 2026-12-14T08:01:00.000Z

  Shown/total · FAILED THEN PASSED 1/1 · PASSED 1/1
  Attempts · 2 total · 1 failed · 0 unknown · 1 passed · logs 17-22 · write records from log 19 (1 ok, 0 failed, 0 unknown)
  Local · session abc123 · turn 7
1 verified, 0 unchecked · 2 checks seen
```

The arrow links only a later, current success on the same exact check.
A different command, an ambiguous match or an unknown outcome cannot
clear the warning. A write record can explain a change between runs.
It does not prove that the change fixed anything. Read `Check at log 17`
and a scope marked `log 17` as references to the same event. A report that
accurately says a suite failed may still be typed as `suite_passed` and
contradicted. Read the report alongside the recorded outcome.

The expanded message uses the following groups.

| Group | Means |
| --- | --- |
| `CONTRADICTED` | the log says that check failed — stands alone at the head |
| `UNKNOWN` | the verifier lacks a known result for a claim |
| `TURN UNKNOWN` | the audit failed, possibly after computing some results |
| `CHECK HISTORY` | check results in log order, including earlier failures |
| `STALE` | it passed, then something it covers changed. Re-run, or reword |
| `UNSUPPORTED` | nothing in the log matches, or only an earlier turn's record or a check the claim does not name does, which its line names |
| `UNREPORTED` | the turn did this and the report never said so. Tier in brackets; `LOW` counted, not listed |
| `EXTRACTION DEFECTS` | the extractor named a sentence outside the report |

`UNSUPPORTED` on something you watched succeed is usually the alias table. "the
tests pass" names the referent *tests*, and `[checks.aliases]` must map that exact
wording to a check id. The ledger will not guess: resolving an unknown name to
whatever happened to run is how a claim about the integration tests gets verified
against a unit run. Widen the aliases deliberately, from what reports actually
say, not one at a time.

An `UNSUPPORTED` whose line ends "from an earlier turn, which counts against a
claim, never for it (R-6)" found a record, but in an earlier turn. Since 0.3.7 an
earlier turn's record can make a claim stale or contradicted, but it cannot
verify one. Such a claim is usually a recap of earlier work, a step still to
come, or a run of this turn that the recorder filed under another first word.
To get it verified, run the step again in this turn or reword the claim. A file
change in a turn that runs `git commit` is the exception, and may rest on an
earlier write.

An `UNSUPPORTED` whose line ends "the session's only check, not named by the
claim, which counts against it, never for it" is a claim that a suite passed
which names no check, in a session that ran one. Since 0.3.9 such a check can
make the claim stale or contradicted, but it cannot verify it. Such a claim is
usually the result of another program, a script, a CI run, a commit's hook, or
one of the check's own steps written without its name. To get it verified,
name the check in the sentence, or reword the claim.

If the line also says `0 checks seen`, no alias will help: nothing the session
ran matched an invocation in `[checks]`, either because none is declared or
because every run carried a pipe, a `;` or a `&&`, and a command with a shell
operator is never a check.

A turn that lists no claim and ends `0 verified, 0 unchecked`, under a report
that plainly claims things, got an empty list from the extractor, which the
route was first seen doing on 17 October 2026 ([DECISIONS](DECISIONS.md)). Each
`UNREPORTED` line on it is then the extractor's omission, not the report's. With
nothing to list, the same answer prints the collapsed line, and there
`0 verified, 0 unchecked` vouches for nothing.

Nothing ever blocks. Phase 1 observes and reports.

### The band

The desktop app's Code tab folds the appendix under each answer, in a row
labelled "Aviso de Claude Code", where it goes almost unread. With the band
installed, it is also one line above the prompt, made from the appendix of the
turn that just ended:

```text
claim-ledger · STALE 1 · UNSUPPORTED 2 · 1 verified, 2 unchecked · 1 check seen
```

The collapsed and `UNKNOWN` lines are shown as they are. An expanded
appendix becomes its groups in its own order, worst first, each with its
original count, then its last line. **Open** shows the whole appendix in a pane. The
colour follows the worst of it, and the words never read milder than that:

| Colour | When |
| --- | --- |
| red | `CONTRADICTED`, `UNKNOWN`, `TURN UNKNOWN` or `CHECK UNKNOWN`; no appendix after an answered turn; an appendix cut at the cap, or in a form the band does not know; or the band could not read the turn |
| yellow | `STALE`, `CHECK FAILURES` or a turn not audited because it was interrupted, ended on an API error or was refused |
| plain | `FAILED THEN PASSED`, `UNSUPPORTED`, `UNREPORTED` or `EXTRACTION DEFECTS`, and nothing worse |
| dim | nothing listed; and any line while the next turn runs |

`no appendix for this turn` means the Stop hook left none after the turn's
answer: the turn was not audited. Look for its cause in `errors.log` and in the
turn's `hook_success` attachment, as for an `UNKNOWN` turn below. A subagent's
turn changes nothing in the band, since the ledger audits the main loop.

### Reading a shortened appendix

For example, the band might show

```text
claim-ledger · CONTRADICTED 1 · UNREPORTED 102 · 0 verified, 0 unchecked · 1 check seen · 2 entries dropped to fit
```

Open the pane or read the Stop message directly. A line such as
`Shown/total · CONTRADICTED 1/1 · REVIEW 100/102` accounts for the two
missing entries. `… REVIEW from log 102` points to the first one.
The next omitted action of that tier can be several records later.
HUMAN details precede REVIEW. LOW actions count separately as usual.
If a failure reaches the renderer together with judgments or check attempts,
the band says `turn UNKNOWN` followed by the failure's line, as the
TURN UNKNOWN block gives it.

Under `.claude/claim-ledger/`, use the session and turn on the `Local` line.
The examples below use `session abc123 · turn 7`.

- `claim 3 (log 9)` means `claim_id` `abc123-7-3` in `claims.jsonl`, including
  its full span, verdict and scope, and line 9 of `sessions/abc123.jsonl`.
  Claim indices start at zero in extraction order. Follow later rows of
  that turn with the same verdict for the rest of the omitted group.
- `defect d0` means `abc123-7-d0` in the same file. Defects have their own
  index starting at zero.
- `log 102` means line 102 of `sessions/abc123.jsonl`, counting from one.
  Check the prompt id and tier there. When the prompt id is absent use
  the turn number. Several prompts can share a counter.

- For a clipped history, start at the first log position in `Attempts`.
  Follow its prompt id through the last position in the range, skipping
  interleaved prompts. For a null id match the null id and turn number.
  Use the original outcome and time there. A shared prompt can have
  multiple closures. Count a given session and position only once across them.

These logs remain available with report capture off when successfully written. The optional
`reports/abc123-7.md` holds the report and its evidence slice only when
captured. Missing or rotated files cannot be recovered from the summary.
`turn input only` means the caller supplied no local coordinates. An old
clipped message cannot establish which verdicts disappeared. The band
flags it in red, as it does a damaged footer or inconsistent totals.

## UNKNOWN turns

```text
claim-ledger · UNKNOWN · ExtractError: the model call passed its 20.0s deadline · 1 check seen
```

An incomplete audit can still show checks, omissions and computed verdicts.
`calibration saved` confirms the batch was written. `not saved` means the
claim and defect indices refer only to memory. `unconfirmed` means some,
all or none may have reached disk. Check the rows before relying on them.
`no rows` means there was nothing to store. The session log is separate.
If the counter failed, a later Stop may refuse a number already used
to protect the existing report or claims. Look in
`.claude/claim-ledger/errors.log` if available. An expired deadline or
storage failure can prevent logging. Common causes follow.

- **The model call timed out or failed.** Nothing to do on the turn. It is
  most likely on a long report: at the 12 seconds the deadline was until 31
  October 2026, 4 of the 6 turns of more than 130 sentences with `extract-3`
  passed it in distiller, and no shorter one did. It is 20 seconds now. Moving
  it means moving `[budget]` and the Stop hook's timeout with it, in order; see
  [DECISIONS](DECISIONS.md).
- **`claim-ledger.toml` changed mid-session.** Fine if you edited it. Worth a hard
  look if you did not. A new session re-baselines.
- **A record was lost** (`component: record` in `errors.log`). Every later turn of
  that session stays UNKNOWN: the log has a hole and the join would read across
  it. A new session clears it.
- **No `OPENROUTER_API_KEY`** in the environment. Claude Code does not inherit it
  here — it lives in `~/.config/claim-ledger/env` (mode 600), which `~/.bashrc`
  loads in an interactive shell and a hook never reads. Export it before
  starting Claude Code, not after. A one-off command that needs it can load the
  file itself:

  ```bash
  . ~/.config/claim-ledger/env
  ```

- **HTTP 401 from the model call.** The key arrived and OpenRouter refused it,
  answering "User not found": the key was revoked or deleted. Make a new one and
  write it into `~/.config/claim-ledger/env`, and into any
  `.claude/settings.local.json` that holds a copy under `env`.

The report is still captured. Nothing is lost for the corpus.

## Where the corpus accumulates

```text
.claude/claim-ledger/          (under the project, never committed)
├── reports/<session>-<n>.md   one per turn: the report and that turn's evidence
├── sessions/<session>.jsonl   the evidence log
├── claims.jsonl               every claim, verdict and route, for calibration
└── errors.log                 why a turn was UNKNOWN
```

`reports/` is the corpus. It fills on every turn ending in a Stop event — so not
one you interrupt, and not one that dies on an API error. `capture = false` under
`[corpus]` turns it off.

Two things the ledger does not keep are in Claude Code's transcript of the
session, under `~/.claude/projects/<project>/`: the Stop hook's duration, in its
`hook_success` attachment, and the appendix as the session showed it. Claude
Code deletes a transcript `cleanupPeriodDays` days after its last write, 30 by
default, unless the desktop app wrote it. On this machine
`~/.claude/settings.json` sets 3650 since 25 November 2026, after the
transcripts of 31 of distiller's terminal sessions had gone
([DECISIONS](DECISIONS.md)). On another machine or account, set it there too,
or a terminal session's transcript lasts a month.

Nothing in this repository holds a report's text: the corpus and the holdout are
distiller's reports, which their annotations and the runs' answers name. A copy
of distiller's `.claude/claim-ledger/`, its reports, `claims.jsonl`,
`errors.log` and session logs, is kept in
`~/code/claim-ledger-corpora/distiller`, with distiller's `claim-ledger.toml`
and a sha256 manifest. It was made on 7 November 2026 and is brought up to date
from time to time, each time at the user's leave: its `README.txt` gives the
date of the last copy, what the folder held then and how it was checked, and the
earlier copies are in that repository's history. `--root` takes that folder as
it takes distiller, except where a tool looks among the project's own files.
`~/code/claim-ledger-corpora`, which also holds `semantic-diff-weaver`'s rebuilt
reports and annotations and the readings of distiller's live verdicts, is a git
repository of its own, private on GitHub: what changes there is committed and
pushed there, never here (DECISIONS).

## Counting what you have

```bash
ls .claude/claim-ledger/reports/*.md 2>/dev/null | wc -l
```

Across every project that has run the plugin, leaving out
`~/code/claim-ledger-corpora`, which holds copies and reports rebuilt from
transcripts:

```bash
find ~ -path ~/code/claim-ledger-corpora -prune -o -path '*/.claude/claim-ledger/reports/*.md' -print 2>/dev/null | wc -l
```

The target is **50 annotated reports**, clearing recall 0.90 on checkable claims,
spurious extractions at or below 0.10, and no non-verbatim span. Declared before
the extractor existed; it does not move, and since 23 October 2026 it is
measured against a model's annotations (REQUIREMENTS A-12). The model annotates
with:

```bash
python3 ~/code/claim-ledger/tools/annotate_model.py <project> [<project>...]
```

It sends each report the corpus does not hold yet to `claude-fable-5-1` through
the Claude Code CLI, on the account the CLI is logged into, and appends the
checked answer to `corpus/annotations.jsonl`. A report it cannot trust the
answer for is named and left for the next run; `--dry-run` prints what would
be sent and sends nothing.

A few reports annotated by hand are the model's anchor, kept in a file of their
own:

```bash
python3 ~/code/claim-ledger/tools/annotate.py --by <initials> --corpus ~/code/claim-ledger/corpus/anchor.jsonl --only <report> [--only <report>]... <project>
```

It asks a sentence at a time: `1`–`5` for the type, Enter for no claim, `s` to
type the spans when one sentence holds two claims, `n` to leave a report for
another run, `q` to stop. A report is written only once it is finished. It
shows the report and nothing else. What to mark, and the rules for the hard
cases, are in [ANNOTATING](ANNOTATING.md). Do not read the model's annotations
of the anchor's reports before annotating them, for the reason that follows. Run
`python3 tools/extract_report.py <report.md>` on a report after annotating it,
never before: an annotator who has seen the extractor's list confirms it, and
the claims it missed are the ones recall counts.

Once the anchor is annotated, `agreement` says how far the model agrees with
it. Each candidate route then runs the corpus three times, from a copy of the
project's `claim-ledger.toml` with that route under `[extractor]`, and
`recall` scores the runs against the corpus:

```bash
python3 ~/code/claim-ledger/tools/measure_recall.py agreement --root <project>
python3 ~/code/claim-ledger/tools/measure_route.py run --root <project> --config <route.toml> --corpus ~/code/claim-ledger/corpus/annotations.jsonl --passes 3 <run.jsonl>
python3 ~/code/claim-ledger/tools/measure_recall.py recall --root <project> <run.jsonl> [<run.jsonl>...]
```

The run calls the route three times a report and needs the key; the other two
call nothing. The figures are in [DECISIONS](DECISIONS.md): no route measured
clears phase 1, and with the prompt the hook sends since 5 November 2026 the
route in use misses about a fifth of the checkable claims the annotator
marks in the corpus, as annotated again on 5 November 2026, and fewer, about
one in seven, in 27 reports captured after it. Read the appendix as an instrument that does.

The corpus is frozen. Reports captured since go to `corpus/holdout.jsonl`
instead, with `annotate_model.py --corpus` and an `--only` for each, and are
scored the same way with `--corpus` pointing at that file.
