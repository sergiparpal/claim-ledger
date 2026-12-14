# Remaining limits, and results against the plan

A status note, 30 November 2026. It sets what was declared before the build
against what has been measured since, and lists what still limits the system.
Its figures are as of that day, except where a line carries its own;
DECISIONS holds the history of each.

Phase 1 has not cleared. The extractor does not reach the threshold declared
for it, so the ledger is still an observer that never blocks, and phases 2 to
4 have not started. Since 3 December 2026 the project no longer waits for an
extractor to reach that threshold: v1 stays an observer, with no date for
phase 2 (DECISIONS, 3 December). The evidence log, the verbatim spans, the
turn budget and the cost met the plan or did better.

## The plan, and where it stands

The phases and their gates are those of REQUIREMENTS § Rollout phases. Only
the first gate has been passed.

| Phase | Ships | State | Must hold before the next phase | Now |
| --- | --- | --- | --- | --- |
| 0 | the evidence log only | done | the log captures every mutating call and every check | met |
| 1 | extraction, the appendix and coverage of unreported actions, never blocking: v1 | in progress | extractor recall on the frozen corpus clears its declared threshold | not passed |
| 2 | blocking on `CONTRADICTED` and `UNKNOWN` | not started, no date since 3 December | no false `VERIFIED` in the phase-1 sample | would fail today |
| 3 | blocking on `STALE` and on unacknowledged `HUMAN`-tier actions | not started | block rate and resolution mix stable over a declared number of sessions | not evaluated |
| 4 | calibration figures per claim type | not started | the calibration log reaches the sample size declared in phase 1 | no size declared yet |

## What was declared, against what was measured

Three of the six figures set in advance are met; the three that fail depend on
the extractor or the join.

| Declared | Measured | Result |
| --- | --- | --- |
| Phase 0: the log captures every call that changes something, and every check | 48 distiller sessions checked by `tools/daily_use.py recording`, 0 holes | met |
| Recall of 0.90 or better on checkable claims, declared on 20 September 2026, before the extractor existed | 0.78 on the frozen corpus of 81 reports, 790 of 1,019, by the worst of three passes | not met |
| A spurious share of at most 0.10 of everything extracted | 0.44 on the same corpus | not met |
| No span that is not verbatim | none, by design since 18 October: the extractor names sentences, and the span is copied from the report | met |
| No false `VERIFIED` in the phase-1 sample, the condition for phase 3 | none on a false claim, but some labels whose record does not back their sentence, which count as false since 28 November | not met |
| A turn budget of 15 seconds, 23 since 31 October | a median of 3.4 seconds, 6.7 at the 90th percentile and 14.8 at most, over 168 answered turns; 3 of 174 turns passed the extractor's 20-second deadline | better than planned |

The route is `mimo-v2.6-pro` on `deepinfra/fp8` with `extract-6c`, since 20
November. The corpus reference is `claude-fable-5-1`'s annotation, anchored by
reports annotated by hand (A-12).

### Effective recall from 14 December 2026

For future phase 1 evaluations, each of the three predeclared passes must also achieve at least 90% effective recall
(Ht/G). This adds a condition to those above. On the stored November
passes, counting only usable answers received within 20 seconds gives
790, 851 and 714 hits out of 1,019. The third pass found 109 more after
the deadline. The single December control has 818 historical hits and
818 references in timely answers, with 665 hits in time. Keep that pass
separate from the three context passes (778, 766 and 694 in time).
These are comparisons on previously examined data. They change no past
decision and give no estimate of verdict accuracy.

## Limits that remain

The extractor weighs most; the rest are limits of the join, of outside
dependencies and of scope.

- **The extractor falls short on every set.** It misses about one checkable
  claim in five on the corpus and on the 35 reports captured after it, where
  it reaches 0.83. On the 17 reports of `semantic-diff-weaver` annotated blind
  by hand it misses two in five (0.59).
