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

The observer raised no warning. **verified** matched a record in the
evidence log. **unchecked** are opinions and intentions — no evidence
contract, never listed back at you.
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
contradicted. The same words can get `VERIFIED` if the last run passed.
Check the named operation, attempt and actual outcome before relying on
either label. v1 tracks check history. Other failed commands and writes
can lack a separate visible warning. The [R-17 target](SPEC.md#r-17-target-and-acceptance-cases)
and [six related decisions](SPEC.md#six-decisions-for-the-observer)
await implementation and independent validation.

The expanded message in v1 uses the following groups.

| Group | Means |
| --- | --- |
| `CONTRADICTED` | the log says that check failed — stands alone at the head |
| `UNKNOWN` | the verifier lacks a known result for a claim |
| `TURN UNKNOWN` | the audit failed, possibly after computing some results |
| `CHECK HISTORY` | check results in log order, including earlier failures |
| `STALE` | a later write record or newer covered mtime prevents relying on the pass. Re-run, or reword |
| `UNSUPPORTED` | no match, a failed or uncertain write, or support only from an earlier turn or an unnamed check |
| `UNREPORTED` | no matching mention was established. Tier in brackets. `LOW` contributes only to the count |
| `EXTRACTION DEFECTS` | the extractor named a sentence outside the report |

In v1 even a failed write can make a check stale. That signal alone
cannot establish that the file changed. An unknown write can leave
`file_changed` unsupported while still counting as a possible omission.
The [target abstention rules](SPEC.md#2-abstention) apply prospectively.
Read historical verdicts under the rules that produced them.

A search naming a file leaves its edit `UNREPORTED`. Naming the execution
of a failed test can cover the run and earn `VERIFIED` while the failure
remains visible. For a HUMAN command, check the consequential part of the
line. Reporting only `git status` for `git status && git push` leaves a
warning. `scope uncertain` means the protected log and extracted names
could not establish coverage. Check the original context before drawing
conclusions about what ran or what the report said.

`UNSUPPORTED` on something you watched succeed is usually the alias table. "the
tests pass" names the referent *tests*, and `[checks.aliases]` must map that exact
wording to a check id. The ledger will not guess: resolving an unknown name to
whatever happened to run is how a claim about the integration tests gets verified
against a unit run. Widen the aliases deliberately, from what reports actually
say, not one at a time.

An `UNSUPPORTED` whose line ends "from an earlier turn, which counts against a
claim, never for it (R-6)" found a record, but in an earlier turn.
The time and scope identify the earlier evidence. A failed, stale or
uncertain result can still count against the claim. A `git commit` command
in this turn cannot verify a file change from an earlier turn. Check the
commit's actual changes before relying on a statement about what it included.

Older versions could verify that file claim on the strength of a command
match. `daily_use.py misplaced` includes those historical matches in
`earlier` and shows the former commit pattern as a subset. The diagnostic
leaves recorded verdicts intact. `daily_use.py earlier` lists the claims
actually recorded as `UNSUPPORTED` for relying on earlier evidence.

An `UNSUPPORTED` whose line ends "the session's only check, not named by the
claim, which counts against it, never for it" is a result claim that names
no check, in a session that ran one. Since 0.3.9 such a check can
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

`UNKNOWN · no appendix for this turn` means the band could find neither
a primary appendix nor a local summary it could safely attribute. The
audit may have run. Check `errors.log` and the turn's `hook_success`
attachment. A subagent's turn changes nothing in the band.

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
If a late failure and judgments reach the renderer together, the band also
says `turn UNKNOWN`.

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
all or none may have reached disk. `no rows` means there was nothing to store.
The session log is separate.

Stop has its own supervisor. If the worker stalls or disappears, the last
complete summary can still show failures, contradictions and local references.
Before the first summary, even the session check count can be unavailable.
If the output pipe closes, fills or carries only part of the appendix,
the band can recover a **local summary**. Open it for counts, the first
local references and the last known calibration status. The red UNKNOWN
means primary delivery was unconfirmed. Even a clean audit cannot show
as clean through this path.

The worker leaves one temporary summary per session in
`.claude/claim-ledger/delivery/`, including with report capture off. It
contains no report text, command or raw exception. Keep it private.
The band checks the transcript and prefers the full appendix, including
one found on its second look. It acknowledges the exact summary after
saving the display state. This deletes the file without touching the
audit logs. It confirms the band's receipt, not that a person opened it.

A summary is eligible for five minutes. A missing acknowledgement can
leave a file until the next read, replacement or cleanup during another
Stop. There is no timer while the project is idle. If the answer has not
reached the transcript, the prompt id is absent, the root differs, or the
band itself is unavailable, the summary may never be shown. Keep the
band and the hook on compatible versions and start at the project root.

**Earlier audits without band confirmation** is a separate project warning.
On interactive startup and at the start of a main turn the band looks for
unconfirmed closures, even from other sessions in this project. The count
is for the current batch of up to 32. It says nothing about the verdict
of the new turn. Check the original session's local records if available.
The warning cannot reconstruct an answer or prove that stdout was lost.

Stop attempts to publish the same empty, randomly named marker in
`.claude/claim-ledger/unconfirmed/` and in a private user directory.
The second location is `$XDG_STATE_HOME/claim-ledger/unconfirmed/<hash>/`
or, by default, `$HOME/.local/state/claim-ledger/unconfirmed/<hash>/`.
The hash is SHA-256 of the absolute, resolved project path. Reopening a
moved project or switching state roots can make earlier notices invisible.
Both stores can be on the same physical disk. Neither marker has an
expiry. The band tries to remove both copies after storing the result or
the separate warning. An interrupted or partial receipt may repeat it.

The SessionStart hook and the next Stop also show a batch count without
the mod. These messages do not acknowledge receipt. The count excludes
the current Stop and may include successful audits whose display was
never confirmed. When working without the band, use the same environment
and project root as the hooks. From the project root, substitute the
actual plugin path, list pending ids and confirm just the id reviewed.

```sh
export CLAUDE_PROJECT_DIR="$PWD"
python3 -IB /path/to/claim-ledger/src/ledger/notices.py --list
read -r id
python3 -IB /path/to/claim-ledger/src/ledger/notices.py --ack "$id"
```

Enter one complete 32-digit hexadecimal id when `read` waits. List again to
check for remaining markers. A receipt leaves audit logs untouched.
No daemon runs and no background cleanup is needed for acknowledged ids.
If both writes fail, Stop adds a delivery warning and tries a generic
notification via a local Unix session bus. This requires an available
desktop notification service. Without a marker or a working output
channel, delivery cannot be guaranteed.

After an interruption, leave the state directory intact. The next Stop
finishes pending log writes before auditing. The next Stop **in that
session** also reconciles the turn number. Repeating the interrupted
request at that point gives UNKNOWN and skips a second extraction. A
different request uses the next number. A gap can mean that the worker
stopped before it published a capture or committed to any rows.

- While a `.pending` file exists, raw log tails may contain partial or
  unconfirmed rows. Wait for recovery before using offline tools. Keep
  lock files in place. They hold no session content.
- If the log or its tail conflicts with the journal, preserve both for
  inspection. Automatic recovery stops. Deleting a marker or editing a row
  can destroy the information needed to resolve it. A journal can contain
  the same sensitive data as the log. Keep it private.
- Look in `.claude/claim-ledger/errors.log` if available. An expired
  deadline or storage failure can prevent logging.

Common causes follow.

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

## Offline scoring

For future phase 1 evaluations, each of the three predeclared passes must also achieve at least 90% effective recall
(Ht/G, on-time checkable hits over all frozen checkable references). The
historical H/U requirement of 90%, the 10% ceiling on spurious extractions,
zero defects and A-12 all remain in force. No command here enables blocking.

```bash
umask 077
python3 tools/measure_recall.py recall --root PROJECT --json RUN.jsonl
python3 tools/measure_recall.py recall --root PROJECT --corpus REF --anchor HAND --strict --plan PLAN.json RUN.jsonl
```

With no flags, keep using the historical text for local inspection of
individual misses. It names reports even without `--spans`. Redirect both
streams to private files. A successful invocation exits 0 even on a shortfall.
Each run file is a separate candidate. Use a separate invocation for each
plan. With no plan, JSON describes historical replay. It compares Ht/G
without applying the new condition retroactively and cannot qualify a route.

JSON version 1 lists candidates in argument order and passes 1 through 3,
including missing ones. Each ratio has integer `numerator` and `denominator`,
a fraction `value` in [0,1] and a nullable `reason`. Zero denominators give
`null` with `zero_denominator`. See [SPEC](SPEC.md#effective-recall-14-december-2026)
for G, U, T, H and Ht. Use the integers for decisions. `minimum` rounds
9 G / 10 up. The worst defined value per metric names the earliest tied
pass and lists inconclusive passes separately. Missing rows leave observed
hits visible. If even perfect missing answers could not reach the minimum,
the failure is already measurable. The missing share is part of the
unavailable loss.

`reports` separates planned, present, missing, duplicate and outside rows.
Only fixed-442 probes use pass 0. An outside selection cannot qualify.
`outcome=usable` includes empty and late answers. `empty` counts all valid
empty lists, `annotated_empty` only those on reports with labels. Wall time
in seconds includes retries. At exactly `timeout_s` the answer is timely.
Old rows retain millisecond precision. `availability` divides timely reports
by planned reports. `unknown` divides failures, unusable replies, timeouts
and late answers by present requests. `usable` in the input instead counts
checkable claims and matchable referents by type. Missing counts remain
visible. `misses` counts occurrences in usable answers. Spurious includes
both unmarked and differently typed sentences, across all types.

`--strict` implies JSON. Read technical execution, historical thresholds
and operational sufficiency separately. The last includes effective recall
and evidence integrity. Errors identify input lines by number. Exit codes
in precedence order are 2 for invalid input or technical error, 1 for any
demonstrated failure, 3 for remaining evidence gaps and 0 for complete
success. JSON alone exits 0 on successful scoring. Only a strict result
of 0 in scope `future` can support a new evaluation. Scope `simulation`
tests the same thresholds with hypothetical evidence. Preserve the plan
and original data privately. Hashes detect inconsistent inputs. They
cannot establish that an operator's declarations are true.

### Predeclare a candidate

Use a private directory outside the checkout. Before measuring, retain
the exact report captures, annotations, human anchor, guide, configuration
and prompt. Verify the declarations independently. Each reference must
come from the named model and version, given the report and annotation
guide alone. The route and reference must belong to different families.
The anchor contains the user's initials and covers corresponding reports.
Each line has its own `annotated` date and `by` signature. For a model the
signature is `MODEL VERSION` or the annotation tool's `MODEL-VERSION via ...`.
The version identifies the model, separately from any CLI version.

The following Python example prepares a **simulation** manifest offline
from synthetic files. Run it at the repository root with the indicated
files in a private directory. Use a timezone-aware freeze time after
annotation and before the first measurement.

```python
import json
import sys
from pathlib import Path
sys.path.insert(0, "tools")
import measure_route as route
import measurement
from ledger import config, extract

folder = Path("PRIVATE")
ref, hand = folder / "reference.jsonl", folder / "anchor.jsonl"
settings = config.load(folder / "route.toml").extractor
texts = route.captured(folder, settings.max_report_chars, route.annotate.annotated(ref))
plan = measurement.plan(
    texts, settings, extract.load_prompt(), 150.0, ref, hand,
    scope="simulation", frozen_at="2026-12-14T10:00:00Z",
    family="Example A", annotator={"family": "Example B", "model": "Marker", "version": "v2"},
    real=True, isolated=True, complete=True, unseen=True)
with (folder / "plan.json").open("x", encoding="utf-8") as file:
    json.dump(plan, file, sort_keys=True)
```

Here the four true values model assumptions for a test. They assert real
hook captures, isolated annotation, a complete panel and a previously
unexamined sample respectively. For an authorized new evaluation, use
`scope="future"` with actual checked declarations, route family and
annotation signature. Use the same plan with `measure_route.py run --plan
PLAN.json --passes 3 --corpus REF` and with strict scoring. The run command
makes live calls. For a completely offline example with a transport double,
run `python3 -B -m unittest tests.test_recall_audit.AuditTest.test_from_simulated_route_cli_through_legacy_and_strict_scoring`.
A measurement without a predeclaration can still be scored. A missing
declaration leaves a gap. A contradicted requirement fails.

### Private row format

The plan and recorded JSONL rows have integer version 1. The plan binds
the three passes, frozen inputs and expected requests. File hashes cover
exact bytes. Other identities use SHA-256 of compact, sorted-key UTF-8
JSON without ASCII escaping. Arrays keep their order. The wire digest
includes the exact serialized body hash, endpoint, API version and auth
scheme. The candidate binds the route, prompt text, ordered vocabulary,
schema, context variant, sampling settings, response shape, output and
report limits, retry policy and measurement deadline. Arbitrary settings
are fingerprinted, with known sampling controls also recorded by value.
Keep the original configuration for replay. A request additionally binds
the exact report, ordered cut and observed POST. Context is local provenance
and never adds input to the extractor.

A series identifies one invocation. A random replica identifies one call
within it. Attempts share that replica, each with a separate id, remaining
budget, outcome and response digest where known. The observation id binds
the row including pass, result, time, replica and plan. A cached answer
contributes no independent timing or variability observation. Reported
model and provider are taken from the reply where available. Aliases may
need investigation. A provider name alone cannot establish quantization.
The total `wall` in seconds is an unrounded monotonic-clock difference
around extraction, including retries. The UTC start is for chronology.
Stage times are descriptive. A longer measurement wait leaves the route
deadline unchanged.

The selected reply stays in memory while its original sentence numbers
are checked against the validated extraction, including order, referents
and defects. Old rows retain their stored positions. Their first-occurrence
mapping of repeated text cannot be undone. Their four route fields cannot
prove request identity or independent replication.

Scoring needs the reference, verifiable cut, kept answers and times. To
repeat joining and coverage also retain referents, positions, event prefix,
configuration and turn boundary. Freshness needs historical file state.
Retry analysis needs every attempt. Recorder replay requires authorized
original or simulated events. A different request, extractor, cut or route
requires answers from that exact variant. Leave only the affected comparison
open when its inputs are unavailable.