- **And it has stalled.** Nothing measured as an extractor reaches both
  figures: the prompts from `extract-2` to `extract-7b`, other models, a vote
  over passes, a review step, extraction by type. `claude-sonnet-5-5` given
  the guide reached 0.83 with a spurious share of 0.10 in one pass over the 26
  reports annotated by hand (DECISIONS, 8 November), but judged by its worst of
  three, as a candidate is, it is 0.78 at 0.10 there, the route's recall at a
  quarter of its share, and a higher effort moves the share and not the recall
  (DECISIONS, 2 December). A route of Claude's family cannot be measured on the
  frozen corpus at all: every annotation in this repository is the annotator's
  own, which A-12 rules out as a reference for its family. Of the models
  OpenRouter listed from 6 November to 3 December, the six that pass the
  screen are small tiers, none indexed above the route's model, and
  `gemini-4-neon`, the highest indexed that takes a temperature, thinks past
  the client's 8,192 tokens at its lowest effort and answered none of the 12
  reports it was asked (DECISIONS, 3 December). Given four times those tokens
  it answered each of the 17 reports of `semantic-diff-weaver` it was sent,
  but in 99 seconds at the median, too slow for a route; what it found is in
  the next item (DECISIONS, 6 December). Given the guide as well, it took 122
  seconds at the median and thought past 32,768 tokens on one report of the
  17 (DECISIONS, 7 December).
- **What the route lacks is mostly its model, not its prompt.** On the 17
  reports of `semantic-diff-weaver` annotated by hand, from which no rule was
  written, the annotator's own model sent the route's prompt in place of the
  guide found 0.80 of the person's checkable claims by each set's worst pass,
  54 of 66 in each of three passes, where it finds 0.89 given the guide and
  the route 0.59; a tenth of what it marked was not the person's, against a
  third for the route. `claude-sonnet-5-5` given the whole guide finds about
  as many there as the route, so what the annotator's model has is not what
  the guide gives. It cannot be the route: the frozen corpus is its own
  annotation, and 70 of its 78 answers took more than 20 seconds. Sent the
  same prompt with time to think, `gemini-4-neon`, of another family, found
  46 of the 66 in one pass (0.70), again a tenth not the person's: more than
  the route and Sonnet, chiefly the `command_run` claims in list items and
  table rows that the route misses, and fewer than the annotator's model,
  with none that model misses in all its passes. So part of the gap is a
  model's capacity. Whether the rest, the 8 between 46 and the 54 the
  annotator's model finds in each pass, is that model's capacity or the
  convention its disagreements shaped, resting on what it does unasked, the
  runs do not tell (DECISIONS, 6 December). Given the guide in place of that
  prompt, Neon found 48 of the 66 in one pass (0.73), under a tenth not the
  person's, and left one report unanswered. It found 6 of the 9 claims that
  the annotator's model finds and it had missed, and 4 that the annotator
  finds and its model given the route's prompt misses in every pass, but
  missed 8 it had found, 5 of them `command_run` in list items and table
  rows. Those 18 changes are as many as Sonnet's passes show on different
  days, so one pass of each could not tell the guide's part from Neon's own
  variation (DECISIONS, 7 December). Two more passes with each prompt did:
  Neon finds 46, 53 and 47 given the route's prompt and 48, 48 and 50 given
  the guide, 48.7 on average with either and 46 with either by each set's
  worst pass, so the guide changes which of the person's claims it finds,
  11 to 20 between a pass with one prompt and a pass with the other, and
  not how many. On its own Neon moves by whole reports: 1 to 7 claims change
  between two passes with one prompt, nearly all in two reports, one it
  passes over in two passes of three given the route's prompt and one it
  thinks past 32,768 tokens on in two of three given the guide. Of the 5.3
  by which it falls short of the annotator's model on average, 2 are claims
  it never finds, its capacity; whether the rest is a convention the passes
  do not settle, since the claims that look like one are a single report and
  one claim (DECISIONS, 9 December).
- **It does not repeat itself.** Over three passes the route's recall moves by
  6 points, and 8 of the 81 reports get the same answer in all three. A
  candidate was refused in September for varying so; no route measured since
  repeats without losing turns (R-45).
- **The reference is a model.** Recall is agreement with the annotator, so a
  claim both miss goes unseen. Against the 26 reports annotated by hand the
  annotator reaches the bar, 0.95 recall with a spurious share of 0.06 to 0.08
  (DECISIONS, 8 November), but it finds every claim of the 9 its rules were
  written from and 0.89 on the 17 no rule was written from, just under it. A
  model comes near, and the routes measured do not.
- **`UNSUPPORTED` says little.** The join matches a command by its first word,
  a file by its recorded path and a check only when it is declared. Chains,
  pipes, aliases, scripts and files written through Bash escape it, as do a
  command's lines after its first, which the log does not keep (R-7), and what
  the log never records: a Read, the pull-request tool, CI. Of the 282
  `UNSUPPORTED` claims read by hand from 6 October to 1 November, none was work
  claimed and not done, and 7 in 10 of those the join could have matched were
  work done that it could not tie (DECISIONS, 8 November). Under the route it
  is the same. Of its 1,422 up to 8 December, 990 have no referent, or none
  shaped as the command or path their type needs, so no record could match them
  whatever the agent did; of 62 read by form, none was work claimed and not
  done, and weighted by form about 94% are work done and the rest claim no
  work. The largest cause sits where the extractor takes referents from the
  sentence as written, which only a change to the frozen prompt or the frozen
  join could move: for about four in five claims of work done, weighted by
  form, no referent is one a record can match, such as a branch, a pull
  request, a hash or a file by its base name. About one in five is an earlier
  turn's work, whose record C' counts against the claim, or another session's.
  No single change would tie most of them (DECISIONS, 8 December).
- **Some `VERIFIED` labels rest on the wrong record.**
  `tools/daily_use.py misplaced` flags 42 of the route's 441 `VERIFIED` labels
  (10%), up to 2 December, verified through the one-check fallback or, before
  0.3.7, on an earlier turn. Since 0.3.7 an earlier turn's record no longer
  verifies a claim, which has taken 17 of 207 labels; of the 12 read by hand, 6
  did not hold and 6 did. Since 0.3.9, of 10 December, the one-check fallback
  no longer verifies one either: replayed over distiller's log up to that day,
  that takes 55 of the route's 803 labels, all read by hand, of which 35 did
  not hold, and makes no verdict milder (DECISIONS, 10 December). Mistakes
  within one turn remain, and two patterns
  list them without counting them: a label on one of several runs that differ
  in what they ran, 30 of the 441, of which a reading of all 30 found 4 that do
  not hold; and a label above a failed run of the same check or command, 1 of
  the 441 and 24 over every route, of which a reading of all 24 found 11
  (DECISIONS, 2 December). Forty of the route's labels that 0.3.7 keeps, drawn
  at random and read one by one, all hold, which puts the share of them that
  do not below 9% with an exact 95% interval. Five further patterns measured
  from the log would add, of 101 of their labels read, one that does not hold,
  already read on 29 November (DECISIONS, 3 December).
- **The failure it exists for has barely shown up.** On the route, up to 28
  November, 69% of claims were `NOT_CHECKABLE`, 20% `UNSUPPORTED`, 11%
  `VERIFIED` and none `CONTRADICTED`. One of the few real cases came on 30
  November: a claim to have checked, the turn before, what that turn had only
  partly checked. It came back `UNSUPPORTED`, as it should, under the same
  label as many true sentences.
- **It depends on outside endpoints.** Twice the route had to move because its
  endpoint went, on 18 October and 17 November. The second left 99 turns
  `UNKNOWN` over about 45 hours, found when the user asked what was open; the
  band, since 21 November, would draw them in red. The route's speed varies:
  in one pass on 6 November, 28 of 81 calls took more than 20 seconds.
- **Scope.** v1 covers Claude Code's main thread in one repository. Subagent
  calls are recorded with nothing to tell them apart, and a turn that ends
  without a Stop event is not audited. Since 0.3.8, of 2 December, the recorder
  masks the value of every assignment the shell reads and of every option or
  argument named like a secret; one held under no such name is still stored as
  written, such as an `Authorization` header, a password in a URL or anything
  inside a quoted script (README § Known gaps). Windows paths and large
  repositories are untested, and nothing defends against a dishonest agent
  (REQUIREMENTS § Threat model).
- **One project.** Real use is distiller, with one user. In
  `semantic-diff-weaver` the ledger would verify no claim that a check passed,
  since the agent runs none there as a plain command (DECISIONS, 8 November).
- **R-17, 14 December 2026.** The [approved target](SPEC.md#r-17-target-and-acceptance-cases)
  separates the accuracy of the report from the operation's outcome.
  Implementation and independent validation are pending. v1 can still
  contradict a true failure report, verify a false one on a passing run
  or use the wrong attempt. F6 remains an isolated, closed experiment.
- **Observer contract, 14 December 2026.** [Six decisions](SPEC.md#six-decisions-for-the-observer)
  cover attribution, abstention, later writes, individual detail, failure
  visibility and calibration. v1 still counts some items without individual
  display and can omit warnings for ordinary commands and writes. The
  contract version cannot be inferred from extractor provenance alone.
- **Future gate, 14 December 2026.** [The principles](DECISIONS.md#principles-for-a-future-gate)
  include explicit acknowledgement per `HUMAN` action in phase 3. Tier
  conflicts, fail-open versus fail-closed and any additional quantitative
  criteria remain open. False blocks still need independent evaluation.
  The calibration sample size remains undeclared under R-36.

## Where it did better than planned

- **Prompts.** On 27 reports captured after the corpus, `mistral-medium-3.1`'s
  recall rose from 0.45 with `extract-3` to 0.85 with `extract-6c`, and then
  stalled.
- **Downgrade only held (I-2).** The extractor's and the join's mistakes fall
  toward `UNSUPPORTED`, not toward `VERIFIED`. No reading by hand has found a
  `VERIFIED` on a false claim: 208 read on 8 November, 20 read blind by the
  user the same day, and the turn-by-turn readings since.
- **Latency.** The route pinned in September passed its deadline, 12 seconds
  then, in 11 of 52 turns; the route now almost never passes its 20.
- **Cost.** The route costs $0.00096 a call, and three passes over the whole
  corpus cost $0.26 (DECISIONS, 20 November).
- **Failures show (I-9).** A turn left without an answer reads `UNKNOWN`, and
  since 21 November the band draws it in red above the prompt.

## Sources

- [REQUIREMENTS § Rollout phases](REQUIREMENTS.md#rollout-phases): the
  phases, their gates and the threshold declared on 20 September 2026.
- [DECISIONS](DECISIONS.md), mostly its entries of 7, 8, 19, 20, 22 and 28
  November: each route's measurements and the readings by hand.
- [README § What it does not do yet](../README.md#what-it-does-not-do-yet) and
  [§ Known gaps](../README.md#known-gaps).
- The figures of real use: `tools/daily_use.py` (`latency`, `misplaced`,
  `earlier`, `recording`) and `tools/measure_recall.py recall` over the stored
  passes, run read-only against distiller on 30 November 2026. The holdout,
  `semantic-diff-weaver` and other models' figures were taken from DECISIONS,
  not recomputed.

### What one-to-one matching can tell us

The seven stored passes on 81 reports give 788, 849, 821, 816, 859, 856
and 820 checkable hits with capacity one. The largest B is 913, five
short of 918. This ceiling assumes fixed prediction counts by report and
type and free placement within that report. A change of type or count
changes the ceiling. Historical scoring can reuse a match. Both rules
measure sentence and type agreement. Neither establishes which object
or event was mentioned.

## A partial panel for exploring candidates

Use a private POSIX directory outside either repository. These commands
read saved answers offline. Set `PROJECT` to an authorized copy containing
the frozen captures. The first command only prints aggregates. Each
requested file must be new. Store the manifest alongside the lists.

```bash
umask 077
work=$(mktemp -d)
python3 -B tools/select_panel.py select --root "$PROJECT"
python3 -B tools/select_panel.py select --root "$PROJECT" \
  --panel "$work/panel" --expanded "$work/expanded" --manifest "$work/design" \
  --seed 20261214 --cycle 0 --rotate 4 --audit-percent 20
python3 -B tools/select_panel.py contrast --root "$PROJECT" --manifest "$work/design"
```

The defaults use `corpus/annotations.jsonl` and the November MiMo r2
run. To relocate them, give both commands `--corpus` and `--november`.
The selector requires three complete usable passes, including late
answers, and the scheduled fixed probes. It checks captures, labels,
positions and the entire run via the offline scorer. A usable empty
answer has zero predictions. A missing request or unusable answer stops
selection. Exit 2 means invalid input or output. Exit 0 means the
diagnostic ran. The version 1 exploration manifest binds the raw inputs,
report texts, cuts, design and ordered lists. Permuting valid inputs
can change file hashes while preserving the ordered selection hash.
The manifest cannot serve as a phase 1 measurement plan.

For each report form sets of (stored sentence number, checkable type).
Count additions and removals over all three November pass pairs. Take
the first 12 by decreasing sum. For each remaining report count every
reference and prediction occurrence, including duplicates. For each
checkable type subtract the largest prediction count in any pass from
the reference count, floor at zero, then sum across types. Take four by
decreasing deficit. Break each tie by ascending report id alone. Maxima
may come from different passes. An excess of the same type can conceal
a miss. Legacy positions on repeated text cannot be recovered or
authenticated from sentence counts alone.

Only after verifying the freeze does `contrast` read `--control` and
`--context`. Keep their files distinct even where old route fields match.
Compare each context with the same control and take per-type maxima over
all four answers. A reclassification can count twice. Costs sum known
USD amounts with missing amounts counted separately. Minutes sum call
walls, excluding pauses. Calls count ordinary requests. Attempts include
retries. The random comparison draws 10,000 uniform sets of 16 with one
Python 3.12 generator seeded with 20261213, sorted population and nearest
rank p95. The other rankings are retrospective controls only.

On the December replay, 64 of 324 requests cost USD 0.1717 of 0.5493 and
covered 764 of 1,152 changes and 59 of 84 deficit units. Against the
control the third context lost 14 historical hits on the panel, gained
18 outside and gained four overall. It lost seven previously found
occurrences even outside the panel. Eight sessions cross that boundary.
Agreement on the six anchor reports was 29/29 and 29/31 in reverse.
Use these results to locate errors. Shared sessions, a reused control
and previously examined texts preclude a causal or final route decision.

### Freeze before a future screen

Predeclare candidate codes, cycle, seed, counts, discard rule and budget
before seeing outputs. The example settings above are for rehearsal.
Draw four uniformly without replacement from the sorted complement
using `Random("rotate/20261214/0").sample`. Increment the cycle once
per new batch, allowing reports to recur across batches. Use
`--rotate 0` for the core alone. Insufficient pools fail. Keep the 16
first and the additions separate in analysis. Freeze one expanded file
for the control and every candidate in that batch. In an authorized
measurement supply `--same-reports FILE --corpus REFERENCE --passes 3`
together. Verify the intersection equals the intended set. The file's
pass 1 is a selection convention. The reader takes a set and the planner
shuffles each pass. The ordinary default is two passes.

With three passes, budget 48 + 6 probes for 16 reports, 60 + 7 for 20,
or 243 + 26 for 81, **per variant**. Alternate control and candidate in
randomized time blocks. Budget independent repeats of both, retries
(up to a second attempt per request) and pauses separately. Freeze the
whole discarded batch by unique preassigned code. Use
`select_panel.audit_discards(codes, manifest["design"])` to draw from
sorted codes with the separate `discards/seed/cycle` stream. Round the
percentage up to whole candidates, including one for a small nonempty
batch at 20%. For each drawn discard reserve a fresh full control and
candidate, 538 requests before retries. Audit reversals and retain
full independent confirmation for any decision. A perfect subset
leaves missing rows against the full reference. Reducing the reference
to 16 also fails A-12. Neither screen certifies a route.
