# Decisions — claim-ledger

The reasons that exist nowhere else.

A decision whose reason is already in a docstring, in `SPEC.md` or in
`REQUIREMENTS.md` is not repeated here: two copies of a reason is how one of
them comes to be wrong, and this file is the one nobody would notice had gone
stale. What belongs here is the decision a maintainer could undo without any
test failing, because the reason for it was never written down.

Build status is not here. `SPEC.md` § Build order says what is built,
`README.md` says what the plugin does and what it does not do yet, and
`OPERATING.md` says how to run it.

**Entries leave when their reason finds a home.** On 23 September 2026 the join
taking the last matching record, and the `LOW` half of the tier rule, both moved
into `SPEC.md`: they are behaviour someone can reason backwards from, which
makes them specification rather than folklore. An entry disappearing from here
is usually that, not a decision reversed.

**On the dates.** They are when the decision was written down, not always when
it was taken. Entries carried over from the handover this file replaces are
dated 23 September 2026; the build they came out of ran from 19 to 23 September
and finer dates are not recoverable from anything left behind.

## Decisions that exist only as code

### The refusal writes nothing at all, not even `errors.log` — 23 September 2026

While git would commit `.claude/claim-ledger/`, the recorder and the Stop
handler write no file of any kind and return a `systemMessage` instead.

The tempting repair is to at least log the refusal. `errors.log` lives in the
directory being refused, so writing it is the thing being refused. Stderr is no
better: on a hook that exits 0 it reaches only the debug log, which makes the
refusal silent, which is how a ledger ends up installed and inert.

### Tests are checked by mutation, every session — 23 September 2026

New code is broken one way at a time in a scratch copy, and the suite must fail
for each break. A mutant that survives is a missing test, not a curiosity.

This is the practice that keeps the suite from being decoration, and it is
written nowhere in the test plan. Eight mutants have survived so far — three
before 23 September 2026, five on it — and every one of them was a test that
did not exist. The five: coverage reading the whole session rather than the
turn, the model call ignoring what the budget had left, an unparseable
`errors.log` line being skipped, the config baseline never being seeded, and a
failing suite being reported as a pass.

## Tried, measured and rejected — do not re-run these

Every number behind these, and behind the current pin, is in
`docs/provider-measurements.md` with its date and conditions. That file is what
decides the next pin when `morph` fails the way `phala` did. It cannot be
re-derived from the repository and it goes stale.

Corrected on 3 December 2026: that held until 1 November, when
`provider-measurements.md` was last brought up to date. The routes measured
since, the screen of 6 November and the pins of 19 and 20 November,
`mistral-medium-3-5` and `mimo-v2.6-pro`, among them, have their numbers in the
entries of their dates below, and those pins were chosen from them (§ The
route's endpoint is gone…, § `mimo-v2.6-pro` finds as much as medium 3.5…).

### `openai/gpt-5.6-luna` — refused 21 September 2026

The fastest and cheapest of the three, with no defects, and unusable anyway.
GPT-5.x accepts neither `temperature` nor `top_p`: with `require_parameters` on,
sending either returns **404 from routing** before the model is reached. Sampling
that cannot be pinned gave three different answers across seven runs, twice with
a fourth claim. An extractor that varies cannot carry a recall figure.

Reasoning effort `"none"` is accepted there and still emits `redacted_thinking`.

### `z-ai/glm-5.3-flash` — replaced 21 September 2026

Correct and stable, and too slow to exist inside a turn: about 5,000 thinking
tokens on a 442-character report, 49.8 seconds against a 15-second budget.
Thinking cannot be switched off from this endpoint — `reasoning: {"enabled":
false}` is accepted and ignored.

Its recording is kept as `openrouter-glm-5.3-flash.json`, because it is the only
one in the fixtures that carries a thinking block, and the client's handling of
one would otherwise be untested.

### The assistant prefill, on this route — 20–21 September 2026

OpenRouter returns a whole object and ignores a prefilled assistant turn, so the
opening brace the client adds makes `{{`. `answer_shape = "prefill"` stays in
the loader for a route that honours it; on this one the answer shape is enforced
with `output_config` instead. The exact day is not recorded.

### `phala/fp8` — 20 September 2026

Returned HTTP 400 twice to a body that had worked minutes earlier. The pin moved
to `baseten/fp8`, and then to `morph` when the model changed. This is the failure
the provider-measurements table exists to answer quickly.

### The providers that accept `enable_thinking` and ignore it — 21 September 2026

DeepInfra, Fireworks, Together and AtlasCloud all took the switch and reasoned
anyway, at 2,000 to 5,100 thinking tokens and 25 to 67 seconds. Both providers
that declare fp8 are among them. Only `morph` returned a reply with no thinking
block at all, and `morph`'s quantization is undeclared — that is the price of
the switch working.

Corrected on 1 November 2026: that the switch worked on `morph` was never
shown. No call went to it without the switch, so a reply with no thinking
block cannot tell a switch honoured from a deployment that did not reason. On
1 November `morph/fp8`, listed again, reasoned with the switch in this form,
in the top-level shape below and as `reasoning: {"enabled": false}`
(§ The pinned route is down, and its model has no other provider to take it).

The top-level `chat_template_kwargs` shape, rather than under `extra_body`, is
ignored too. `novita/fp8` 404s under `require_parameters`.

**The rule this gives**: a parameter accepted is not a parameter honoured. Verify
against the reply, never against the status code.

### The Claude Code CLI as an extraction transport — 20 September 2026

Used in build step 6, before an API key existed on this machine. The CLI cannot
prefill an assistant turn, so its answers are whole objects from a route the
client no longer uses. Its recordings are the `cli-no-prefill-haiku*.json`
fixtures, kept as recordings rather than edited into the shape now sent: the
tests assert what the client does with them today, which is refuse them.

## Measured, and still open

### The alias table is a measurement target — 23 September 2026

The first live end-to-end turn: the report said "I updated src/parser.py and the
tests pass", the evidence log held a passing `python-suite` run, and the suite
claim came back `UNSUPPORTED`. The extractor returned the referent `tests`;
`[checks.aliases]` declares `"the tests"` and not bare `"tests"`, so the referent
named something, resolved to nothing, and stayed unsupported.

That is the rule working. It refused to fall back to the only check in the
session, which is exactly the fallback that manufactures a false `VERIFIED`.

But it makes the alias table an instrument rather than a convenience, and it is
not one that should be tuned from single observations. Collect what real reports
actually say during the corpus phase, then widen it once, deliberately. The file
is the user's (I-8).

### A command claim links only when the report names the command — 6 October 2026

The first audited turn in distiller, from the desktop app: the report said "Hice
el commit `2cbb88c` en una rama nueva, `spec-slice-1`, …", the evidence log held
`git switch -c spec-slice-1 && git add docs/SPEC.md && git commit …`, ok, in the
same turn, and the commit is in the repository. The claim came back
`UNSUPPORTED`. The extractor typed it `command_run` with the referents
`2cbb88c`, `spec-slice-1` and `main`, which is what its prompt asks for: the
names the sentence gives, never resolved.

`names_command` links a referent to a recorded command only when its first token
is the command's first token and every further token is in the command. A hash
or a branch is never a command's first token, and "hice el commit" names no
command at all. So a true claim about a command, worded the way reports word
them, stays unsupported.

That is the rule erring in the right direction (I-2): resolving "the commit" to
whichever git command happened to run is how a claim about one command gets
verified against another. Recall will not show it, since the claim was found
and typed right; it shows in the verdicts, as `UNSUPPORTED` on a command the
log holds. Like the alias table, count it during the corpus phase rather than
tune it from one turn. `join.py` is frozen, so any change there is the user's.

A later turn showed the same rule missing compound commands: "usé pytest
9.1.1, pytest‑cov 7.1.0 y coverage 7.16.2 …" against more than twenty recorded
commands that ran pytest after a `cd … &&`, inside a `for` loop or behind a
variable assignment. None begins with `pytest`, and a report seldom names a
command by its first word as it was typed.

On 17 October 2026 a report named a command exactly as it was typed, and the
rule missed it all the same. "`make protected REF=main`: sin salida." came back
`UNSUPPORTED` against `make protected REF=main; echo "protected exit=$?"; make
verify …`, ok, in the same turn. The recorded line is split on whitespace, so
its third token is `REF=main;`, with the operator attached, and `REF=main` is
not among its tokens. The verdict errs the safe way, but not for the rule's
reason: nothing in that claim was ambiguous.

### A claim about a tool the log does not record is always unsupported — 6 October 2026

A later turn in distiller said "Por eso comparé `HEAD` con el commit anterior,
`7cd4728`, para que el análisis cubra el commit de la spec." It was true: the
agent had called semantic-diff-weaver's MCP tool on `7cd4728` and `HEAD`. It came
back `UNSUPPORTED`, "no matching command in this session", and nothing else was
possible: the recorder's matcher is `Bash|Edit|Write|NotebookEdit` (SPEC § Hook
wiring), so an MCP call, like a Read, a WebFetch or any other tool, leaves no
record for a claim to join.

That is I-2 working too: a claim nothing in the log can support is
`UNSUPPORTED`, never a guess. But it is a different gap from the entry above.
There the record existed and the referents did not reach it; here there is no
record, and no wording of the claim would change that. How often it happens
depends on the tools a session has loaded, so a session with MCP servers shows
more true claims as `UNSUPPORTED` than one without.

Widening the matcher would record those calls, but `command_run` joins on a
command line and an MCP call has none. What such a record would hold, and what
a claim would have to name to reach it, is open. Count these during the corpus
phase, apart from the referent misses above, before deciding anything.

### A sentence can be typed as a file change it does not claim — 7 October 2026

A turn in distiller ended "Está en la rama local `spike/junit-coverage-contexts`
(commit `b96de07`, sin push), y `docs/SPEC.md` no se ha tocado." The extractor
typed the sentence `file_changed`, with `docs/SPEC.md` among its referents, and
the join found no write of that file in the session: `UNSUPPORTED`, "no record
of that file being written". It read as the agent claiming an edit it never
made. The sentence claimed the opposite, and the log agreed with it.

The vocabulary has no type for "I did not change X", and the prompt sends a
sentence that fits none of the checkable types to `judgment` or `intent`. So
this is a typing error by the extractor, and the measurement will count it as
one: the annotation guide says a claim that something was not done is
`judgment`. The prompt and the vocabulary are frozen; this is measured, not
fixed.

It matters beyond the noise. `file_changed` is joined against the whole
session's log, not the turn's slice: had `docs/SPEC.md` been written in an
earlier turn of the session, the same sentence would have come back `VERIFIED`,
verifying the opposite of what it says. That is the false `VERIFIED` the
prompt's "never guess upward" exists to prevent, so the corpus should show how
often a negation reaches a checkable type.

The same day a sentence with no negation and no file in it reached
`file_changed` too: "`f8edf74` es ahora `879625e`, en
`spec/junit-coverage-spike`.", about a commit the turn had rewritten with `git
commit --amend`. Its referents were the two hashes and the branch; a branch
named like a path is the likely trigger. It came back `UNSUPPORTED` only because
nothing was written at a path with one of those names. By the guide's rules it
is `judgment`: it names no file, and no command either.

Since 3 November 2026 the guide types it `file_changed`: a commit that now
holds other changes is a change of the files the report says it holds, here
the SPEC's (§ What a commit is said to have changed is `file_changed`, whoever
ran it). Its referents still name no file, so it would still come back
`UNSUPPORTED`.

The false `VERIFIED` this entry warns about had already happened, the day
before it was written, and gone unnoticed. A report on 6 October 2026 said
"Hice los cuatro cambios en [docs/SPEC.md](docs/SPEC.md). No toqué el Bet, los
no-objetivos ni los 8 `<TO FILL>`, y no he hecho commit." The extractor gave the
second sentence a claim of its own, typed `file_changed`, with `docs/SPEC.md` as
its referent, carried over from the sentence before. Every clause of it denies
an action, and it came back `VERIFIED` on the strength of the write the first
sentence claimed. On 17 October 2026 it happened again: "No he tocado nada
más.", closing a bullet headed `docs/SPEC.md`, typed and given its referent the
same way, came back `VERIFIED` against that turn's write of the SPEC. That one
was true, since the commit the turn made, `715e123`, adds four signatures to
the SPEC and nothing else; whether the first was true was not checked. Either
way the verdict could not tell: the log shows that a file was written, never
what was left alone, so a negation that reaches `file_changed` comes back
`VERIFIED` whenever its file was written at all.

Neither showed in the appendix, which counts `VERIFIED` claims and never lists
them; both were found by reading `claims.jsonl`. So were five more sentences
that claim a change and add "no he hecho commit" or "sin commit", a second
assertion the extractor left in the same span, `VERIFIED` on the strength of
the first.

### A file claim links only when it names the recorded path — 7 October 2026

A turn in distiller said "Contiene las dos tandas de cambios del SPEC (14 líneas
añadidas …) y no queda nada pendiente en el árbol de trabajo." `docs/SPEC.md`
had been edited ten times earlier in the session, and the commit the turn
amended holds that change. The extractor returned the referent `SPEC`, as the
sentence names it, and the claim came back `UNSUPPORTED`, "no record of that
file being written". Whether the sentence is a file claim at all, or a
description of the commit, is the annotator's call; the link failed either way.

`names_path` links a referent to a write only when it equals the recorded path,
project-relative and whole: `docs/SPEC.md` is reached by `docs/SPEC.md` and by
nothing else, not `SPEC.md` and not `SPEC`. Reports name files the way people
talk about them, and the log holds paths. This is the alias table's problem
again, for files rather than checks.

The direction is the same one: resolving "the SPEC" to whichever written file
looks like it is how a claim about one file gets verified against another, and
a match on the file name alone would join `README.md` to every README in a
repository. Count it during the corpus phase with the other referent misses;
`join.py` is frozen.

### A claim is verified when any one of its referents is — 17 October 2026

A report in distiller said "`make protected REF=main` y `make verify` salen con
código 0." The extractor typed it `command_run` with both commands as its
referents, the log held one line that ran them both, `make protected REF=main;
echo "protected exit=$?"; make verify …`, ok, and the claim came back
`VERIFIED`. Further down, the same report said "`make protected REF=main`: sin
salida.", with that referent alone, and it came back `UNSUPPORTED`, for the
reason given under the command entry above. So the first claim was verified on
`make verify` alone.

`names_command` and `names_path` link a claim to a record when any one of its
referents reaches it, and `_suite` does the same in its own terms: a referent
that resolves to no check is dropped as long as another one resolves. The rule
in the module's docstring, that a referent which names something and resolves
to nothing is `UNSUPPORTED`, holds only for a claim with one referent. With two,
one found and one not, the claim takes the stronger verdict, and I-2 resolves
every ambiguity to the weaker.

It is not rare. Up to 17 October 2026, 20 `command_run` and `file_changed`
claims in distiller named two referents or more. Six came back `VERIFIED`, and
each of the six had a referent that the record which verified it does not hold;
in five of them that referent reaches nothing in the log at all. "El commit solo
incluye `docs/SPEC.md`, el árbol de trabajo queda limpio y `main` sigue en
`7cd4728`." was verified by a write of `docs/SPEC.md`, with `main` and `7cd4728`
reaching nothing. In the `make` case the other half was true, since both
commands are on the line that was found, but nothing in the join checked that.

No test pins it, either way. The property test in `test_join` gives each claim
zero referents or one, and a mutant that requires every referent to reach the
same record passes the whole suite, 321 tests on Python 3.12, on 17 October
2026. Requiring it is not free: all six claims would have come back
`UNSUPPORTED`, the true `make` claim among them, because the extractor's
referents include hashes, branches and identifiers that no record holds. Which
way to pin it is the user's; `join.py` is frozen.

A seventh came that afternoon, at 13:16 UTC, in another session: the same two
`make` targets as referents, verified against `make verify 2>&1 | grep …; echo
…` alone. `make protected REF=main` had run three times in that session, each
time as `make protected REF=main; echo …`, so the `;` described under the
command entry kept it from linking there too. Of the 21 claims with two
referents or more up to 18 October 2026, all 7 that came back `VERIFIED` rest on
part of what they name. `tools/daily_use.py verdicts` lists them.

### A write through Bash is invisible to file claims and to coverage — 17 October 2026

A report in distiller said "nueva D-004 con el contexto, lo elegido, lo
rechazado (…) y las consecuencias.", under a bullet headed `docs/DECISIONS.md`.
The extractor typed it `file_changed` with that exact path, and it came back
`UNSUPPORTED`, "no record of that file being written". The log held `cat >>
docs/DECISIONS.md <<'EOF'`, ok, in the same turn, and the commit the turn made,
`715e123`, holds the new entry.

The recorder takes `files` from the input of Edit, Write and NotebookEdit. A
Bash call that is not a check is recorded as `kind: other`, with its command
line cut at the first newline (R-7) and no `files` at all, and `names_path`
reads only mutation records. So no wording of a file claim reaches a write made
through the shell. It is the unrecorded-tool case above, except that here the
record exists.

The README lists the missing `files` entry as a known gap and says freshness is
unaffected, which is true: freshness reads mtimes from disk. Coverage is
affected. R-22 counts a file mutation as consequential, but coverage finds
mutations in mutation records, so a write through Bash at the default tier is
never listed as `UNREPORTED`. A report that says only "done" after a turn that
wrote only through the shell has nothing listed against it, and I-7 holds only
to its letter, since the log shows no mutation it left unmentioned.

That turn wrote through Bash four times: the `cat >>` above, a `sed -i` loop
renumbering `TASKS.md`, and two `python3 -` heredocs that rewrote it. One of
those wrote the note behind "Lo he anotado en la pregunta, citando K1 y K4.",
which came back `UNSUPPORTED` for this reason as well as for naming no file.
Which files a shell command wrote cannot be read from its command line, so this
is open. Count it during the corpus phase, apart from the referent misses.

### One turn in four passes the deadline — 17 October 2026

The route was measured at thirteen runs in fourteen inside the 12-second
deadline (`provider-measurements.md`), and README and OPERATING repeated the
figure until 17 October 2026. Daily use has been worse. Of the 49 turns
distiller captured from 6 to 17 October 2026, four ended on HTTP 401 and one on
a report over `max_report_chars`. Of the 44 left, whose call either answered or
ran out of time, 11 passed the deadline: 2 of the 22 captured before 10 October,
and 9 of the 22 since.

The times are the Stop hook's `durationMs`, which Claude Code writes into the
session transcript: the whole pipeline, not the call alone, and the only record
of latency there is, since the client writes down neither the usage nor whether
a thinking block came back. The turns that answered took a median of 2.9
seconds before 10 October and 6.9 since.

Report length does not explain it. Reports of 1,000 and 1,658 characters passed
the deadline on 17 October, and one of 9,164 answered in 3.1 seconds. The
measured runs moved too, from 6.1–8.6 seconds on 21 September to a median of
3.8 on 23 September. The route's speed changes from day to day, and nothing
recorded says why.

It matters beyond the turns it costs. Recall is to be reported beside the share
of turns that came back `UNKNOWN`, and `tools/extract_report.py`, the one tool
that runs the extractor outside a turn, takes the same deadline from the
project's `claim-ledger.toml`. What a longer deadline would buy is not known,
because a call abandoned at 12 seconds leaves no trace of how long it would have
taken. The deadline is in the frozen `[extractor]` table, the three timeouts
must stay strictly ordered, and the hook's own lives in `hooks/hooks.json`,
which an installed copy picks up only after a version bump and an update.
Moving any of them is the user's.

Corrected on 1 November 2026: no installed copy picks it up. Claude Code reads
the plugin, `hooks/hooks.json` with it, out of the marketplace's folder, which
until that day was this working tree, and not out of the copy an update makes:
§ distiller runs a release copy, not this tree.

Later the same day the route was measured with a 150-second deadline
(`provider-measurements.md`). In a seven-minute window every call finished
inside 15 seconds and 93 of 96 inside 12, at about 0.65 seconds plus 4.7
milliseconds per output token: the deadline caps the size of an answer, at about
2,400 tokens for 12 seconds, and the length of the report hardly matters. The 11
reports whose turns had passed it answered in 0.5 to 9.6 seconds. The same
report can get answers of very different sizes (the next entry), and the hook
has also taken 7.8 seconds over two claims, so those turns met a longer answer,
a slower hour, or both. The window caught no slow hour, and the tail in one is
still unmeasured.

That evening a watcher caught one (`provider-measurements.md`). From 16:57 to
17:10 UTC the same calls on real reports took a median of 4.7 seconds and up to
38.6: 81% finished inside 12 seconds, 93% inside 20, all of them inside 45.
Neither this machine's network nor OpenRouter's front was slower; the time went
after the first byte, at the provider, which delivered about 89 tokens a second
instead of 184, so each output token cost about 10 milliseconds instead of 5.
The deadline still caps the size of an answer, but at a slow hour the cap is
less than half as large, about 1,000 tokens for 12 seconds: the largest answer
of that run, 2,943 tokens, took 38.6 seconds.

Moved on 31 October 2026, at the user's leave, to 20 seconds, with the budget
and the hook's timeout after it: § The deadline moves to 20 seconds.

### The route no longer gives the same answer twice — 17 October 2026

The route was frozen on a measurement that included its repeatability: the
thirteen runs that answered on 21 and 23 September gave the same three claims
every time. On 17 October 2026 the same request, sent by the hook's own code
with a long deadline, went out twice for each of the 48 reports distiller had
captured. Eight got the same answer both times. The claim count differed in 31,
by a factor of two or more in 13, and 21 of the 107 answers were empty lists,
among them reports whose other run found 18, 26, 33 and 45 claims. The fixed
report of the September runs gave three distinct answers in eleven, none the one
recorded then, and two of its answers read that day name `git add`, `commit` and
`push` as referents of a sentence that names none of them. The numbers and their
conditions are in `provider-measurements.md`.

`temperature` 0 is sent and accepted, and the answers vary anyway. Whether the
provider ignores it, or runs the model in a way that breaks near-ties
differently from one call to the next, cannot be seen from here: the reply names
the provider and says nothing about how it ran. The thinking switch still holds;
none of the 107 replies carried a reasoning token.

Two consequences run against the design. A recall figure taken from one run of
an extractor that varies like this describes that run, which is why
`openai/gpt-5.6-luna` was refused. And an empty list is a valid answer (R-12),
so a turn whose answer comes back empty does not read `UNKNOWN`: it reads as a
report that claims nothing, and only coverage, listing the turn's writes as
unreported, hints otherwise.

It may be recent. The first 33 turns the hook answered, from 6 to 17 October,
include no empty answer. The 34th was one, and it came inside the window above:
turn 1 of distiller session `6cc8dfdd`, at 11:55 UTC on 17 October 2026. Its
report, 2,438 characters, names the commit it made, the one file it changed and
two `make` targets that exited 0. The hook took 523 milliseconds, where every
turn that came back with claims took 1.9 seconds or more, and it printed
`0 verified, 0 unchecked` with no extraction defect, so the model returned an
empty list: `schema.validate` turns every item of an answer into a claim, a
defect or an `UNKNOWN` turn. Above that line it listed `TASKS.md (REVIEW)`
three times as `UNREPORTED`, once for each Edit the turn made to it. That is
I-7 working, not a second fault: coverage excuses a write only when a claim
names its path, and with no claims it excused nothing. It does put on the
report an omission that was the extractor's. In a turn with nothing
consequential to list, one that only read or wrote only through Bash (the entry
above), the same answer prints the collapsed line,
`0 verified, 0 unchecked · … · nothing unreported`, and nothing on it tells
that turn apart from one whose report claimed nothing.

The 35th was one too, and it came after the window: turn 2 of the same session,
at 12:46 UTC, 48 minutes after the window closed. Its report, 3,484 characters,
again names the commit it made, the one file it changed and the two `make`
targets, and gives the full path of a script the agent wrote in its scratchpad,
outside the project. The hook took 776 milliseconds, printed no defect, and
listed ten `UNREPORTED` lines: nine edits of `TASKS.md` and the write of that
script. So the empty answers are not confined to the window. Counting the two
turns before them, which passed the deadline at 10:41 and 10:51 UTC, four
distiller turns in a row produced no claim. How often it happens, and whether
it lasts, still needs another window, ideally at a slow hour. The route is
frozen, so what to do about it is the user's.

An empty answer writes nothing to `claims.jsonl`, whose rows are one per claim
and one per defect, so the provider that gave it is recorded nowhere: R-45
carries the route on each claim. Both were found in the appendix Claude Code
writes into the session transcript, and that is the only place empty answers
can be counted from. Among the ledger's own files, a captured report with no
claim row and no `errors.log` entry is also what a hook killed after its capture
leaves behind.

The slow hour came that evening (`provider-measurements.md`), and the answers
varied as much at half the speed. From 16:57 to 17:10 UTC 23 of the 107 were
empty lists and only 6 of the 48 reports got the same answer twice; over the
day's four runs, 2 of the 48 got one answer every time. A report probed 57 times
between 12:22 and 16:57 UTC never came back empty, and gave 25 distinct answers.
So it lasted the afternoon, at either speed.

The hook met two more that day: turn 1 of session `6ffb997c` at 14:13 UTC and
turn 1 of `ed68cf55` at 20:05 UTC, each in under a second and a half. Of the 12
distiller turns of 17 October whose call answered or ran out of time, 4 came
back empty and 2 passed the deadline. `tools/daily_use.py latency` counts empty
answers from the transcripts, the one place they show.

### No suite claim can be verified in distiller — 17 October 2026

Turn 3 of distiller session `6cc8dfdd`, at 13:16 UTC, reported each step of
`make verify` by quoting its output, «16 files already formatted», «29 passed»
and «6 kept, 0 broken» among them, and the pre-commit hook of its commit by its
line, «Detect hardcoded secrets… Passed». Seven of those claims came back
`UNSUPPORTED`, "no run of that check in this session", and an eighth, that
`check_characters.py` printed nothing, "no matching command". All eight were
true. The outputs in the session transcript hold every quote and nothing from
`check_characters.py`, and `make verify` printed its own exit status, 0.

The first reason is the configuration. Distiller's `claim-ledger.toml` declares
no check: its `[checks]` says "None yet. distiller holds a design document and
no code", which was true when it was written on 5 October 2026. The Makefile
and the tests came on 12 October, and the file has not changed since. So every
`suite_passed` claim there lands `UNSUPPORTED` whatever it names, 13 of 13 up
to 17 October, and all 52 appendices distiller has printed say
`0 checks seen`: its session logs hold 835 records and not one check. R-29
prints that count even at zero because zero is worth seeing, and here it
accounted for all thirteen.

The second reason would remain with `make verify` declared. It ran eleven times
in distiller's logs and never on its own, always behind a pipe, a `;` or a
`&&`. In this turn it was
`make verify 2>&1 | grep -v …; echo "make verify exit: ${PIPESTATUS[0]}"`.
A command with a shell operator is never a check, and here that rule is what
keeps the verdict honest: the line exits with the status of `echo`, 0 whatever
make did, so the `ok` recorded for it says nothing about the suite. The agent
read make's status from the output; the ledger keeps no output (R-7). The
pre-commit claim has no route at all: the hook ran inside
`git add TASKS.md && git commit …`, which no configuration can make a check.

The tempting repair is to look for the quotes in the command's output instead
of requiring a run of the check, and it was proposed the same day. Two things
stop it. The log holds no output, by R-7, because output carries file contents
and secrets. And a substring is not an outcome: «0 errors» is inside
«10 errors», «29 passed» inside «1 failed, 29 passed», and «Passed» ends the
line of every pre-commit hook that passes, so a match would resolve an
ambiguity upward, against I-2. It is the error-string trap of SPEC § Traps,
moved to the output.

What would let such a claim verify is the user's. `[checks]` would need
`make verify` with its scope, and aliases from `pytest`, `pyright` and the rest
to it if a claim naming one tool is to reach that run. Such an alias says that
a passing `make verify` vouches for the tool, which is a fact about the
Makefile and not one the ledger may infer. And the run would have to be the
bare invocation, which is the agent's habit; changing it for the ledger's sake
would stop the corpus representing real use (ANNOTATING § While using the
plugin). A change to the file mid-session makes every later turn of that
session `UNKNOWN` (I-8), until the file is restored byte for byte; a new
session takes the changed file as its baseline.

At the user's request the check was declared the same day:
`verify = ["make verify"]`, scoped `**/*`, since the character check reads
every file git does not ignore and gitleaks reads the history, and with no
aliases yet. The bare run, and the aliases, are still open.

Both were acted on at the user's request, and on 20 October the first turns
showed it. On 19 October distiller's configuration gained aliases from the
tools `make verify` runs to the check, and its CLAUDE.md a rule to run `make
verify` alone, which gives the exit status as its reason and does not name the
ledger; on 20 October the targets `make verify` is made of became checks of
their own ("The freshness test reads the working tree once a join"). In
session `66c9649b`, opened that evening, the agent ran `make verify` bare three
times, each recorded as a run of the check, and 4 of the 8 suite claims of its
first two turns came back `VERIFIED`: one naming the invocation, one naming it
and three tools through their aliases, one naming only tools through their
aliases, and one with no referent, read as the one check the session had run.
The other 4 named no check.

The rule touches what this entry warned against. The bare run was the agent's
habit, and changing it for the ledger's sake stops the corpus representing
real use (ANNOTATING § While using the plugin). Its stated reason holds without
the ledger, since a piped line exits with the status of whatever ran last, but
it was the ledger's figures that called for it, and it was proposed without
this entry being pointed out. Of the 70 reports captured by 20 October, 5 come
from sessions opened after it. Whether they may stand in the corpus beside the
others, and whether the rule stays, were the user's to decide, and the user
decided the same day: the rule stays, and those reports may stand in the
corpus with the rest.

### Daily use left no hole in the evidence log — 18 October 2026

The phase-0 check of SPEC § Build order compared one hand-written session, 16
calls, with its log. On 18 October 2026 `tools/daily_use.py recording` made the
same comparison for all 21 sessions distiller had logged since 6 October: every
call the recorder's matcher covers that ran has its record, and every record has
its call.

Twenty-two covered calls have no record of their own, and none is a hole. Ten
were refused before they ran, six by the permission settings, two by
distiller's own PreToolUse hook, one by the auto-mode classifier and one by a
deny rule, and a refused call fires no hook (R-44). Twelve sit in the transcript
of session `94212a41`, which resumed `f89f6cd8` and repeats its calls; they are
recorded under `f89f6cd8`. None was cancelled.

No distiller session ran a subagent, so where a subagent's transcript is kept
was never seen; the tool reads any transcript in the session's folder, on the
assumption that it is there.

### A span is dropped when the extractor tidies it — 18 October 2026

On 17 October 2026 a distiller turn showed an extraction defect: a span ended
"`select`, `judge`." where the report has "`select`, `judge`».", so it was not
in the report, and it was dropped and listed under `EXTRACTION DEFECTS`, as
SPEC requires. The guess at the time was that the extractor mishandles Spanish
quotation marks.

The defects say otherwise. Up to 18 October 2026 the hook has dropped 8 spans,
in 7 of the 36 turns whose answer was not empty, and `tools/daily_use.py
defects` names what each one changed. Five dropped the `**` that closes a bold
label: `**La regla** (…` came back as `La regla (…`, starting after the opening
marker, as a reader sees the text, and losing the closing one inside it. One
dropped the closing guillemet above, one the full stop of «.», and one turned
"corrijo" into "correcciones". Meanwhile 51 kept spans hold a guillemet, and 14
a `**`, copied whole. What the defects share is the extractor tidying the text
it was told to copy, which its prompt forbids: "copy rather than tidy".

The tempting repair is to compare spans with the markup stripped, or loosely.
That is the repair SPEC § Traps rules out: it hides the rate phase 1 exists to
measure, and a loose match would pass "correcciones" for "corrijo", a word the
report does not hold.

It matters to phase 1, which tolerates no non-verbatim span (REQUIREMENTS §
Rollout phases), and the measurement runs of 17 October met more: a defect in
17 and in 12 of 107 answers (`provider-measurements.md`). The prompt is frozen,
so this is measured, not fixed, and a shortfall sends us to the misses, not to
the number.

### The pinned route is down, and its model has no other provider to take it — 18 October 2026

On 18 October 2026 OpenRouter refused every request on the route with HTTP 404:
"No endpoints found for deepseek/deepseek-v4.1-flash … Filter Disabled
Endpoints removed morph/fp8". Morph's endpoint for the model is disabled, and
the route pins Morph with fallbacks off, so nothing else may answer. The hook
met it first at 12:18 UTC, in distiller session `580e85e9`; a call at 20:25 UTC
the evening before had answered, and checks every ten minutes still found it
down at 13:32 UTC. Every turn since ends `UNKNOWN`, "the model call returned
HTTP 404", which is I-9 working. The report is still captured, so the corpus
loses nothing.

The next pin was looked for the same day among the model's 33 other endpoints
(`provider-measurements.md`), and none will do. All 25 that answered reasoned,
although the request switches thinking off, which in September only Morph, of
the five tried, honoured; six refused the route's parameters. The six fastest of
those that reason were asked the same two reports five times each, and none was
repeatable: the five that answered gave two to five distinct answers to the
same report, two of them passed 60 seconds, and one three times spent all 8,192
tokens reasoning and wrote no answer. The sixth was refused with 429 on every
call.

So the route cannot move within its own model without losing both properties it
was chosen for, no reasoning and the same answer every time. The route is
frozen, so what follows is the user's: wait for Morph, which on 17 October was
already answering differently from one call to the next, or choose another
model, which the next entry measured.

Listed again, 1 November 2026. Morph's endpoint was back in OpenRouter's list
by 31 October, still tagged `morph/fp8`, and on 1 November, at the user's
request, the route ran the annotated corpus once with `extract-4+4a21e3ea`
under distiller's configuration, the switch as before
(`provider-measurements.md` § The annotated corpus on `morph/fp8`). It reasons
on every call. All 77 replies carried a thinking block, 38 spent the 8,192
tokens on it and wrote nothing, and 56 of the 80 calls that were not refused
took more than 20 seconds. 65 of the 81 turns would be `UNKNOWN`, and 56 of
72 leaving out the nine reports a run of HTTP 402 cut off. On the 31 reports
it answered, the short ones, recall was 0.74 and the spurious share 0.20,
where medium's worst pass gives 0.76 and 0.42 on the same reports. The switch
was then sent in the other two forms, top-level `chat_template_kwargs` and
`reasoning: {"enabled": false}`, three calls each with the fixed report, and
all six were accepted and reasoned, as the route's own form had. Whether Morph
honoured the switch in September or served a deployment that did not reason,
the calls of that month cannot say, since none went to it without the switch.
Either way, waiting for Morph no longer leads back to the route of September:
what answers on its pin now reasons, and does not fit the deadline. At the
user's choice this is recorded rather than probed further, and the forms not
tried are in `provider-measurements.md`. The provisional route stays.

### Cheaper models return fewer, emptier and less faithful answers — 18 October 2026

The same day 48 cheaper models that take a schema and a temperature and do not
reason were screened with the route's prompt (`provider-measurements.md`). Four
gave one answer to five identical calls on both test reports, and only
`openai/gpt-4.1-nano`, pinned to Azure, did it without dropping a span. It and
`openai/gpt-4.1-mini`, which varied once in five, then ran the corpus test of 17
October, the 48 distiller reports twice; the user agreed to sending them to
Azure.

Neither will do. nano answered the same way twice for 31 of the 48 reports,
against the route's 8, mostly by saying less: 38 of its 107 answers were empty,
against the route's 21, and it kept 226 claims where the route kept 1,093, with
one span in six of those it returned not in the report. mini varied on 22 of the
48, came back empty 11 times, and one span in seven was not in the report,
against one in twenty-eight for the route. Both were faster, everything inside
12 seconds. With the corpus not yet annotated, the claims kept measure volume,
not recall; but an empty answer to a report full of work is a miss either way.

What the failures of all three models share is copying: the tidying recorded
under "A span is dropped when the extractor tidies it", and empty lists. An
extractor that returned the number of each sentence it types, rather than
copying its text, could not return a span that is not in the report, since the
client would take the text from the report itself. That changes the claim
schema and the prompt, both frozen, and what R-10 asks of the extractor, so it
is the user's to weigh. It is written down here because nothing measured on 18
October removes the need for it.

### The extractor points at sentences instead of copying them — 18 October 2026

The same day, with the user's agreement, the extractor's contract changed. The
report goes to the model cut into numbered sentences, one a line, and the model
answers with numbers. Each claim's span is the sentence its number names, taken
from the report by the client. The prompt is now `extract-2`: its typing rules
are word for word those of `extract-1`, and only what it says about spans
changed. The answer schema asks for `sentence` where it asked for `span`. The
cut is `ledger.sentences`, the one `tools/annotate.py` was already asking the
annotator about, now shared by both.

The reason is in the two entries above and in "A span is dropped when the
extractor tidies it": every model measured dropped spans by tidying them, the
route one in twenty-eight and the cheaper models one in six or seven, and
phase 1 tolerates none. With the client taking the text from the report, a
span that is not in it cannot happen. What remains a defect is a number the
report does not have.

It does not touch what the model decides: an empty answer, a claim missed, a
wrong type, an answer that changes from one call to the next. Choosing a model
is still open. Two things move with the change. A span is now a whole sentence,
so a claim inside a long sentence shows all of it in the appendix, and recall
is matched by sentence and type rather than by text (SPEC § Corpus capture).
And every recording in `tests/fixtures/extractor` answers with copied spans,
so the client refuses them all; they are kept as recordings, as the CLI ones
were, and the pipeline's tests run on answers written by hand until a route is
chosen and recorded.

The prompt and the answer schema were frozen with the route, since the corpus
was to be measured against them. No measurement had been taken, so none is
lost: the corpus will be measured against `extract-2`. The vocabulary did not
change.

### The sentence contract holds on the corpus, and none of four models carries it — 18 October 2026

The model screen of 18 October was run again under `extract-2`
(`provider-measurements.md`). None of the twenty models of its second stage
pointed at a sentence the report does not have or came back empty, where under
copied spans twelve of the sixteen in both screens had dropped spans. Read
against a key written for the two test reports, seven found all eight checkable
claims and typed nothing else checkable. Two more found the eight but typed the
negation "No he ejecutado…" as `command_run`, the mistake of "A sentence can be
typed as a file change it does not claim" made through a command: such a claim
comes back `VERIFIED` whenever the command it denies is in the log. Five of the
seven had answered the fixed report the same way every time, and the synthetic
one at most two ways in five calls.

Four of those five ran the corpus test of 17 October, the 48 distiller reports
twice; the user agreed to sending them to DeepInfra, Mistral's zero-retention
endpoint and Parasail. The contract held: three returned no sentence number
outside the report, and the fourth's 34 are in a single answer. Empty answers,
21 in 107 for the route, came to 8 for `ministral-14b`, 2 for
`mistral-medium-3.1` and none for the other two. The model changed with the
contract, so how much of that is the contract's cannot be told.

None of the four will do as measured. The three Mistral models answered the
same way in both passes for 10 to 15 of the 48 reports, little better than the
route's 8, and on more than half of them the number of claims changed. Two of
them passed 12 seconds on a quarter of the calls: `mistral-small-24b` on
DeepInfra, which also refused it with 429 for a stretch, and `ministral-14b`.
`mistral-medium-3.1` kept inside 12 seconds as the route did at a fast hour, on
94 calls of 96, but repeated on 13 and costs 3.7 times the route a call.
`llama-3.2-3b-instruct` repeated on 35 of the 42 reports whose two answers the
schema took, but it refused one answer in eleven, on four reports in both
passes: referents that are not a list of non-empty strings, or output that ran
into the 8,192-token ceiling. In the hook each of those would be an `UNKNOWN`
turn, and so would every call past 12 seconds.

All four claimed far more than the route did, 1,702 to 2,538 claims against
1,093. With the corpus unannotated that is volume, not recall, and recall is
what chooses the route; these runs only say which models are worth measuring
for it. Two things are not measured: `devstral-2512`, which met the same bar as
the four in the screen and has not run on the corpus, and whether a `seed`
parameter steadies the Mistral models, which would have to be read from the
answers, since a parameter accepted is not a parameter honoured.

Later the same afternoon `devstral-2512` ran the same test on Mistral's EU
endpoint, with the user's agreement (`provider-measurements.md`). It came out a
twin of `mistral-medium-3.1`: 94 of 96 calls inside 12 seconds, with the
shortest tail of the five, two empty answers, no number out of range, one answer
refused for a claim type added as a field, as two of medium's were, and about
the same cost a call. It answered the same way in both passes for 12 of the 48
reports, and the number of claims changed on 30. So none of five carries the
contract either. The four Mistral models, served by Mistral or by DeepInfra,
repeated on 10 to 15 of the 48 alike; whether that is the models or how they are
served is not measured, and the `seed` above is the measurement left.

That evening the seed was tried on the four Mistral models, with the two test
reports only (`provider-measurements.md`). All four endpoints list `seed` as
supported and answered every call, but the seed steadied nothing: over the same
ten calls it gave no model fewer distinct answers, the most common answer stayed
the same, and two different seeds did not settle on different answers. It is a
parameter accepted and not visibly honoured, as `enable_thinking` was on four
providers in September; whether it reaches the model and finds nothing to fix
at temperature 0, or never reaches it, the answers cannot say. No measured
lever is left to make these models repeat. So choosing one means accepting
answers that vary from call to call, as the route's did on 17 October, or, with
`llama-3.2-3b-instruct`, one turn in eleven `UNKNOWN`; recall on the annotated
corpus decides either way.

### A provisional route until the corpus chooses one — 18 October 2026

With the pinned route down and none yet chosen by recall, the user decided the
same evening to run `mistralai/mistral-medium-3.1` on `mistral/zdr`, Mistral's
zero-retention endpoint, as distiller's route under `extract-2`, so that the
appendix comes back while the corpus is annotated. It is provisional: the route
the FROZEN row asks for is still the one recall on the annotated corpus
chooses. The installed copy moves to 0.2.0, the first with the sentence
contract, and distiller's `claim-ledger.toml` takes the new model, provider and
parameters between sessions; the repository's sample keeps the route frozen on
23 September.

On the 48 reports and against the hook's 12 seconds, it would have lost the
fewest turns of the candidates: 4 in 96 `UNKNOWN` and 2 empty, against
DeepSeek's 3 and 20 at its fast hour and 18 and 20 at a slow one, with no
sentence number out of range. `devstral-2512` measured about the same, and
medium was preferred for the zero-retention endpoint; `llama-3.2-3b-instruct`
repeats but would have left 12 turns in 96 `UNKNOWN`. Medium costs about
$0.00125 a turn against DeepSeek's $0.00034, and its answers vary from call to
call as DeepSeek's did. It was measured in one window, on a Sunday afternoon; at
a slow hour DeepSeek's `UNKNOWN` turns went from 3 to 18 in 96, and how medium
fares in one is not known.

The next route is chosen as SPEC § Corpus capture now says, decided the same
day: once the 50 reports are annotated, medium, devstral and llama each run the
corpus three times, each pass's recall and spurious share reported beside its
share of `UNKNOWN` turns, and each candidate judged by its worst pass, so that
no miss is averaged away (A-12). The one that clears the phase-1 threshold with
the fewest `UNKNOWN` turns becomes the route, is frozen, and R-45, which still
names DeepSeek, is brought up to date. Choosing a route whose answers vary
departs from R-45's own reasoning in September, which refused a candidate whose
answers varied run to run; no candidate measured since repeats without failing
turns, DeepSeek included.

### Half of what the provisional route leaves unsupported names nothing a log could hold — 19 October 2026

In its first four turns in distiller, on 18 and 19 October, `mistral-medium-3.1`
ran as measured: no turn `UNKNOWN`, the hook done in 3.0 to 7.6 seconds, no hole
in the evidence log. But 42 of its 57 checkable claims came back `UNSUPPORTED`,
10.5 a turn against DeepSeek's 2.6, and it types nine claims in ten as checkable
where DeepSeek typed fewer than four in ten. Each of the 42 was set beside the
join's own rule for its type, without being read:

- 22 name nothing the join could match whatever the log held: 5 file claims
  with no referent and 2 with nothing shaped like a path, 7 command claims
  whose referents are identifiers or words rather than commands, and 8 suite
  claims naming a test file, counts, exception names or words rather than a
  suite.
- 9 the configuration could reach: 5 named tools that `make verify` runs, in
  the session where it had passed, with no alias to it; 4 named a `make`
  target, in a session that ran `make` commands, and none is a declared check.
- 3 are right as they stand: the commands they claim were blocked by
  distiller's own hook and never ran.
- 8 cannot be told apart without reading them: 4 name a file with the name of
  one written but in another folder, 2 a file no log holds, 1 a file only read,
  and 1 suite claim has no referent in a turn that ran no check.

Phase 1 cannot see the first group. Recall matches a claim by its sentence and
its type (SPEC § Corpus capture), so a route could clear the threshold with
referents that never match anything, and its appendix would fill with
`UNSUPPORTED` lines that say nothing about the work. So the corpus measurement
now reports, beside recall, the share of checkable claims whose referents the
join could match at all (`usable` in `tools/measure_route.py`), and
`tools/daily_use.py referents` gives the same share for daily use. On
distiller's claims so far, judged against its configuration with the aliases
below, DeepSeek reaches 151 of 201 (75%, over 33 turns) and medium 30 of 57
(53%, over 4). Files and suites make the difference, 84% against 62% and 55%
against 37%; commands are alike. Four turns are few, and the reports differ.

At the user's request, distiller's configuration gained aliases to its one
check from the tools `make verify` runs, in the forms reports had used:
`pyright`, `import-linter`, `gitleaks`, and `ruff` with `ruff check`, `ruff
format` and `ruff format --check`. pytest, named once, was left out. A claim
that one of them passed now reads the last run of `make verify`, which runs
them all.

### The freshness test reads the working tree once a join — 20 October 2026

Distiller entered its `tests` phase on 20 October, where the tests are red on
purpose and `make verify` cannot pass, and the agent ran `make format`, `make
lint` and `make types` on their own instead, bare and passing. Six referents
of turn 2 of session `699b8797` named them, and their claims came back
`UNSUPPORTED`, since `verify` was the only declared check. At the user's
request distiller's configuration gains the targets `make verify` is made of
as checks of their own, `format`, `lint`, `imports`, `types`, `test` and
`secrets`, each with its exact invocation and a scope taken from
`pyproject.toml` and the Makefile, to be applied between sessions. `make
test-red` is left out: it fails on purpose, and a claim that it failed as
expected, typed as a suite that passed, would come back `CONTRADICTED`.

Replayed with those checks, that turn reached passing checks for 4 suite
claims, and its join went from no time at all to 3.05 seconds. The freshness
test of R-18 walked the whole working tree for every claim that reached a
passing check: 9,627 files in distiller, nearly all in the virtual environment
and the caches git ignores, from 0.75 to 1.5 seconds a walk, all of it inside
the 15-second turn budget, where an overrun makes the turn `UNKNOWN`.

With the user's leave, since `join.py` is frozen with the verdict table, one
join now walks the tree once, the first time a claim needs it, and works out
each scope's newest file once, so that every claim of the turn is judged
against one listing. A join that needs no freshness test walks nothing, and
the next join walks again. The verdict table did not change, and neither did
any verdict: the same turn replayed with and without the cache gave the same
verdicts and the same scopes, and its join took 0.76 to 0.94 seconds. The one
walk still lists the virtual environment before git's filter drops it;
listing only what git keeps would cut it further, and is not done.

That evening, once the session then open had closed, the checks were applied,
at 19:23 UTC, and the next session started with them; its first turns are
recorded under "No suite claim can be verified in distiller". It ran `make
verify` whole and none of the targets on its own, so the new checks have not
been exercised yet.

On 21 October they were. In turn 2 of session `c9387804` the agent ran `make
format`, `make lint` and `make types` bare, seven runs recorded as runs of
their own checks, `types` failing once before it passed twice; `make
test-red`, run eleven times, stayed a command. The hook took 9.7 seconds with
the seven in its log. Of 18 suite claims, 1 came back `VERIFIED`, naming the
three invocations and read against the last run of any of them, as the join
reads every claim with several referents ("A claim is verified when any one of
its referents is"). Ten had no referent and came back `UNSUPPORTED`, since the
join gives a claim with no referent to the session's check only when one
check ran, and three had: the downgrade I-2 asks for, and the right one if
they speak of `make test-red`, which a single check would have verified
against something else. Six named no check, and one named a tool whose alias
points to `verify`, which this session never ran.

That put the aliases' direction to the user, and the same day the user kept
them pointing to `verify`. Of the 7 suite claims that had named a tool through
an alias since 19 October, 2 reached a run the way they point, both in a
session that ran `make verify`; 2 would have reached one had each tool pointed
to its own target, both in the `tests` phase; and 3 reached none either way.
Moving them would trade two claims for two. The claims that say a piece of
work is done come where the agent runs `make verify`, and a miss either way
lands `UNSUPPORTED`, the safe direction.

Letting a passing `verify` count as a run of each target it runs would have
reached 4 of the 7, and is left until misses like these matter more. It is a
change to the frozen join and to SPEC rather than to a configuration, and it
needs rules of its own: the containment declared in the configuration, since
the ledger may not read it off the Makefile; a failing `verify`, which does not
say which target failed, never contradicting a claim about one of them; and
freshness judged by the target's scope, not by `verify`'s.

Later that day the other phase came round. In the first turn of session
`794b9f80` the agent ran `make verify` bare once, and 5 of the turn's 6 suite
claims came back `VERIFIED` against that run: one naming the invocation, three
with no referent, read as the one check the session ran, and one naming a tool
through its alias and `format` and `lint` by their ids, read against the last
run among the checks it named, which was `verify`'s, and rightly here, since
`make verify` runs both. Of the turn's 13 checkable claims, 11 came back
`VERIFIED` and 11 named something the join could match; the hook took 5.2
seconds.

Corrected on 3 November 2026: the three with no referent were results of a
script the agent had written and run by hand, typed `suite_passed`, and `make
verify` passing says nothing of them (§ Nine claims about runs by hand were
verified against a check that says nothing of them).

That evening, back in the `tests` phase, turn 2 of session `6ea8d45c` ran
`make format`, `make lint` and `make types` bare and passing, each recorded as
its own check, and none of the turn's 8 suite claims came back `VERIFIED`:
none had a referent, and with three checks run the join gives such a claim to
none of them, as I-2 asks. Over the two `tests`-phase turns that ran checks,
18 of 26 suite claims had no referent, 10 of 18 and then 8 of 8. No
configuration can reach them, nor should: if they speak of `make test-red`,
which is no check, `UNSUPPORTED` is right; if they say the targets passed
without naming them, the referent is the extractor's to give, and the share
of usable referents is what measures that.

Later that evening, in the first turn of session `45e7ba3f`, the agent ran
`make verify` bare once, and 7 of the turn's 10 suite claims came back
`VERIFIED` against that run: one naming the invocation, and six naming tools
through their aliases alone, more than in all the turns before it together.
The other 3 named no check. The hook took 4.9 seconds, and the appendix listed
one action the report left unmentioned.

### The corpus is annotated by a model, anchored by a few reports by hand — 23 October 2026

The user tried `tools/annotate.py` on 23 October. A median report has 41
sentences and the longest 381, so fifty reports come to some 2,000 sentences,
two to five hours of keys; the first report it showed had 130, and its hard
cases called for three new rules in ANNOTATING that afternoon, on headings,
on what the agent may or can do, and on lines of code. The user chose a model
as the reference instead, and A-12 and § Rollout phases now say so, with the
user's leave for the frozen row in CLAUDE.md.

The annotator chosen is `claude-fable-5-1`, to run through the Claude Code CLI
on the user's subscription, since Claude through the API costs too much. It is
of another family than the three routes it will measure, Mistral's two and
Meta's Llama, so it does not share their blind spots by construction, and the
reports were written by Claude in distiller, so sending them to Anthropic
reaches no one who did not have them. It gets each report as the extractor
does, as numbered sentences cut by `ledger.sentences`, with ANNOTATING's rules,
and nothing else: not the extractor's answers, not the evidence. It runs
outside distiller, whose installed plugin would otherwise capture its answers
as reports. The CLI was rejected as the extractor's transport on 20 September
because it cannot prefill an answer; an annotator needs no prefill. A first
report is to show that the CLI reaches the model and answers in shape before
the rest are sent.

What the choice gives up is in ANNOTATING § Why a person, and not a model:
against this reference, recall is agreement with the annotator, and a claim
both miss goes unseen. The anchor measures how much: five short reports the
user annotates by hand, with the annotator's agreement on them reported beside
every recall figure. Short ones were chosen for the user's time, so the
agreement may flatter the annotator on long reports. The phase-1 numbers do
not move. README and OPERATING are to say how to run the annotator once the
tool exists.

On 24 October the annotator ran over the rest: 79 reports in 52 minutes,
about 40 seconds each, and every answer passed its checks. With one report
captured while it ran, the corpus holds all 81 of distiller's reports that the
extractor reads, signed `claude-fable-5-1 via Claude Code 2.1.309`; the one
over `max_report_chars` is left out, as the extractor leaves it. The same day
the user widened the anchor to six reports. Those of 8 to 15 sentences hold
105 of the corpus's 4,088 sentences, 2.6%, and those of more than 30 hold
88.6%, so five short ones would have checked the annotator where it is used
least. The six are five of 8 to 15 sentences, one to a session, from 6 to 17
October, and one of 44 sentences from 21 October, 103 sentences in all. The
report the CLI was first tried on was left out, since how many claims the
model found in it had come up in the conversation.

### Recall is scored from kept answers, and spurious counts every type — 24 October 2026

`tools/measure_recall.py` scores what SPEC § Corpus capture asks of a
candidate, from answers that `tools/measure_route.py run --corpus` gathers: it
asks only about the reports the corpus annotates, and keeps each answer as the
number and type of each claim's sentence, still without a span. A run used to
keep a digest and counts only, because the corpus was to be annotated by hand
and a person who had seen the extractor's list would confirm it. The corpus is
a model's now, and the anchor is annotated before any run. Each row names the
route that answered it, and `--config` measures a candidate from a copy of the
project's `claim-ledger.toml`, so the file distiller's turns read is never
touched for a measurement.

Three things the requirements leave open were settled in the code and
confirmed by the user, and SPEC § Corpus capture now says them:

- An extracted claim is spurious when no annotated claim of its type lies in
  its sentence, and the share is of everything extracted, every type counted:
  a sentence typed otherwise is a miss and a spurious claim at once. Counting
  only the claims in sentences the annotator left unmarked would not see what
  the provisional route was seen doing on 19 October, typing nine claims in
  ten as checkable. Both parts are printed, so either reading can be taken
  from the output.
- Recall and the spurious share are taken over every answer a pass got, a late
  one included, and the `UNKNOWN` share counts the turns the hook would have
  lost, with no answer or one after the route's own deadline. A long report
  asks for a long answer, and a long answer takes longer, so scoring only the
  answers inside the deadline would score a slow route on its short reports.
- A claim in a turn that got no answer is not a miss. Its turn is in the
  `UNKNOWN` share, which is the measure of a turn that never reaches the claim
  at all (REQUIREMENTS § Measurement and anti-metrics).

The annotator's agreement with the anchor is counted the same way in both
directions: how many of the person's checkable claims the annotator found, and
how many of the annotator's the person made. Every figure names the corpus by
a digest of its file, so a measurement says what it was measured against.
Checked on the corpus without a call: all 2,117 of its claims fall in a
sentence of their report, 377 of them as part of one, and the corpus scored
against itself gives recall 1.0 and nothing spurious.

### No candidate clears phase 1 against the model's annotations — 24 October 2026

With the user's go, medium, devstral and llama ran the 81 reports of the corpus
three times each, side by side and call for call, from 07:29 to 08:31 UTC on 24
October. Each ran from a copy of distiller's `claim-ledger.toml` that differs
only in model and provider (`corpus/routes/`), with the rows in `corpus/runs/`,
$0.84 in all, and every answer from the pinned provider. Scored against
`corpus/annotations.jsonl` (sha256 `8173ac03cffb`), with no report of the
anchor annotated yet:

| | `mistral-medium-3.1`, `mistral/zdr` | `devstral-2512`, `mistral/eu` | `llama-3.2-3b-instruct`, `parasail/bf16` |
| --- | --- | --- | --- |
| Recall on checkable claims, by pass | 0.70, 0.72, 0.71 | 0.70, 0.72, 0.70 | 0.23, 0.24, 0.23 |
| Spurious share, worst pass | 0.51 | 0.49 | 0.84 |
| Turns `UNKNOWN`, worst pass | 5 of 81 | 3 of 81 | 31 of 81 |
| Sentence numbers naming no sentence | 0 | 0 | 741, in 10 answers |
| Checkable claims missed in at least one pass | 270 | 277 | 504 |
| Reports answered alike in all three passes | 11 of 81 | 9 of 81 | 34 of 81 |
| Calls inside 12s, of 243 | 240 | 243 | 176 |
| Cost | $0.32 | $0.34 | $0.18 |

None clears the threshold of REQUIREMENTS § Rollout phases, so the rule of 18
October, the candidate that clears it with the fewest `UNKNOWN` turns, chooses
none. medium and devstral are as near each other as on 18 October; llama
misses three checkable claims in four and would lose a third of its turns. A
shortfall sends us to the misses, so they were counted by the kind of line
each sentence comes from, prose, list item, heading, bold line, table row or
code line, and by type, over the three passes and without a sentence being
read: the anchor is still to be annotated by hand, and the list of misses shows
what the annotator marked in its reports. For medium, with devstral within a
few claims of it:

- Seven misses in ten, 505 of the 724 of the three passes, are sentences the
  route typed nothing at all. Table rows are 9% of the corpus's sentences and
  hold 29% of the misses:
  the annotator types a quarter of them as checkable, and the route misses 207
  of those 297 claims. Code lines go the same way, typed checkable by the
  annotator in 28% of cases and missed about half the time.
- Half the spurious claims, 1,123 of 2,211, are in sentences the annotator left
  unmarked, and 85% of those are list items, which are 63% of the corpus's
  sentences. Headings, bold lines and code lines together carry 8% of the
  spurious claims. The guess of the same morning, that the gap comes from
  ANNOTATING's rules for headings and code, which the extractor's prompt does
  not carry, does not hold for these two routes: they type 9% of headings and
  4% of bold lines.
- The other half are typed otherwise, and two in three of those are sentences
  the annotator typed as judgment or intent and the route as checkable: 727 of
  1,088, and 734 of 1,073 for devstral. It is what daily use showed on 19
  October, nine claims in ten typed checkable.
- llama types nearly everything, 71% of headings and 85% of bold lines among
  it, and most of it otherwise than the annotator.

These figures are agreement with `claude-fable-5-1`, whose own agreement with
a person is not known until the anchor is annotated (A-12). The annotator works
from ANNOTATING's 2,187 words and the extractor from a prompt of 352, and
neither says how to read a table row. The prompt and the threshold are frozen,
and the provisional route stays as it is in distiller. The list of misses is
left unread until the anchor is annotated.

### The annotator agrees with a person on three checkable claims in four — 24 October 2026

The user annotated the six reports of the anchor by hand on 24 October, 103
sentences in all. One of them, `794b9f80-…-1`, was annotated twice. The first
annotation was taken out at the user's request, so that the results of a
command could follow the pauta agreed while annotating: what a command or a
tool returned is `command_run`, and the agent's verdict on it is `judgment`.
Before the sixth was done, the sentences of the five short reports that the
two had typed differently were printed by mistake; the user was asked not to
read them.

Against the morning's corpus (sha256 `8173ac03cffb`), the annotator found 18
of the user's 27 checkable claims, 0.67, and the user made 19 of its 25, 0.76.
Of the 103 sentences, 29 were typed differently. Five of the nine claims it
missed were sentences that say how a document changed without saying it was
edited, of the kind of "el primer punto ya no dice…", which the user typed
`file_changed` and the annotator `judgment`. On three lines that name a check
with its result, the annotator put `command_run` beside `suite_passed`, and
the user `suite_passed` alone.

The user settled both, and ANNOTATING has two rules since. A sentence that
lets you know, read in its report, that a file's content changed is
`file_changed`, with an editing verb or without one. A line that names a check
with its result is `suite_passed` alone, since a check only comes out by
running a command. The rules' examples are invented and appear in no captured
report: the guide is part of the annotator's prompt, and an example taken from
the anchor would hand it the answer. Two sentences of the anchor that the user
had typed before the rule, on the reading given then, took `file_changed`
beside their `judgment` at the user's request (anchor sha256 `630420c9fdbd`).

The annotator then annotated the same 81 reports again, from 17:25 that
evening, in about an hour and with no answer refused, into a new
`corpus/annotations.jsonl` (sha256 `1014621cb4d1`, through Claude Code
2.1.310). The morning's corpus is kept as `corpus/annotations-2026-10-24.jsonl`.
Four reports captured since were left out, so that the morning's runs score
against the same reports.

| Against the anchor | Morning corpus | After the two rules |
| --- | --- | --- |
| The user's checkable claims the annotator found | 18 of 27 (0.67) | 22 of 29 (0.76) |
| The annotator's checkable claims the user made | 19 of 25 (0.76) | 23 of 29 (0.79) |
| Sentences typed differently, of 103 | 29 | 26 |

| The runs, rescored without a call: worst pass, recall and spurious share | Morning corpus | After the two rules |
| --- | --- | --- |
| `mistral-medium-3.1`, `mistral/zdr` | 0.70, 0.51 | 0.67, 0.52 |
| `devstral-2512`, `mistral/eu` | 0.70, 0.49 | 0.67, 0.49 |
| `llama-3.2-3b-instruct`, `parasail/bf16` | 0.23, 0.84 | 0.24, 0.83 |

What the two still type differently is the result of a tool or a script,
which the user types `command_run` by the pauta, never written into
ANNOTATING, and the annotator `suite_passed` or `judgment`; and what a commit
is said to have changed, `file_changed` for the user and `judgment` for the
annotator. A reference nearer the person did not bring the routes nearer the
threshold. They miss most of the `file_changed` claims the annotator added,
from 301 to 362, and they type a check's line as `command_run`, which counts
against them now that the line is `suite_passed` alone.

The annotator does not repeat itself either. Of the checkable claims of its
first annotation, the second has 759 of 843, 0.90, and the first has 754 of
the second's 857, 0.88. Of the 4,088 sentences, 385 were typed differently:
34 gained `file_changed` beside a `judgment`, 67 lost a `command_run` beside a
`suite_passed`, and 284 changed otherwise, by the new guide's reach into other
sentences or by the annotator's own variation, which nothing has measured
under one guide. A recall figure moves with its reference: medium's 0.70
against the morning's corpus is 0.67 against the evening's. The routes stand
at 0.67 against 0.90, a gap far wider than anything the reference was seen to
move, so none clears phase 1 under either reading. What is open is on the
extractor's side, and its prompt is frozen.

### The annotator repeats itself within the threshold — 24 October 2026

At the user's request, the annotator annotated the same 81 reports a second
time, from 19:15 to about 20:15 on 24 October, with no answer refused, into
`corpus/annotations-repeat.jsonl` (sha256 `fe8b772d2131`). It used the same
guide as the evening's annotation, ANNOTATING unchanged since 16:35, and the
same CLI, Claude Code 2.1.310. The reference stays `corpus/annotations.jsonl`
(sha256 `1014621cb4d1`).

Scored against the first as an extractor would be, the second pass reaches
recall 0.95 on checkable claims, 818 of 857, with a spurious share of 0.07,
149 of 2,041: 108 claims in sentences the first left unmarked and 41 typed
otherwise. The other way round, it is 0.96 and 0.08. Phase 1 asks for 0.90 and
at most 0.10, so an extractor as good as the annotator would clear it against
one annotation of it, with five hundredths to spare on recall and two or three
on the spurious share. The routes' 0.67 is the extractor's gap, not the
reference's noise.

Of the 4,088 sentences, 286 were typed differently, 7%. That is about as many
as the 284 the previous entry could put down to neither rule, which were then
most likely the annotator's own variation. The counts by type barely move:
`file_changed` 362 and 361, `judgment` 1,033 and 1,034. What varies is the
border between `judgment`, `intent` and no claim at all, and that border is
what makes the spurious share the tighter half of the threshold. The 0.88 to
0.90 of the previous entry came from the change of guide, not from the
annotator.

The second pass agrees with the anchor as the first did: it finds 22 of the
user's 29 checkable claims, 0.76, and the user made 22 of its 27, 0.81. None
of the twenty quoted examples of ANNOTATING is a sentence of a captured report,
only the command name `make verify` appears in reports, so the guide hands the
annotator no answer. What was not measured is a reference made by the majority
of three passes or more. What is open is a prompt that carries ANNOTATING's
rules, which needs the user's leave for the frozen prompt and a reading of
I-1.

Corrected on 25 October 2026: the sentence above saying that no quoted
example of ANNOTATING is a sentence of a captured report is wrong. The check
matched an example only when its quotes fell on one line of the guide, and
two that wrap across lines are sentences of captured reports. "En esta fase no
puedo leer `src/`, así que no podría editar el fichero después" is in
`069e1689-…-1`, and "`docs/SPEC.md` no se ha tocado" in `51e5603c-…-2`,
`57fec1fa-…-1` and `afd27afb-…-1`. All four reports are in the corpus and none
is in the anchor. So the guide did hand the annotator the answer for those
four sentences, and it gave that answer: no claim for the first, `judgment`
for the other three. Recall, which counts checkable claims, does not see them,
and the agreement with the anchor does not include them. The examples stay in
ANNOTATING for now, since the corpus was annotated with them, and a guide
changed under it would no longer be the one that made it.

### A prompt with the guide's rules gains recall and does not clear phase 1 — 25 October 2026

On 25 October the user gave leave to unfreeze the prompt and read I-1 so that
the rules for typing are part of the type vocabulary the extractor is given,
not context. `extract-3` (`src/ledger/prompts/extract-3.md`,
`extract-3+47a8c259`) is `extract-2` with ANNOTATING's rules condensed into
it: what is not a claim, headings, code, what was not done, what the agent may
do, a file's content and a check's line. It has 784 words to `extract-2`'s 352.
Its examples are invented, and none of its 26 quoted examples is in a captured
report, checked with the lines joined; the two of ANNOTATING that are, named
in the correction above, were replaced. The hook still sends `extract-2`, and
`tools/measure_route.py --prompt` measures a candidate file beside it.

medium and devstral ran the corpus with it three times each, from 08:06 to
08:27 UTC, in the same order as their `extract-2` runs, for $0.84 in all.
Before that, one call per route on the fixed report gave the three types it
was recorded with. Scored against the frozen corpus (sha256 `1014621cb4d1`):

| Worst pass | medium, `extract-2` | medium, `extract-3` | devstral, `extract-2` | devstral, `extract-3` |
| --- | --- | --- | --- | --- |
| Recall on checkable claims | 0.67 | 0.74 | 0.67 | 0.75 |
| Spurious share | 0.52 | 0.49 | 0.49 | 0.46 |
| Turns `UNKNOWN` | 5 of 81 | 3 of 81 | 3 of 81 | 3 of 81 |
| Checkable claims missed in at least one pass | 306 | 254 | 309 | 242 |
| Median call; calls inside 12s, of 243 | 2.2s; 240 | 3.3s; 237 | 2.2s; 243 | 3.2s; 238 |
| Cost | $0.32 | $0.41 | $0.34 | $0.43 |

Counted by type over the three passes, without a sentence being read, the
rules did what they say for medium, and devstral went the same way. The
annotator's `file_changed` claims in sentences the route typed nothing at all
fell from 295 to 140, and its `suite_passed` claims from 299 to 212. Check
lines typed `command_run` fell from 226 to 101, and judgments typed
`suite_passed` from 169 to 55. But the route now calls far more sentences
opinions where the annotator saw no claim, from 393 to 1,318, so it extracts
half as much again and the spurious share hardly moves. Some checkable claims
it now types `judgment`, `suite_passed` ones from 20 to 71, by the prompt's
caution. Counted on checkable claims alone, 0.40 to 0.45 of what it types
checkable matches nothing of the annotator's, where it was 0.46 to 0.52.

The rules are worth seven or eight hundredths of recall. With these two models
the prompt closes neither the gap to the 0.90 and 0.10 of phase 1 nor the one
to the annotator's 0.95 and 0.07 against itself. Nothing was confirmed on
reports outside the corpus: the four captured since are not annotated. What is
open is adopting `extract-3` in the hook, which recovers more claims and loses
fewer turns for about 30% more a turn and a slower tail, 10 seconds at the
95th percentile against 6; stronger models, of another family than the
annotator's; or phase 1 as an observer only.

### extract-3 goes into the hook, and phase 1 stays an observer — 25 October 2026

On 25 October the user accepted three things: `extract-3` in the hook, a
screen of stronger models with it, and phase 1 as an observer while no route
clears its threshold.

Before the swap, the isolation test of I-1 refused the prompt. Its example
"`pytest -q`: 41 passed" held `pytest -q`, a command of the test's fixture
session, and the test cannot tell a prompt's example from a leak. The example
became "`pytest`: 41 passed", which no captured report holds, and the prompt
`extract-3+32d58f9c`. A changed prompt does not inherit a measurement, so
medium ran the corpus again with it, three passes from 09:00 to 09:20 UTC, for
$0.47. Its worst pass gives recall 0.72 and a spurious share of 0.47, against
0.74 and 0.49 with `extract-3+47a8c259` and 0.67 and 0.52 with `extract-2`.
Two turns of 81 are `UNKNOWN` in its worst pass, both late, with no answer
missing and none refused, and 239 of its 243 calls came inside 12 seconds,
the median at 3.1.

`prompts/extract.md` is now `extract-3`, and `prompts/extract-2.md` keeps the
sentence contract alone, for measurement. The frozen row of CLAUDE.md says so,
with the user's leave, and SPEC § Extractor contract says how the rules travel
with the vocabulary. The plugin goes to 0.3.0 with this change and is
installed in distiller from this commit; a session already open keeps 0.2.1
until it closes.

Corrected on 1 November 2026: it did not keep 0.2.1. The hooks ran this
working tree as it stood at each call, so turn 2 of `9da7aee8` sent `extract-3`
at 09:09 UTC, from the tree, before this commit and before the install:
§ distiller runs a release copy, not this tree.

Phase 1 goes on as an observer. Nothing blocks a turn in phase 1, and phase 2
waits for a route that clears the threshold. Until then the appendix reads as
an instrument that misses about a quarter of the checkable claims the
annotator marks.

### No stronger model screened does better than medium — 25 October 2026

The screen the user accepted ran from 09:02 to 09:31 UTC on 25 October: one
pass each with `extract-3+32d58f9c` over the frozen corpus (sha256
`1014621cb4d1`), of models that do not reason, take a schema and a
temperature, and are of another family than the annotator's. The same day the
user agreed to the corpus going to Azure, Novita and SiliconFlow, beyond the
providers agreed on 18 October. `mistral-large-2512` answered 429 to every
call on Mistral's zero-retention endpoint and ran on its EU one. Each was
first asked the fixed report once, and answered in shape.

| Model, provider | Recall | Spurious share | Turns `UNKNOWN` | Median call | A pass |
| --- | --- | --- | --- | --- | --- |
| `mistral-medium-3.1`, `mistral/zdr`, the route, worst of 3 passes | 0.72 | 0.47 | 2 of 81 | 3.1s | $0.16 |
| `mistral-large-2512`, `mistral/eu` | 0.64 | 0.32 | 3 of 81 | 3.6s | $0.11 |
| `kimi-k2-0905`, `novita/fp8` | 0.61 | 0.43 | 37 of 81 | 10.9s | $0.26 |
| `deepseek-chat-v3-0324`, `siliconflow/fp8` | 0.58 | 0.33 | 44 of 81 | 13.1s | $0.09 |
| `qwen3-235b-a22b-2507`, `deepinfra/fp8` | 0.57 | 0.31 | 21 of 81 | 7.2s | $0.03 |
| `gpt-4.1`, `azure` | 0.53 | 0.24 | 2 of 81 | 3.8s | $0.46 |

The stronger models are more cautious, not more right: they mark fewer claims,
which lowers their spurious share and their recall together. `gpt-4.1`
extracted 865 claims in its pass, where medium extracts about 2,200 and the
annotator marks about 2,050. `kimi-k2-0905` and `deepseek-chat-v3-0324` would
lose half their turns to the 12 seconds as well. None reached the 0.85 of one
pass that was to earn three, so none ran three. The route stays medium with
`extract-3`, and phase 1 stays an observer. The screen cost $0.95.

Not measured: models that reason, with the reasoning switched off, since a
parameter accepted has more than once not been a parameter honoured; Claude's
models, which A-12 rules out against an annotator of their family; and more
than one pass of any candidate, so each figure may move by a few hundredths.

The 0.3.0 install copied the working tree into the plugin cache, the
untracked `corpus/` with it, since a directory marketplace takes the directory
as it is. That copy, a stale snapshot, was deleted at the user's request. An
install from a tree with untracked data in it carries the data along.

### The sample configuration names the provisional route — 25 October 2026

At the user's leave, the `[extractor]` of the repository's sample
`claim-ledger.toml`, a frozen section, and its copy in SPEC moved from
`deepseek/deepseek-v4.1-flash` on `morph` to `mistralai/mistral-medium-3.1` on
`mistral/zdr`, with `temperature` 0 and nothing else. The thinking switch went
with the old route, since this model does not reason. A sample that names an
endpoint answering 404 since 18 October helps no one who copies it. The route
is as provisional in the sample as in distiller, and the frozen row of
CLAUDE.md says so. The test that the sample loads as written now expects the
new route, and a new one keeps the nested parameter table of the old route
loading.

### The deadline moves to 20 seconds — 31 October 2026

On 31 October, at the user's leave, `[extractor] timeout_s` went from 12 to 20
seconds, `[budget] turn_timeout_s` from 15 to 23, and the Stop hook's timeout in
`hooks/hooks.json` from 20 to 28. The margins between them are the ones
measured on 23 September: three seconds for the rest of the pipeline, five to
render the `UNKNOWN`. The plugin goes to 0.3.1 with the hook's timeout.
Distiller's `claim-ledger.toml`, which is the user's, moves after the plugin is
installed and between sessions. The other order would put a 23-second budget
inside a hook killed at 20, and a killed hook reports nothing.

The reason is daily use. Of the first 20 distiller turns with `extract-3`, from
25 to 31 October, 4 passed the 12 seconds, every one a report of 136 to 201
sentences. That is 4 of the 6 turns of 120 sentences or more, and none of the
14 shorter. With `extract-2` on the same route, from 18 to 25 October, none of
29 had, 6 of them that long.

The time is the size of the answer. Over the corpus the route costs the same
per output token with either prompt, 4.35 milliseconds with `extract-2` and
4.38 with `extract-3`, and 12 seconds hold about 2,550 tokens. `extract-3`
writes more of them, 0.55 claims a sentence against 0.38 at about 25 tokens
each, and nearly half of what it writes is `judgment`: 47% of its claims, and
52% of those in answers over 2,000 tokens. The answer to one long report also
changes size from call to call by four times or more: `699b8797-…-1`, of 166
sentences, got 4,341, 3,869 and 991 tokens in three passes. The corpus holds 5
reports of 120 sentences or more among 81, so its 239 calls in 243 inside 12
seconds were decided by short reports. On those 5, 3 calls of 15 passed 12
seconds with `extract-3`, and 2 with `extract-2`.

What a longer deadline buys was not known, because a call abandoned at 12
seconds leaves no trace of how long it would have taken. So the six long
reports of daily use with `extract-3`, the four that passed the deadline and
two that did not, were sent again on 31 October from 12:24 to 12:27 UTC: three
passes with each prompt under a 150-second deadline, for $0.12, kept in
`corpus/runs/long-reports-*.jsonl`. The two runs went side by side, and 8 of
their 36 calls on reports came back HTTP 429; they were not repeated. With
`extract-3`, 4 of the 12 answers passed 12 seconds, up to 14.0 seconds and
3,127 tokens. With `extract-2`, 4 of 16 did, up to 17.4 seconds and 3,512
tokens. Going back to `extract-2` would not have saved these turns: the size of
an answer follows the report and the call more than the prompt.

With the corpus's answers beside them, every answer to a report of 120
sentences or more came inside 20 seconds as measured: 27 with `extract-3` and
31 with `extract-2`. Every window ran at about 235 to 240 tokens a second after
the first byte. At half that speed, an estimate from the size of each answer
puts 20 of the 27 inside 20 seconds, 23 inside 25 and 25 inside 30, and single
calls have been slower still, the slowest at 85 tokens a second. The user chose
20 as the smallest figure that holds every answer measured. It costs time only
on the turns 12 seconds would have lost, at most eight seconds each: a turn
that answered inside 12 waits no longer than it did, and a call slower than 20
is still `UNKNOWN`.

Not measured: the route at a slow hour, which on 17 October halved the old
route's speed, and any report beyond these 6 and the corpus. The route copies
under `corpus/routes/` keep 12 and 15, as they were measured, and every earlier
run's rows carry the deadline they were scored against.

### Out of the corpus, the route finds half the checkable claims — 31 October 2026

The corpus froze on 24 October, and `extract-3` was written while it was being
measured. So on 31 October, at the user's request, the 27 reports distiller
captured after it that the extractor reads were annotated as the corpus was:
`claude-fable-5-1` through `tools/annotate_model.py`, under the guide
unchanged since 24 October. They went into a file of their own,
`corpus/holdout.jsonl` (sha256 `e11bd53fbae6`), with 1,113 claims, and the
corpus was not touched. The CLI that carried the model was 2.1.316, where the
corpus's was 2.1.310. The route, `mistral-medium-3.1` with
`extract-3+32d58f9c`, ran them three times from 13:30 to 13:39 UTC under the
20-second deadline, for $0.23.

| Worst pass | The corpus, 81 reports | After it, 27 reports |
| --- | --- | --- |
| Recall on checkable claims | 0.72 | 0.50 (passes 0.55, 0.50, 0.57) |
| Spurious share | 0.47 | 0.58 |
| Turns `UNKNOWN` | 2 of 81 | 1 of 27 |

Counted by type, without a sentence being read, the loss is the suites'.
Recall on `suite_passed` is 0.42 to 0.52 across the three passes, against 0.69
to 0.71 on the corpus. `file_changed` is 0.73 to 0.77 against 0.79 to 0.80, and
`command_run` 0.62 to 0.69 against 0.59 to 0.62. These reports also hold more
suite claims. `suite_passed` is 35% of what the annotator marked in them,
against 20% in the corpus: 15.3 claims for every 100 sentences, against 9.8.
Where the route misses a suite claim, it misses it as it does in the corpus:
it types the sentence nothing 72% of the time, and `judgment` 27%, where the
corpus gave 67% and 29%. What is not known is whether these suite claims are a
harder kind, or whether the annotator marks them differently now. None of the
anchor's reports is among the 27, so nothing here sets the annotator against a
person.

The one `UNKNOWN` was `c1f27201-…-1` in every pass: an answer in which one
claim had no `referents`, which the schema requires and the client refuses
under R-12. It is not new. Six of the `extract-2` corpus run's answers were
the same, and one of the first `extract-3` run's, which also had one answer
that was not JSON. SPEC § Extractor contract says the answer's shape is
enforced rather than asked for. On this route the endpoint takes the schema
and does not hold every answer to it, and SPEC is left as it is for the user
to decide. Every one of the run's 81 calls on these reports came inside 20
seconds, and 73 of them inside 12.

Annotated again, 31 October 2026. To tell the two apart, the annotator
annotated the same 27 reports a second time that afternoon, with the same
guide and CLI and no answer refused, into `corpus/holdout-repeat.jsonl`
(sha256 `52600b0fa830`). Scored against the first annotation as an extractor
would be, the way the corpus's second pass was, it reaches recall 0.98 on
checkable claims, 537 of 547, and finds every one of the first's 389 suite
claims. The other way round it is 0.95, and 0.96 on suite claims. Against the
second annotation the route's worst pass is 0.49, against the first 0.50. The
suite claims the route misses are ones the annotator marks the same way
twice, so the gap is the extractor's.

Corrected on 6 November 2026: the second annotation finds 388 of the first's
389 suite claims, not every one. The one it misses, a sentence of
`25b4c7b6-…-3`, it types `judgment`. The scorer and both files are as they
were on 31 October, and the conclusion stands.

What varies is the border between `intent`, `judgment` and no claim, and it
is wider here than in the corpus. 259 of the 2,543 sentences were typed
differently, 10% against 7%, and the second pass marked 184 `intent` claims
where the first had 111. Its spurious share against the first is 0.16, and
0.08 the other way. Against one annotation of reports like these, then, even
an extractor as good as the annotator could go over the 0.10 that phase 1
allows. Not measured: whether the annotator under CLI 2.1.316 marks the
corpus's reports as it did under 2.1.310. A few of them annotated again would
show it.

### A rule for table rows recovers the suite claims, and is not in the hook yet — 31 October 2026

Counted by the form of their sentence, without one being read, the suite
claims the route misses sit in table rows. It found 0.15 of those the
annotator marked in table rows of the corpus and 0.18 in the reports after
it, against 0.86 and 0.88 in prose. Rows hold 23% of the corpus's suite claims
and 57% of the later reports', which is what the later reports lost. Neither
`extract-3` nor ANNOTATING says anything about tables. The annotator types a
row that gives a check's result as `suite_passed` by the rule for a check's
line, the same way both times, and leaves most other rows unmarked: 218 of the
corpus's 335 rows and 344 of the later 565, the header rows almost always.

At the user's leave, `src/ledger/prompts/extract-4.md` (`extract-4+4a21e3ea`)
is `extract-3` with one rule more and half a sentence saying a table comes a
row to a sentence. The rule reads a row under its header row, the way a line
is read under its heading. It leaves the header out, types a row that names a
check with its result `suite_passed` and nothing else, a row about a file
`file_changed`, and leaves out rows that only lay out data, options or a plan.
It is the guide's rules for a check's line and for a heading, carried over to
tables, and was not fitted to any row of a report. Its three quoted examples
are invented, and none is in the 109 captured reports or the 21 fixture files.

`mistral-medium-3.1` ran it three times over the corpus, from 16:06 to 16:28
UTC on 31 October for $0.41, and three times over the later reports, from
16:28 to 16:38 UTC for $0.25:

| Worst pass | After the corpus: `extract-3`, `extract-4` | The corpus: `extract-3`, `extract-4` |
| --- | --- | --- |
| Recall on checkable claims | 0.50, 0.77 (passes 0.81, 0.86, 0.77) | 0.72, 0.79 (0.81, 0.80, 0.79) |
| Spurious share | 0.58, 0.55 | 0.47, 0.52 (0.52, 0.45, 0.42) |
| Suite claims found in table rows | 0.18, 0.82 | 0.15, 0.81 |
| Suite claims found in prose | 0.88, 0.88 | 0.86, 0.88 |

The rule does what it says and nothing else moves much. It also types more of
the rows the annotator left unmarked. Claims the route takes from table rows
went from 266 to 567 in the corpus and from 600 to 1,013 after it, and those
in unmarked rows from 120 to 241 and from 337 to 445. The spurious share of
claims from rows fell all the same, from 66% to 50% and from 80% to 46%,
because most of the new ones are the annotator's suite claims: those that
match went from 90 to 282 and from 119 to 547. The spurious share overall hardly
moves: most of it is still `judgment` where the annotator saw no claim. All 81
calls on the later reports came inside 20 seconds, the slowest at 15.2.

The run over the later reports is whole. The one over the corpus is not: the
endpoint refused 31 of its 269 calls with HTTP 429 that afternoon, one call
stalled to the 150-second deadline, and 4 answers lacked `referents`. Its
recall is over the 72, 73 and 67 reports each pass got an answer for, and its
`UNKNOWN` share, up to 14 of 81, says more about the endpoint that afternoon
than about the prompt. The three corpus passes are to run again at a quiet
hour, on the night of 31 October, before the user decides. The hook sends
`extract-3` until then, and phase 1 is not cleared either way.

Run again, 1 November 2026. The three corpus passes ran again from 01:00 to
01:20 UTC on 1 November, for $0.46, once five probes had all answered.
No call was refused and none passed 20 seconds, the slowest at 16.1. Three
answers lacked `referents`, two in the first pass and one in the second, and
the hook would have left those turns `UNKNOWN`. Over its two corpus runs
`extract-4` has given 7 such answers in 459, on four reports.
`extract-3+32d58f9c` gave none in 243, and its slowest answer, 19.7 seconds,
came inside the 20 now in force, so under them none of its turns would be
`UNKNOWN`.

| Worst pass, the corpus | `extract-3` | `extract-4`, again |
| --- | --- | --- |
| Recall on checkable claims | 0.72 | 0.80 (passes 0.80, 0.81, 0.83) |
| Spurious share | 0.47 | 0.47 (0.47, 0.46, 0.46) |
| Turns `UNKNOWN` under 20 seconds | 0 of 81 | 2 of 81 |
| Suite claims found in table rows | 0.15 | 0.87 |
| Suite claims found in prose | 0.86 | 0.88 |

The afternoon's figure holds: 0.79 then, over the reports that got an answer,
and 0.80 now. The gain is all the suites'. `suite_passed` is 0.84, 0.88 and
0.92 across the passes, against 0.69 to 0.71, and `file_changed` 0.80 to 0.81,
against 0.79 to 0.80. `command_run`, 94 claims, is 0.54 to 0.58 against 0.59
to 0.62, and all six passes `extract-4` has had are under `extract-3`'s
lowest. The spurious share does not move, but more of it is checkable. Claims
typed `suite_passed` in a sentence the annotator did not type so are 113, 145
and 121 a pass, against 74, 77 and 78, and 12 to 22 of them are table rows,
against at most 1. Spurious claims of the three checkable types together are
476, 505 and 492, against 430, 489 and 438. The join could match the
referents of 811 of the 1,520 `suite_passed` claims the passes typed, 53%,
against 651 of 1,108, 59%, and a claim whose referents it cannot match stays
`UNSUPPORTED` whatever ran.

Phase 1 is not cleared either way. Whether `extract-4` goes into the hook is
the user's to decide, and the hook sends `extract-3` until then.

### extract-4 goes into the hook — 1 November 2026

On 1 November, with the clean corpus run in hand, the user put `extract-4` in
the hook. It goes as it was measured: `prompts/extract.md` is the candidate's
text unchanged, `extract-4+4a21e3ea`, so the figures above are its own and
nothing had to run again. The isolation test of I-1 finds none of its fixture
session's strings in it. `prompts/extract-3.md` keeps `extract-3+32d58f9c`,
and `prompts/extract-2.md` the sentence contract alone, both for measurement.

The gain comes with the costs recorded above. Its worst pass reaches recall
0.80 over the corpus, against 0.72, and 0.77 over the reports after it,
against 0.50, with the spurious share where it was. More of the spurious
claims are `suite_passed`; 7 of its 459 answers over the corpus lacked
`referents`, which leaves a turn `UNKNOWN`, against none of 243 with
`extract-3`; and `command_run` sits a few hundredths lower.

The frozen row of CLAUDE.md says so, with the user's leave, and so does the
comment over the route in the sample configuration, also frozen and also at
the user's leave. R-45, SPEC § Extractor contract, README and OPERATING say so
too. `docs/ANNOTATING.md` is not touched. The prompt now has a rule for tables
that the guide does not state, but the annotator already types a row that
gives a check's result the way the guide types a check's line, so the
reference stays as it was annotated. The plugin goes to 0.3.2 with this change
and is installed in distiller from this commit; a session already open keeps
0.3.1 until it closes. Phase 1 goes on as an observer.

Corrected on 1 November 2026: a session already open would not have kept
0.3.1, since the hooks ran this working tree as it stood at each call
(§ distiller runs a release copy, not this tree). No turn fell between the
edit and the install: the first to send `extract-4` is the one below.

The first turn, 1 November 2026. The first distiller turn under 0.3.2,
`268e3821-…-1` at 10:46 UTC, sent `extract-4+4a21e3ea` a report of 10,718
characters, 126 sentences and no table, and its answer came inside the
deadline: the hook took 15.2 seconds, and the old deadline of 12 would have
cut the call off. The turn ran no command and wrote no file, so the 5 of its
102 claims typed checkable all came out `UNSUPPORTED`, and none became
`VERIFIED`. Read where they stand, none says that anything was done. One is a
command the agent says distiller's own hook stopped, typed `command_run`.
Three are sentences of a plan, typed `file_changed`, in a report that opens by
saying the agent only read files. The fifth says how a proposed test would
run, typed `command_run`.

At the user's request the route was asked about the same report three times
with each prompt, alternating, for $0.05
(`corpus/runs/268e3821-mistral-medium-3.1-extract-3+32d58f9c.jsonl`, and the
same with `extract-4+4a21e3ea`). `extract-3` typed the same five sentences the
same way in all three calls, and once a sixth, so they are not the table
rule's doing: the report has no table for it to read. `extract-4` left one of
the five as `intent` in one call. It gave fewer claims, 102 to 119, the hook's
answer counted, against 115 to 122, and fewer of them `judgment`, 75 to 110
against 106 to 113. It also repeated itself less on this report: its three calls typed 78 of 116
sentences alike, against 111 of 119 for `extract-3`'s, mostly because one
call moved 20 sentences from `judgment` to `intent`. Both are
`NOT_CHECKABLE`, so no verdict moves with them. A call took 10.7 to 15.8
seconds with `extract-4` and 15.3 to 16.2 with `extract-3`. The report is not
annotated, so none of this is a recall figure.

### distiller runs a release copy, not this tree — 1 November 2026

The plugin does not run from the copy that `claude plugin install` and
`claude plugin update` make in `~/.claude/plugins/cache`. From a `directory`
marketplace, Claude Code reads it out of the marketplace's folder as the folder
stands at each hook call, and until this day that folder was this working tree:
`claude plugin list --json` names it as `readFromFolder`, beside the cache's
`installPath`. Turn 2 of distiller's `9da7aee8` was the first sign. It sent
`extract-3+32d58f9c` at 09:09 UTC on 25 October, while the copy installed was
0.2.1, whose prompt is `extract-2`; the prompt had been in this tree since
08:59, and 0.3.0 was committed at 09:22 and copied at 09:23. That copy's
`turn.py` and `record.py` were last read at 09:23 the same day, by the check
made after installing it, though the hooks ran on each day from 28 to 31
October with it installed, and on this disk a read more than a day after the
last one moves the access time.

So what distiller ran was this tree as it stood, edits not yet committed
included, and an install gated nothing. The version a claim carries is still
true, since it is the hash of the prompt sent (R-45), but nothing else that ran
carried one. An edit half made in `src/` could have cost turns their audit, or
the evidence log a record, with nothing in `errors.log` to say so, since the
code that writes it is the code that would have broken.

At the user's decision the plugin now runs from a release copy,
`~/code/claim-ledger-release`: a clone of this repository, detached at the
commit that shipped the version its `plugin.json` names, 189f0c8 for 0.3.2,
and never edited. distiller's marketplace is that folder, so an edit here
reaches no session until it is shipped, the way OPERATING gives. A clone and
not a worktree, whose state would live in this repository's `.git`, so that
nothing done here can move it or break it. Not taken: working in a worktree and
keeping this tree at shipped commits, which leaves what distiller runs to
discipline; and a marketplace on GitHub, which would make a push the release,
and where Claude Code would run it from was not checked.

Shipping moves the folder under any session open on it, and each hook starts
Python on the folder's files afresh, so a session open across a ship would run
the new scripts from its next hook. Whether Claude Code reads
`hooks/hooks.json` again before then was not checked. So a version ships
between sessions.

The switch was made at 12:56 UTC. Removing the marketplace from distiller
uninstalled the plugin with it; the marketplace was added again from the
release copy with `--scope local`, and the plugin installed again. distiller's
`.claude/settings.local.json` kept its `env` as it was. The release copy
matches the 0.3.2 copy in the cache file for file, `.git` and `__pycache__`
aside, and `readFromFolder` names it. Not checked: what Claude Code's
documentation says about any of this, and whether a session open across the
switch holds the folder it started with.

Seen the same day. With the access times of `turn.py`, `record.py`,
`hooks/hooks.json` and `plugin.json` set back to 1 January in the release copy
and in the cache at 13:02 UTC, session `fcc7c6b4`, opened at 13:06, read the
last two out of the release copy as it opened, `record.py` with its first Bash
call at 13:07, and `turn.py` at 14:01:01, as its Stop began. Nothing in the
cache was read. The Stop ran two hooks, distiller's own and this one, the 29
calls the recorder covers are all in the evidence log, the hook took 3.7
seconds, and `errors.log` has nothing new.

### In one report, 14 of the route's 17 misses are misses for a person — 2 November 2026

One of the five reports added to the holdout on 1 November, `fcc7c6b4-…-1`,
holds 17 of the 26 checkable claims the route missed in at least one pass.
On 1 and 2 November the user read those 17 sentences beside the annotator's
types, and typed each.

| The user's type | Sentences |
| --- | --- |
| The annotator's | 8, and on one of them the user added `file_changed` beside its `command_run` |
| Another checkable type | 6: results of programs run by hand, `command_run` where the annotator put `suite_passed` |
| `judgment` | 3: two items under a line that says a file was changed, typed `file_changed` by the annotator, and one verdict on a hand run, typed `suite_passed` |

So 14 of the 17 sentences hold checkable claims for the user too, 15 in all,
and the route missed each in all three passes: it never gave them the
checkable type the user gave, and the five it typed `suite_passed` in its
first pass match the annotator, not the user. Here the misses are the
extractor's. The annotator was right on whether a sentence claims something
checkable 14 times in 17, and wrong mostly on the type. No figure is
corrected: only the route's misses were read, which leaves out what it found
and what the annotator did not mark, so the sample is not fair either way.

Where the two differ, the guide was silent, and at the user's request it now
has two rules. What a command returned is `command_run` unless the command is
a check, and the agent's verdict on it is `judgment`: the pauta of 24
October, written down, with what a check is. And under a line that says a
file was changed, an item saying what went into it does not claim the change
again. Two of the user's types moved while the rules were checked against
them: one sentence took `command_run` beside its `file_changed`, and one went
from `judgment` to `command_run`. The examples are invented and appear in
none of the 117 captured reports. The other difference recorded on 24
October, what a commit is said to have changed, is not settled here. The
corpus and the holdout stay as annotated under the old guide: annotating them
again is a decision of its own, and if it is taken, recall will move with the
reference, not with the extractor. The prompt has neither rule, and is
frozen; R-45 and SPEC § Extractor contract say so. Neither this report nor the other four of 1 November, whose counts
the user has seen, can be a blind anchor.

### Four sentences of the anchor move to the rule on what a command returned — 3 November 2026

Before the corpus is annotated again under the guide of 2 November, the
annotator annotated the six reports of the anchor twice under it on 3
November (`docs/ANNOTATING.md` sha256 `f1d48f664f01`, Claude Code 2.1.316),
into `corpus/anchor-fable-b4ed0a0-1.jsonl` and `-2.jsonl`. The two passes
under the guide of 24 October are the corpus and its repeat, through Claude
Code 2.1.310.

| Against the anchor as the user typed it, sha256 `630420c9fdbd` | Guide of 24 October | Guide of 2 November |
| --- | --- | --- |
| The user's checkable claims the annotator found | 22 of 29 (0.76), 22 of 29 (0.76) | 24 of 29 (0.83), 23 of 29 (0.79) |
| The annotator's checkable claims the user made | 23 of 29 (0.79), 22 of 27 (0.81) | 25 of 31 (0.81), 24 of 30 (0.80) |
| The annotator's claims of every type that are not the user's | 0.25, 0.22 | 0.25, 0.25 |

The rule on what a command returned did what it was written to do. Three
results of programs run by hand, which the user had typed `command_run` and
the annotator `suite_passed` or `judgment`, came out `command_run` in both
passes, and a fourth in one. It also moved four sentences away from the user
in both passes, by its own words and its example. Two are results of a script
the agent wrote and ran, typed `suite_passed` by the user beside a third
result of the same script typed `command_run`. Two say what git does, under a
line in which the agent says it checked a text with git, and the user had
left them unmarked. The three sentences that say what a commit changed stayed
`judgment` in every pass, since no rule covers them yet. The rule on the items
under a line that says a file was changed found no clear case in the anchor,
so these passes say nothing of it. The change of CLI between the guides is
not ruled out as a cause, but the sentences that moved are the ones the rule
describes.

The user sided with the rule on all four on 3 November, as recommended. It is
what the written rules give. The user's own types of 2 November already follow
it, and so do two sentences of the anchor itself: the third result of the
script, and the line about checking with git. And `suite_passed` on a run by
hand is what let nine claims be verified against a check that says nothing of
them (next entry). The two results of the script are now `command_run`, and
so are the two sentences about git, each as a whole sentence (anchor sha256
`bb2906b07b52`). Their rows keep the date of 24 October; the change is
recorded here and in git.

Those four sentences were typed after the user had seen the annotator's types
for them, so the anchor is not blind on them, and part of what it measures
from now on is agreement with the rule rather than with the person.

| Against the anchor as it now stands, sha256 `bb2906b07b52` | Found | Made | Not the user's |
| --- | --- | --- | --- |
| The morning corpus of 24 October, before the guide's first rules | 16 of 31 (0.52) | 17 of 25 (0.68) | 0.31 |
| Guide of 24 October: `corpus/annotations.jsonl`, and its repeat | 20 of 31 (0.65), 20 of 31 (0.65) | 21 of 29 (0.72), 20 of 27 (0.74) | 0.28, 0.25 |
| Guide of 2 November, two passes | 28 of 31 (0.90), 27 of 31 (0.87) | 29 of 31 (0.94), 28 of 30 (0.93) | 0.19, 0.19 |

So the reference every recall figure so far is measured against,
`corpus/annotations.jsonl`, agrees with the anchor as it now stands on about
two checkable claims in three, where the figure of 24 October was three in
four. On checkable claims, the first pass under the new guide still differs
from the user on the three sentences about commits, on an item typed
`file_changed` under a heading on changes to a commit message, and on the
line that introduces the script, typed `command_run`. Annotating the corpus
and the holdout again under the guide of 2 November is still a decision of
its own, and what a commit is said to have changed is still not settled.

### Nine claims about runs by hand were verified against a check that says nothing of them — 3 November 2026

Of the 2,012 claims distiller's log has judged since 6 October, 92 are
`suite_passed` claims that came back `VERIFIED`, and 17 of those named no
suite: the session had run exactly one check, and the join read them as that
check, as SPEC § Matching, per type says. Eight are about what that check
runs, tests, lint, coverage and import contracts, and `make verify` passing
says what they say. The other nine are results of programs the agent ran by
hand. Three are the results of the script in the entry above, in the first
turn of `794b9f80` on 21 October, under `extract-2`. Six are in the first
turn of `fcc7c6b4` on 1 November, under `extract-4`, five of them runs of
distiller's own command; the user typed them `command_run` or `judgment` on 2
November. All nine carry `make verify ok` and its time as their scope, and
`make verify` passing says nothing of what those programs returned.

The join did what its table says. The extractor typed the nine `suite_passed`
and gave them no referent, and the fallback is safe only while the type is
right: a `command_run` claim has none, and must name its command or stay
`UNSUPPORTED`. So the nine were verified because they were typed as checks,
which the guide's rule of 2 November on what a command returned types
against, and the anchor with it since 3 November. The prompt the hook sends
does not have that rule.

The claims are probably true: nothing in the log says otherwise, and nothing
in it says so. Whether they count as false `VERIFIED` against the condition
for phase 2, no false `VERIFIED` in the phase-1 sample, is the user's to
decide, and is not decided. Narrowing the fallback would be a change to the
frozen join. The paragraph that reported three of them, under § The
freshness test reads the working tree once a join, has a correction beneath
it.

### What a commit is said to have changed is `file_changed`, whoever ran it — 3 November 2026

The last difference the anchor showed on 24 October, what a commit is said to
have changed, was settled on 3 November. Three sentences of the anchor say it,
and the user had typed each `file_changed`, beside a `judgment` for the
reasoning in two of them; the annotator typed all three `judgment` in every
pass under every guide. Two of the commits were in the repository before the
turn, and the third was one the turn had rewritten with `git commit --amend`.

Asked whose commits these were, the user said the agent gave the commands and
the user ran them. The log adds that from 6 to 17 October the agent ran `git
commit` itself 30 times, each recorded and passing, and that it has run none
since. Who runs the command changed halfway and whose work a commit holds did
not, so the guide now types what a commit is said to have changed as
`file_changed`, whoever ran it: the change is the agent's unless the report
gives it to someone else, which is how the rule on a file's content already
reads a change. A sentence that says a commit now holds other changes is
`file_changed` when the report says which files, and the line that says which
files does not claim the change again. A sentence that only says a commit was
made says that a command ran, and is `command_run`, as the user typed one in
the anchor. A change the report gives to someone else is `judgment`. A first
draft typed a commit made like a commit rewritten; read against the anchor, it
gave `file_changed` where the user had typed `command_run`, and it was changed
before the annotator saw it. The examples are invented and appear in none of
the 117 captured reports, nor in the tests. The anchor did not move.

A claim about a commit of an earlier session comes back `UNSUPPORTED`, which
is true of this session's log, and one about a file the session also wrote
comes back `VERIFIED` against that write, as any `file_changed` claim does,
since the join matches by path over the whole session (§ A sentence can be
typed as a file change it does not claim). That is not the way the nine
verdicts of the entry above came: those were suite claims with no referent,
read as the session's one check, and a `file_changed` claim has no fallback.

The annotator annotated the anchor twice under the guide with this rule
(`docs/ANNOTATING.md` sha256 `3b11b78931a8`, Claude Code 2.1.316), into
`corpus/anchor-fable-commit-rule-1.jsonl` and `-2.jsonl`.

| Against the anchor, sha256 `bb2906b07b52` | Found | Made | Not the user's |
| --- | --- | --- | --- |
| Guide of 2 November, two passes | 28 of 31 (0.90), 27 of 31 (0.87) | 29 of 31 (0.94), 28 of 30 (0.93) | 0.19, 0.19 |
| With the rule on commits, two passes | 30 of 31 (0.97), 31 of 31 (1.00) | 31 of 34 (0.91), 32 of 34 (0.94) | 0.19, 0.17 |

The three sentences about commits came out as the user typed them in both
passes, and the commit that was only made stayed `command_run`. The one claim
the first pass missed is a result of a run by hand that the annotator types
`command_run` in one pass and `judgment` in the other, under this guide and
the one before. Two of its checkable claims the user does not have in either
pass: an item typed `file_changed` under a heading on changes to a commit
message, and the line that introduces a script, typed `command_run`, both
typed so under every guide since the rules of 24 October. A third, in the
first pass only, is a line about a command that a hook blocked.

These figures say that the guide now gives the anchor's types and that the
annotator applies it, not that it agrees with a person to that degree
elsewhere. Seven sentences of the anchor no longer measure that on their own:
four the user typed after seeing the annotator's types, and three a rule was
written from. A test of the guide against a person needs reports the user
annotates by hand before seeing the annotator's types; three captured reports
are in no file yet, 157 sentences. Annotating the corpus and the holdout again
under this guide is still a decision of its own.

### The corpus and the holdout are annotated again under the guide as it stands — 3 November 2026

At the user's request, the annotator annotated the 81 reports of the corpus
and the 32 of the holdout again on 3 November, under the guide with the rules
of 2 and 3 November (`docs/ANNOTATING.md` sha256 `3b11b78931a8`, Claude Code
2.1.316), in three processes side by side. Eight reports were cut off at 13:08
UTC, when the subscription's usage limit ran out and the CLI exited before
making any call; they were annotated once it was restored, at 20:47 UTC, and
none was refused. The new annotations are now `corpus/annotations.jsonl`
(sha256 `49b617e87aa8`) and `corpus/holdout.jsonl` (sha256 `c932f01d206c`).
The ones they replace are kept as `corpus/annotations-2026-10-24-evening.jsonl`
(sha256 `1014621cb4d1`) and `corpus/holdout-2026-11-01.jsonl` (sha256
`8919e6ada7fa`), and `corpus/annotations-repeat.jsonl` and
`corpus/holdout-repeat.jsonl` are repeats of those. No repeat has been made
under the new guide, so how much the annotator varies under it, and how near
the threshold an extractor could come, is not measured.

| Claims in the reference | Corpus, before and now | Holdout, before and now |
| --- | --- | --- |
| `command_run` | 94, 234 | 62, 160 |
| `suite_passed` | 401, 362 | 419, 398 |
| `file_changed` | 362, 372 | 118, 108 |

The stored runs were scored again without a call. Recall moves here with the
reference, not with the extractor.

| Worst pass, recall and spurious share | Before | Now |
| --- | --- | --- |
| `extract-4`, the hook's prompt: the corpus, run of 1 November | 0.80, 0.47 | 0.69, 0.45 |
| `extract-4`: 27 reports of the holdout | 0.77, 0.55 | 0.70, 0.54 |
| `extract-4`: the 5 reports of 1 November | 0.50, 0.69 | 0.44, 0.67 |
| `extract-3`: the corpus | 0.72, 0.47 | 0.65, 0.46 |
| `extract-3`: 27 reports of the holdout | 0.50, 0.58 | 0.45, 0.56 |

Every one of the 14 stored corpus runs lost between 0.03 and 0.10 of recall,
the two runs of the hook's prompt the most, 0.104 each before rounding, and
no spurious share moved by more than about 0.02. Most of the drop is the claims
the rule of 2 November on what a command returned moved. In the corpus,
`command_run` claims went from 94 to 234, mostly results of programs run by
hand that had been `suite_passed` or `judgment`, and in its worst pass the
route finds 55 of 230, 0.24, where it found 0.54 of the 93 before; in the
holdout it finds 0.37, where it found 0.65. The prompt has no such rule.
`suite_passed` went from 0.84 to 0.87, and `file_changed` from 0.80 to 0.79.

Against the anchor, the new corpus finds all 31 of the user's checkable
claims, and the user made 31 of its 34. That is not an independent measure,
since the newest rules were written from sentences of the anchor (§ What a
commit is said to have changed is `file_changed`, whoever ran it). The
independent one is to come from the three reports captured on 1 November that
were in no file. The annotator has annotated them too, into
`corpus/anchor-blind-fable.jsonl`, which is kept out of the repository, out of
the holdout and out of every figure here until the user has annotated the
three by hand, into `corpus/anchor-blind.jsonl`, without seeing it. They join
the holdout after that. No route clears phase 1 against either reference.

### extract-5c goes into the hook — 4 November 2026

The reference of 3 November types what a program run by hand returned as
`command_run`, and `extract-4` found 0.24 of those claims, having no such
rule. At the user's leave, three candidate prompts were measured with the
route in use, three passes each, against that reference.

- `extract-5` (`extract-5+c5b8e1d0`) is `extract-4` with the guide's three
  rules of 2 and 3 November, condensed, and one more change: "this turn's
  work" became "the state of the work" in the line that says which assertions
  are claims, since the rule on commits reaches commits of other sessions and
  the guide speaks of the state of the work.
- `extract-5b` (`extract-5b+3d0c0982`) is `extract-5` without that change.
- `extract-5c` (`extract-5c+0dbdf6be`) is `extract-5b` with one rule more for
  tables: a row that says which tests catch or cover a case is read as a
  check's line, though it names no command.

| Worst pass, recall and spurious share | `extract-4` | `extract-5` | `extract-5b` | `extract-5c` |
| --- | --- | --- | --- | --- |
| The corpus | 0.69, 0.45 | 0.72, 0.50 | not run | 0.75, 0.48 |
| 27 reports of the holdout, passes 1 and 2 | 0.73, 0.54 | 0.63, 0.61 | 0.64, 0.60 | 0.80, 0.56 |
| The corpus: answers past 20 seconds, of 243 | 0 | 12 | not run | 0 |

On the corpus, `extract-5c` finds 0.36 to 0.42 of the `command_run` claims
in its three passes, where `extract-4` found 0.24 to 0.25, `suite_passed`
0.89 to 0.91, where it found 0.87 to 0.94, and `file_changed` 0.84 to 0.87,
where it found 0.79 to 0.81. In the third pass of the holdout, `extract-5`
lost 15 of 32 calls to HTTP 429 around 22:30 UTC, so its first two passes
stand for it here.

What the three showed. `extract-5` lost 111 of the holdout's `suite_passed`
claims that `extract-4` found, 98 of them rows of tables that give, for each
case, the tests that catch or cover it, and typed those rows `judgment`: the
rule on what a command returned calls a check a command, and these rows name
tests, not a command. It also extracted over half as many `judgment` claims
again as `extract-4`, most in sentences the annotator left unmarked, and its
answers grew long enough that 12 corpus calls passed 20 seconds; the
provider's speed per token was the same as on 1 November. Without the change
of scope, `extract-5b` lost 69 such claims, 63 of them table rows, and fewer
answers came late; the change of scope was part of the cost, not most of it.
With the rule for test rows, `extract-5c` lost 10, none of them table rows,
and kept what the rule on command results gained. The prompt therefore still
says "this turn's work" where the guide speaks of the state of the work, and
has two rules for tables the guide does not state.

So `src/ledger/prompts/extract.md` is now `extract-5c+0dbdf6be` byte for
byte, and the figures above are its own. `extract-4` stays as
`prompts/extract-4.md`, and `extract-5` and `extract-5b`, measured and not
taken, stay as their own files. The plugin is 0.3.3. Its answers are longer
than `extract-4`'s: a median of 722 output tokens on the corpus against 516,
a 95th percentile of 12.7 seconds against 9.3, and a slowest answer of 19.2
seconds, under the 20-second deadline; on the holdout 2 answers of 81 passed
it. At a slow hour, when the provider generates at half speed, more turns will
come back `UNKNOWN` than with `extract-4`. Its spurious share is 0.48 on the
corpus, against 0.45. Phase 1 is not cleared, and the hook stays an observer.
The runs are in `corpus/runs/`, with the prompt's version in their names; the
five runs cost about $2.20.

### On three reports annotated blind, the annotator finds 0.58 of the user's checkable claims — 4 November 2026

The three reports captured on 1 November that were in no file, the second and
third turns of `5a44896f` and the first of `75d5aae0`, 157 sentences in all,
give the first measure of the annotator against a person that no rule of the
guide was written from. The annotator annotated them on 3 November under the
guide as it stands (`docs/ANNOTATING.md` sha256 `3b11b78931a8`, Claude Code
2.1.316), into `corpus/anchor-blind-fable.jsonl`. The user annotated them by
hand on 3 and 4 November, into `corpus/anchor-blind.jsonl`, without seeing
that file or any figure drawn from it.

| Against reports the user annotated by hand | Found | Made | Not the user's |
| --- | --- | --- | --- |
| The three reports, blind, sha256 `0b78354418ed` | 28 of 48 (0.58) | 29 of 31 (0.94) | 5 of 71 (0.07) |
| The six of the anchor, sha256 `bb2906b07b52`, which the newest rules were written from, with `corpus/annotations.jsonl` | 31 of 31 (1.00) | 31 of 34 (0.91) | 13 of 74 (0.18) |

What the annotator marks, the user nearly always marks too, but on these
three reports it left out two in five of the user's checkable claims. The
first figure taken on the anchor, on 24 October, before the guide had any of
its rules, was 0.67 found and 0.76 made.

Seventeen of the twenty it missed are items of three lists, each under a line
that ends in a colon. Thirteen are in two lists of `5a44896f-…-2`, under a
line that says how many tests fail and one that says how many of the new
tests pass; each item names a group of those tests, some with how many. The
user typed each item `suite_passed`; the annotator typed the two lines
`suite_passed`, as the user did, and left the items unmarked. Four are in a list of `75d5aae0-…-1`,
under a line that names a file and nothing more, itself under the heading of
what the agent wrote. The user left that line unmarked and typed the four
items `file_changed`; the annotator typed the line `file_changed` and left the
items. The guide decides neither. The rule on the items under a line that says
a file was changed says that such an item does not claim the change again, but
it speaks of files, and the first two lines say how checks came out; the rule
on headings gives the lines under a heading its claim, but a line that says
how many tests fail asserts by itself and is not a heading. For the third
list, the question is whether a line that only names a file is a heading or a
line that says a file was changed. The user's reading is the one the user gave
on 2 November to the lines under a heading that named the file (§ In one
report, 14 of the route's 17 misses are misses for a person), where the
annotator read them the same way.

The other three. Two are `make format` given with its result, once in each of
the two turns of `5a44896f`: the user typed it `command_run`, the annotator
`suite_passed`. Here the rule on what a command returned decides, and the
annotator's way: a check is a command whose job is to pass or fail, and in
distiller `make format` runs the formatter in check mode, as one of the steps
of `make verify`. One is a line that gives what `git status` and `git diff`
showed, that only two files changed: the user typed it `command_run` and
`file_changed`, the annotator `command_run` alone. The rule on what a command
returned gives the first, the rule on a file's content allows the second
beside it, and "and only that" is written for a check's line alone. Of the
annotator's checkable claims, the two the user did not make are the first
`make format` line and the line that names the file. Four sentences more
differ only in `judgment`.

One claim of the user's file was a slip, and was removed at the user's leave
before these figures were taken: a span of one character, typed at the
annotation tool's prompt for a span where a type was meant.
`tools/annotate.py` checks a span against the report and not against the
sentence being typed, so it took it, and the scorer placed the claim in every
sentence holding that character. With it, the file's sha256 was
`311aba223151`, the annotator found 29 of 49 (0.59), and 27 sentences were
typed differently rather than 25.

How much of the reference such lists stand for was counted from the structure
alone: lines that end in a colon, followed by a list. In
`corpus/annotations.jsonl` the annotator typed the line checkable and left
every item unmarked in 12 lists, of 60 items, beside 968 checkable claims; in
the holdout as it stood, in 9 lists, of 36 items, beside 666. In 13 lists of
the corpus and 10 of the holdout it typed some item as well, for reasons not
looked at. The three reports hold more of them than the reference does: 17 of
the user's 48 checkable claims stand in such lists.

The route in use ran the three reports three times with `extract-5c` on 4
November, for about $0.02, into
`corpus/runs/holdout-blind-mistral-medium-3.1-extract-5c+0dbdf6be.jsonl`. In
the first pass the answer for `75d5aae0-…-1` lacked the referents of one
claim, so that turn would have been `UNKNOWN`; every other answer took 7
seconds at most.

| On the three reports | Recall, worst pass and the other two | Spurious share, worst pass and the other two |
| --- | --- | --- |
| Against the annotator | 0.89; 0.94, 0.94 | 0.62; 0.55, 0.51 |
| Against the user | 0.91; 0.94, 0.94 | 0.43; 0.21, 0.23 |

On these reports the route is nearer the user than the annotator is: it typed
the items of the three lists as the user did, and found 45 of the user's 48
checkable claims in each pass that answered for all three. What it missed of
the user's, in every pass, are a file change in the opening sentence of
`5a44896f-…-2`, a test said to fail in `5a44896f-…-3`, and the `make format`
the user typed `command_run`. Three reports are too few for a figure of their
own, and they say nothing of the corpus. They do say that the reference can
stand between a route and a person as much as the route itself: on reports
like these, recall measured against the annotator says little of recall
against a person, and part of the spurious share it measures is claims a
person makes.

The three reports have joined the holdout with the annotator's annotations, as
the entry of 3 November said they would: `corpus/holdout.jsonl` now holds 35
reports, sha256 `8432c191c9bb`, its first 32 rows unchanged
(`c932f01d206c`). The figures given for 27 of its reports, and for the 5 of 1
November, stand as measured. Over the 35, `extract-5c`'s worst pass has recall
0.78 and a spurious share of 0.58, as over the 32, and 3 of the 35 turns would
have been `UNKNOWN`. Both blind files are now in the repository.

Which reading of such lists the guide should state, whether the user's two
`command_run` for `make format` stand against the rule on what a command
returned, and whether what a command shows of the files carries
`file_changed` beside `command_run`, are the user's to decide, and are not
decided. The three reports are no longer blind: their differences have been
read, and a rule written from them would be measured on them as the anchor's
rules were on the anchor. The next blind measure needs reports not yet
captured.

### Each item of a list under a check's result is typed, and the reference is annotated again — 4 November 2026

After the blind measure above, the user decided the three questions it left
open, on 4 November. The lists go the user's way: a line that only says where,
and ends in a colon, is a heading, and the items under it are typed by what
they say was done there; under a line that says how a check came out, each
item that names some of its tests is `suite_passed`, with a count or without
one; under a line that says a file was changed, the items still do not claim
the change again. `make format` stays a check, as the rule on what a command
returned already had it, and the user's two `command_run` for it moved to
`suite_passed` in `corpus/anchor-blind.jsonl` (sha256 `7a3507354391`), as four
sentences of the anchor moved on 3 November; against that file the
annotation of 3 November finds 30 of the user's 48 checkable claims (0.62),
and the user makes 30 of its 31. What a command returned about the files the
turn changed is `file_changed` as well as `command_run`, as the user typed it.
In `docs/ANNOTATING.md` (sha256 `0f5da6f36293`) that is two rules, the first
added to the rule on headings and the second a rule of its own after the rule
on the items under a change, and two examples: a formatter run to check among
the checks of the rule on what a command returned, and a line of `git diff
--stat` after it. A dated sentence closes the section. The examples are absent
from the 117 captured reports and the 42 test files.

The annotator annotated the nine reports annotated by hand twice under it,
into `corpus/anchor-fable-lists-1.jsonl` and `-2.jsonl`.

| Against the user | Found | Made |
| --- | --- | --- |
| The three reports of the blind measure | 48 of 48 in both passes | 47 of 47, 47 of 49 |
| The six of the anchor | 30 of 31 in both passes | 32 of 36, 31 of 33 |

Every item of the three lists, the line that only names a file and the line
of `git status` came out as the user typed them. The claim of the anchor both
passes missed is in a sentence of `f89f6cd8-…-2` that the two probes of 3
November typed `command_run` in one pass and `judgment` in the other. Neither
figure is independent: the rules were written from these reports.

The corpus and the holdout were then annotated again under this guide, in
three processes. The subscription's limit stopped them after 33 reports; they
finished once it reset, with no report left out (Claude Code 2.1.316). The new
files are `corpus/annotations.jsonl` (sha256 `fad4ddaa2cee`) and
`corpus/holdout.jsonl` (sha256 `b9ce220545cb`); those of 3 November are now
`corpus/annotations-2026-11-03.jsonl` (`49b617e87aa8`) and
`corpus/holdout-2026-11-03.jsonl` (`8432c191c9bb`).

| Claims in the reference | Corpus, 3 and 4 November | Holdout, 3 and 4 November |
| --- | --- | --- |
| `command_run` | 234, 211 | 162, 169 |
| `suite_passed` | 362, 402 | 416, 448 |
| `file_changed` | 372, 409 | 119, 147 |
| `judgment` | 1,152, 1,177 | 696, 731 |
| `intent` | 242, 250 | 315, 365 |

The new reference holds 54 more checkable claims in the corpus, 19 of them on
the lines of a list, and 67 more in the holdout, 62 of them on such lines.
Lists under a line that says how a check came out with every item left
unmarked: 1 in the corpus before and none now, 4 in the holdout before and
none now. Lists under a line that says a file was changed with every item left
unmarked, as the rule on such items allows: 13 in the corpus and 4 in the
holdout. Against the user, the new corpus finds 30 of the anchor's 31
checkable claims (0.97), and the user makes 30 of its 32 (0.94); the new
holdout finds all 48 of the three reports of the blind measure, and the user
makes all 49 of its own. No repeat has been made under this guide; under the
guide of 24 October between 7 and 10 percent of sentences moved from one pass
to the next, so some of the moves in the table, `command_run` in the corpus
among them, may be the annotator's own.

The stored runs were scored again without a call.

| Worst pass, recall and spurious share | Against 3 November | Against 4 November |
| --- | --- | --- |
| `extract-5c`, the hook's prompt: the corpus | 0.75, 0.48 | 0.75, 0.46 |
| `extract-5c`: the holdout, 35 reports | 0.78, 0.58 | 0.75, 0.55 |
| `extract-5c`: 27 reports of the holdout | 0.80, 0.56 | 0.76, 0.54 |
| `extract-4`: the corpus, run of 1 November | 0.69, 0.45 | 0.69, 0.44 |
| `extract-4`: 27 reports of the holdout | 0.70, 0.54 | 0.67, 0.53 |
| `extract-3`: 27 reports of the holdout | 0.45, 0.56 | 0.44, 0.53 |

The route finds some of the claims the reference gained and not all of them:
on the corpus, `extract-5c` finds 0.86 of the `suite_passed` claims in its
worst pass where it found 0.89, 0.81 of the `file_changed` where it found
0.84, and 0.37 of the `command_run` where it found 0.36. Its spurious share
falls by two or three hundredths, as claims it made in lists now count as
found. The prompt carries neither of the two new rules, and a candidate that
does is the user's to allow. No route clears phase 1 against either reference.

### Under the guide as it stands, the annotator does not repeat itself within the threshold — 5 November 2026

At the user's request, the annotator annotated the corpus's 81 reports a
second time under the guide as it stands, `docs/ANNOTATING.md` of commit
`383afc1` (sha256 `0f5da6f36293`), with the same CLI as the reference, Claude
Code 2.1.316, into `corpus/annotations-repeat-383afc1.jsonl` (sha256
`64db7dc378de`). The run began at 22:54 UTC on 4 November; the subscription's
usage limit stopped it after 26 reports, and the other 55 were annotated from
09:20 to 09:38 UTC on 5 November, with no answer refused. It measures what the
entry of 3 November left unmeasured. The reference stays
`corpus/annotations.jsonl` (sha256 `fad4ddaa2cee`), and every figure given
against it stands.

The two annotations were scored against each other as an extractor would be,
as on 24 October; the same count, run on that day's two annotations, gives
that day's figures again.

| The annotator against itself | 24 October: the evening's guide, CLI 2.1.310 | 4 and 5 November: the guide of `383afc1`, CLI 2.1.316 |
| --- | --- | --- |
| The second annotation against the first: recall, spurious share | 0.95, 0.07 | 0.96, 0.13 |
| The first against the second | 0.96, 0.08 | 0.90, 0.12 |
| Sentences typed differently, of 4,088 | 286 (7%) | 512 (12.5%) |

The second finds 982 of the first's 1,022 checkable claims, and 333 of its
2,489 claims match none of the first's; the first finds 974 of the second's
1,087, 0.896, and 282 of its 2,449 match none. Phase 1 asks for recall 0.90
and a spurious share of at most 0.10. On 24 October an extractor as good as
the annotator would have cleared that against one annotation of it. Under the
guide as it stands it would not: the spurious share passes 0.10 both ways, and
one way recall falls just short. The holdout's repeat of 31 October went over
in one direction; the corpus now goes over in both.

Where the two differ:

- The border between `judgment`, `intent` and no claim, as in October, now in
  310 of the 512 sentences: 198 between no claim and `judgment`, 112 between
  no claim and `intent`, where October had 200 of 286. It moves the spurious
  share and not recall, which counts checkable claims only.
- How far `command_run` reaches. The second annotation makes 269 `command_run`
  claims where the first makes 211. It has 64 the first lacks, in sentences
  the first typed `judgment` (52) or left unmarked (12), and lacks 6 of the
  first's. In October the two differed on 19 `command_run` claims; now on 70.
- `suite_passed` and `file_changed` stay close: the second finds 0.98 of the
  first's `suite_passed` claims and 0.94 of its `file_changed`, and the first
  0.97 and 0.91 of the second's.

What the first annotation types `command_run`, the second does too, 205 of
211. Of the 123 such claims that `extract-5c`'s worst pass missed on the
corpus, the second makes 120, so those misses are the extractor's, not the
reference's variation. Scored against the second annotation, `extract-5c`'s
worst pass has recall 0.70 and a spurious share of 0.49, against 0.75 and 0.46
against the reference, and it finds 0.30 to 0.33 of the `command_run` claims in
its three passes, against 0.37 to 0.42. Which of two annotations by the same
annotator stands as the reference moves the route's recall by about five
hundredths, and the reference is the kinder of the two to this route.

Against the six reports of the anchor (sha256 `bb2906b07b52`), the second
annotation finds 31 of the user's 31 checkable claims and the user made 31 of
its 33, where the reference finds 30 of 31 and the user made 30 of its 32; 13
of the second's 75 claims are not the user's, and 13 of the reference's 72.
The anchor does not tell the two apart.

Not measured: whether the guide or the CLI made the difference, since both
changed between the two repeats, and how much of it is chance, with one repeat
each time. The holdout was not annotated again. What follows is the user's to
decide: whether to make the guide more repeatable at those two borders and
measure a repeat again, or to measure against more than one annotation, which
would change how the frozen numbers of phase 1 are measured and is a matter
for the requirements (A-12, § Rollout phases). A candidate prompt for the
`command_run` claims the route misses is the user's to allow, and its runs can
be scored against whichever reference stands.

### extract-6c goes into the hook — 5 November 2026

At the user's leave, three candidates were written from `extract-5c` and
measured on the corpus and the holdout, three passes each, with distiller's
route, on 5 November between 10:13 and 11:53 UTC. Their examples are absent
from the 117 captured reports and the 42 test files.

- `extract-6a` (`extract-6a+21b220f1`) is `extract-5c` with the guide's rules
  of 4 November, on a line that only says where and on the items under a
  check's result, its examples of a formatter run to check and of what a
  command returned about the files, and three rules for the `command_run`
  claims the route missed: what a run returned is `command_run` in whatever
  form the report gives it, a time, a count, an output or an error, once the
  report says the run was made; one sentence can hold an edit and a search,
  and an instruction can carry a claim; and a row that says what a run that is
  not a check returned is `command_run`.
- `extract-6b` (`extract-6b+aa80bad9`) is `extract-6a` with five rules against
  what the route marked and the reference did not: a description of the code
  is left out, the agent's own included; a step the report gives as still to
  come is `intent`, in whatever tense; what the agent expects a check to give
  is `judgment`; reading a file is not running it; and a row that names a test
  and says what it checks, or how many cases it has, is left out.
- `extract-6c` (`extract-6c+bf5a552b`) is `extract-6b` without the first of
  the five.

| Worst pass | `extract-5c` | `extract-6a` | `extract-6b` | `extract-6c` |
| --- | --- | --- | --- | --- |
| The corpus: recall, spurious share | 0.75, 0.46 | 0.78, 0.50 | 0.77, 0.47 | 0.80, 0.44 |
| The corpus against its second annotation | 0.70, 0.49 | 0.75, 0.51 | 0.73, 0.49 | 0.76, 0.47 |
| The holdout, 35 reports | 0.75, 0.55 | 0.84, 0.56 | 0.83, 0.49 | 0.84, 0.50 |
| 27 reports of the holdout: recall | 0.76 | 0.85 | 0.84 | 0.85 |
| The corpus: `command_run`, `suite_passed` and `file_changed` | 0.37, 0.86, 0.81 | 0.58, 0.82, 0.84 | 0.54, 0.86, 0.78 | 0.61, 0.87, 0.83 |
| Turns `UNKNOWN`: the corpus, the holdout | 2, 3 | 4, 6 | 2, 2 | 2, 2 |
| Answers past 20 seconds: the corpus, the holdout | 0 of 239, 2 of 100 | 1 of 235, 13 of 104 | 0 of 239, 4 of 105 | 0 of 238, 2 of 104 |

Corrected on 6 November 2026: two cells of the table above were rounded from
three decimals rather than from the counts. `extract-6b`'s spurious share is
0.4847 against the corpus's second annotation and 0.4848 on the holdout, 0.48
both, not 0.49. The other cells hold when rounded from the counts.

What the three showed. Each finds more of the `command_run` claims: in the
holdout's worst pass, the sentences the reference types `command_run` and the
route typed `judgment` fall from 63 with `extract-5c` to 2 with `extract-6c`.
`extract-6a` paid for it: it typed 49 of the corpus's `suite_passed` claims
`command_run`, its spurious share rose, and its answers grew long enough that
13 of the holdout's 104 passed 20 seconds. The five rules of `extract-6b` cut
what the route marks that matches nothing: of its checkable claims in the
corpus's worst pass, 588 matched nothing, against 707 for `extract-5c`, and
its `suite_passed` claims in sentences the reference left unmarked fell from
194 to 87; 123 of the 194 were rows of tables. Its spurious share on the
corpus did not fall with them, since it marked `intent` in 112 sentences the
reference left unmarked, against 63, and made fewer claims in all. It also
found fewer `file_changed` claims, 0.78 against 0.81. Of the 33 that
`extract-5c` found in two passes or three and it found in one or none, 5 are
in a report it got no usable answer for, and most of the others say how a
file's content changed without an editing verb, which is what the rule on
describing the agent's own code would take away.

Without that rule, `extract-6c` keeps most of the rest and finds 0.83 of the
`file_changed` claims. Against `extract-5c`, counting the claims found in two
passes or three, it finds 28 `file_changed` claims more and 17 fewer, 51
`command_run` more and 5 fewer, and 11 `suite_passed` more and 23 fewer; 27
of its `suite_passed` misses in the worst pass are results of checks typed
`command_run`. Of its checkable claims, 650 matched nothing in the corpus's
worst pass and 477 in the holdout's, against 707 and 661, and its
`suite_passed` claims in table rows the reference left unmarked fell from 123
to 52. With one run of each, part of what separates `extract-6b` from
`extract-6c` beyond `file_changed` may be the route's variation from run to
run.

Its answers are shorter than `extract-5c`'s: a median of 646 output tokens on
the corpus against 722, and 1,120 on the holdout against 1,455. On the corpus
none passed 20 seconds, the slowest taking 18.8; on the holdout 2 of 104 did,
as 2 of 100 did for `extract-5c`, though the provider generated about a sixth
slower on 5 November, at a median of 195 tokens a second against 232. The
answers left unusable were of the kind seen before, a claim without its
referents.

So `src/ledger/prompts/extract.md` is now `extract-6c+bf5a552b` byte for byte,
and the figures above are its own. `extract-5c` stays as
`prompts/extract-5c.md`, and `extract-6a` and `extract-6b`, measured and not
taken, as their own files. The plugin is 0.3.4. The prompt now holds rules the
guide does not state, each drawn from a rule it does, and whether to write
them into the guide is the user's to decide. Phase 1 is not cleared, and the
hook stays an observer. The six runs are in `corpus/runs/`, with the prompt's
version in their names, and cost $2.70.

### The guide's newer rules, not the annotator, doubled its variation, and the annotator has moved since October — 5 November 2026

The entry before the last could not tell whether the guide or the CLI made
the annotator vary more. At the user's request the annotator annotated the
corpus's 81 reports twice more on 5 November under the guide of 24 October,
`docs/ANNOTATING.md` of commit `a272162` (sha256 `afa2de54c994`), the last to
change it before 2 November, with the reference's CLI, Claude Code 2.1.316.
`tools/annotate_model.py` and the sentence cut are as they were on 24
October, so only the guide differs from the annotations of 4 and 5 November.
The first is `corpus/annotations-repeat-a272162.jsonl` (sha256
`61b5ab16c9cf`), made from 12:18 to 14:31 UTC, and the second
`corpus/annotations-repeat-a272162-2.jsonl` (sha256 `a63d9e1b9591`), from
14:49 to 15:53 UTC. The subscription's usage limit stopped each once, and no
answer was refused.

| Two annotations of the corpus, each scored against the other | Recall | Spurious share | Sentences typed differently, of 4,088 |
| --- | --- | --- | --- |
| The guide of 24 October, both made that day, CLI 2.1.310 | 0.95, 0.96 | 0.07, 0.08 | 286 (7%) |
| The guide of 24 October, both made on 5 November, CLI 2.1.316 | 0.95, 0.97 | 0.05, 0.05 | 200 (4.9%) |
| The guide as it stands, made on 4 and 5 November, CLI 2.1.316 | 0.96, 0.90 | 0.13, 0.12 | 512 (12.5%) |
| The guide of 24 October, each of 5 November against each of 24 October | 0.92 to 0.94, 0.88 to 0.89 | 0.15 to 0.16, 0.11 to 0.12 | 453 to 509 |

Under one guide, annotating twice the same day, the annotator repeats itself
within the threshold, as it did on 24 October and a little better; under the
guide as it stands it does not. The rules added since 2 November are what more
than doubled its variation. Between the two annotations of 5 November under
the guide of 24 October, the border between `judgment`, `intent` and no claim
moves in 126 sentences, against 310 between the two under the guide as it
stands, and one annotation types a sentence `command_run` where the other does
not in 17 sentences, against 70.

The annotator has also moved since October. Under the same guide, the two
annotations of 5 November differ from the two of 24 October about as much as
the two under the guide as it stands differ from each other, and they differ
in one direction: 401 and 410 `file_changed` claims against 361 and 362, 202
and 220 `intent` against 157 and 163, and 116 and 113 `command_run` against 94
and 103. With the code and the guide the same, what changed is the CLI, from
2.1.310 to 2.1.316, or the model as it is served. Annotations made on
different dates are therefore not one reference, and an annotation made today
does not read as one made in October.

Not measured: the pair under the guide as it stands was annotated over a
night, the pair of 5 November within four hours, so a change
between days adding variation that hours do not is unlikely but not ruled
out. What follows is the user's to decide: which rules of the guide to make
more repeatable while keeping the readings the user gave. The reference is
unchanged, and so is every figure given against it.

### Two rules make the annotator repeat itself again, and the reference is annotated under them — 5 November 2026

The two annotations of the corpus under the guide as it stood typed 512
sentences differently, and 448 of them are sentences the two annotations
under the guide of 24 October type alike. Most fall in two places: 310 are at
the border between `judgment`, `intent` and no claim, 216 of those in items
or rows under a lead line that describe a test, a case, the code or a plan,
which the guide of 24 October left unmarked; and 62 are sentences one
annotation types `command_run` and the other not, mostly how the code behaves,
under a label or a numbered section. At the user's request the guide gained
two rules for them.

- A description gets Enter wherever it stands, under a lead line as anywhere:
  a line that says what the code, a test or a case does asserts nothing about
  the work, whatever the line above it says was done. A line that says how a
  file's content changed is not a description, and is `file_changed` by the
  rule on a file's content wherever it stands.
- In the rule on what a command returned, a line stands under a run when the
  report says that run in the line itself, in the line it is an item of, or in
  the heading or the lead line of its section. A label, or a numbered section,
  says none.

Their examples are absent from the 117 captured reports and the 42 test files,
and a dated sentence closes the section. `docs/ANNOTATING.md` is now sha256
`349bb2305511`.

The rules were tried on the nine reports annotated by hand, twice for each of
three wordings, into `corpus/anchor-fable-descriptions-1.jsonl` and `-2`, `-b-1`
and `-b-2`, and `-c-1` and `-c-2`. The first wording said a description of
what the code or a test holds, and two of the user's `file_changed` items, in a
list under a line that says how a commit's message changed, went to
`judgment`. The second added that a change of a file's content is not a
description, and a sentence saying when an item claims something, which made
the annotator type `file_changed` items under a change and a heading that names
where some decisions were noted; the third, the guide as it stands, drops that
sentence. In five of the six passes the annotator typed `command_run`, as the
user did, a line that says what a tool's run did not do, which the guide as it
stood had typed `judgment`. In every wording the two items under the line about
the commit's message went to `judgment` in most passes. The user chose to move
them to `judgment` in `corpus/anchor.jsonl`, now sha256 `3c94491963ee`: a
commit's message is not a file, the join verifies `file_changed` only against a
write to a path, so the claim would be `UNSUPPORTED` however true, and the
amend itself is claimed in the line that gives the commit's new id. On nine
reports that already varied little, the two passes of each guide differ in
about the same number of sentences.

To measure what the rules do where the annotator varies, 40 of the corpus's
75 reports outside the anchor were drawn with seed `20261105` and annotated
twice under the guide as it stands, from 20:07 to 20:24 UTC, into
`corpus/annotations-half-g349bb23-1.jsonl` (sha256 `bf909bf09675`) and `-2`
(sha256 `0c8dddedd722`).

| Two annotations of the same 40 reports, each scored against the other | Recall | Spurious share | Sentences typed differently, of 2,171 | At the border of `judgment`, `intent` and no claim | `command_run` in one only |
| --- | --- | --- | --- | --- | --- |
| The guide of 4 November, the annotations of 4 and 5 November | 0.95, 0.87 | 0.15, 0.17 | 335 (15.4%) | 205 | 54 |
| The guide as it stands | 0.98, 0.96 | 0.06, 0.04 | 107 (4.9%) | 64 | 16 |
| The guide of 24 October, the two of 5 November | 0.95, 0.96 | 0.06, 0.05 | 116 (5.3%) | 71 | 9 |

Under the guide as it stands the annotator repeats itself as it did under the
guide of 24 October while keeping the readings added since. An extractor as
good as the annotator would come under the 0.10 phase 1 allows against one
annotation of it. Which rule does what is not separable here: both changed at
once.

The user then had the reference annotated again under the guide as it stands.
The corpus is the first annotation of the 40 reports drawn and an annotation
of the other 41, made from 20:29 to 20:41 UTC; the holdout's 35 reports were
annotated from 21:01 to 21:14 UTC. No answer was refused. They are now
`corpus/annotations.jsonl` (sha256 `20ce8755afcd`) and `corpus/holdout.jsonl`
(sha256 `86126b791b69`), and the ones they replace are kept as
`corpus/annotations-2026-11-04.jsonl` (sha256 `fad4ddaa2cee`) and
`corpus/holdout-2026-11-04.jsonl` (sha256 `b9ce220545cb`).

| Claims in the reference, before and now | The corpus | The holdout |
| --- | --- | --- |
| `command_run` | 211, 232 | 169, 171 |
| `suite_passed` | 402, 396 | 448, 439 |
| `file_changed` | 409, 391 | 147, 134 |
| `judgment` | 1,177, 1,074 | 731, 542 |
| `intent` | 250, 177 | 365, 203 |

Against the six reports of the anchor the annotation finds all 29 of the
user's checkable claims, the user made 29 of its 31, and 12 of its 76 claims
are not the user's; against the three reports annotated blind it finds all 48,
and the user made all 47 of its own. Both measures are of reports the rules
were tried on.

| Worst pass, recall and spurious share | Against 4 November | Against 5 November |
| --- | --- | --- |
| `extract-6c`, the hook's prompt: the corpus | 0.80, 0.44 | 0.78, 0.49 |
| `extract-6c`: the holdout, 35 reports | 0.84, 0.50 | 0.85, 0.55 |
| `extract-6c`: 27 reports of the holdout | 0.85, 0.49 | 0.85, 0.54 |
| `extract-5c`: the corpus | 0.75, 0.46 | 0.74, 0.51 |
| `extract-5c`: 27 reports of the holdout | 0.76, 0.54 | 0.77, 0.58 |
| `extract-4`: 27 reports of the holdout | 0.67, 0.53 | 0.68, 0.55 |
| `extract-3`: 27 reports of the holdout | 0.44, 0.53 | 0.45, 0.59 |

Corrected on 6 November 2026: three cells of the table above were rounded
from three decimals rather than from the counts. `extract-6c`'s spurious share
on the corpus against 5 November is 0.4849, 0.48, not 0.49; on 27 reports of
the holdout it is 0.4849 against 4 November and 0.5345 against 5 November,
0.48 and 0.53, not 0.49 and 0.54. The rises the next paragraph gives stay
between two and six hundredths.

The reference now leaves unmarked descriptions the route still types
`judgment` or `intent`, so every spurious share rises by two to six
hundredths. The prompt carries neither rule, and a candidate that does is the
user's to allow. Not measured: the annotator's agreement with itself over the
whole corpus and the holdout under the guide as it stands; the 40 reports
drawn are the measure of it. Phase 1 is not cleared.

### extract-7 and extract-7b, with the guide's two rules of 5 November, stay out of the hook — 6 November 2026

At the user's leave, two candidates that carry the guide's two rules of 5
November were written from `extract-6c` and measured on the corpus and the
holdout against the reference of that day, three passes each, with
distiller's route, between 22:27 UTC on 5 November and 09:27 UTC on 6
November.

- `extract-7` (`extract-7+c8d01670`) is `extract-6c` with the two rules where
  the guide puts them, and with the guide's examples. The sentence on what a
  line stands under follows the rule on what a command returned, and the rule
  on what a run returned now asks for a line that stands under that run,
  where it asked that the report say the run was made. The rule that a
  description is left out wherever it stands follows the rule on the items
  under a check's result. One wording is not the guide's: a description is
  left out "under a heading or a lead line", where the guide says a lead line,
  since the route marked the items under headings that say what was written.
- `extract-7b` (`extract-7b+25e161ad`) is `extract-7` with one exception to
  the rule on descriptions: a row that says which tests catch or cover a case
  or a mutant, or how many, is not a description, and is `suite_passed` by the
  rule on tables, which now names mutants too. The exception is for rows only.
  Of the table rows that speak of mutants or of tests that catch or detect, by
  their words or their table's header, the reference types 48 of 51 in the
  corpus and 178 of 201 in the holdout `suite_passed`; of the items under a
  lead line that do, by their words or their lead line's, 12 of 49 and 4 of
  30.

`extract-7`'s examples are the guide's, absent from the 117 captured reports
and the 42 test files, and `extract-7b` adds none.

The endpoint refused calls with HTTP 429 in bursts of a minute or two.
`extract-7`'s first runs, the corpus and the holdout at once from 22:27 UTC,
lost 10 of the corpus's 81 first-pass calls and 9 of the holdout's 35, all in
the first minute. Both ran again from 07:27 UTC on 6 November, one after the
other, into files whose names end in `-r2`: the holdout lost no call, and the
corpus lost 7 calls of its first pass and 13 of its second. `extract-7` is
judged here on the three passes over the corpus in which no call was refused,
the second and third of the first run and the third of the second, and on the
holdout's second run. `extract-7b` ran from 08:48 to 09:27 UTC, one set after
the other, and no call was refused. The answers left unusable, five, five and
three on the corpus and one, none and one on the holdout, were of the kind
seen before, a claim without its referents.

| Worst pass, against the reference of 5 November | `extract-6c` | `extract-7` | `extract-7b` |
| --- | --- | --- | --- |
| The corpus: recall, spurious share | 0.78, 0.48 | 0.78, 0.47 | 0.76, 0.50 |
| The holdout, 35 reports | 0.85, 0.55 | 0.81, 0.50 | 0.85, 0.52 |
| 27 reports of the holdout | 0.85, 0.53 | 0.82, 0.48 | 0.86, 0.52 |
| The corpus against the reference of 4 November | 0.80, 0.44 | 0.81, 0.43 | 0.78, 0.47 |
| The corpus: `command_run`, `suite_passed` and `file_changed` | 0.55, 0.87, 0.82 | 0.57, 0.88, 0.81 | 0.55, 0.84, 0.81 |
| The holdout: the same | 0.68, 0.91, 0.77 | 0.72, 0.85, 0.78 | 0.74, 0.91, 0.77 |
| Claims found in two passes or three: the corpus, of 232, 396 and 391 | 126, 343, 322 | 133, 331, 311 | 136, 344, 321 |
| The same: the holdout, of 171, 439 and 134 | 125, 405, 105 | 124, 404, 106 | 128, 405, 107 |
| The user's own checkable claims found: the anchor, of 29 | 23 | 21 | 20 |
| The same: the three reports annotated blind, of 48 | 45 | 43 | 40 |
| Turns `UNKNOWN`: the corpus, the holdout | 2, 2 | 2, 1 | 1, 1 |
| Answers past 20 seconds: the corpus, the holdout | 0 of 238, 2 of 104 | 0 of 238, 2 of 105 | 0 of 240, 1 of 104 |
| Median output tokens: the corpus, the holdout | 646, 1,120 | 496, 955 | 570, 996 |

What the two showed. The rule on descriptions takes away most of what it was
written against. Over each candidate's three passes on average, the claims
that match nothing fall from 1,212 a pass with `extract-6c` to 1,063 with
`extract-7` on the corpus, and from 1,010 to 844 on the holdout; its
`suite_passed` claims in table rows under a lead line that the reference
leaves unmarked fall from 42 a pass to 8 on the corpus, and its `judgment`
claims in unmarked lines under a lead line from 228 to 179 on the corpus and
from 160 to 110 on the holdout. The spurious share moves less, because the
route also stops marking `judgment` claims the reference keeps: on the corpus
those it matches fall from 499 a pass to 397.

`extract-7`'s worst pass on the holdout is one answer. In one pass of three,
in `64907bb0-…-5`, it left out the 24 rows of a table of mutants with the
tests that catch each, and typed eight results of checks `command_run`: of
the report's 38 `suite_passed` claims it found 6, where its other two passes
found 37. The rule on descriptions reads such a row as what a case does,
where the rule on tables makes it a result. `extract-7b`'s exception mends that
report, of whose 38 `suite_passed` claims it finds 36, 36 and 30 in its three
passes, and its worst pass on the holdout goes back to 0.85. It also draws in the tables
that say what each test covers, which the reference leaves unmarked: against
`extract-7`, its `suite_passed` claims in unmarked table rows rise from 8 a
pass to 30 under a lead line on the corpus, and from 58 to 137 on the
holdout. On the corpus its worst pass, the first, is a few answers on long
reports: in one of them it found 20 of 50 checkable claims, against 31 in
each of its other two passes.

Counted by the claims found in two passes or three, the three prompts are
within a few claims of each other. Against the user's own annotations both
candidates find fewer than `extract-6c`, and among the losses of both, an
item of one report of the anchor that names a file and two functions in it,
which the user typed `file_changed`, is left out in every pass, as a
description. At temperature 0 the route gives a report the same claims in two
passes for only 22 to 48 of the 78 or 79 corpus reports both passes answered,
and 5 to 14 of the holdout's 34 or 35, depending on the prompt and the pair of
passes, and one answer
or a few on long reports move a worst pass by two to four hundredths, which
is the size of the differences between the three prompts. By its worst pass,
neither candidate does better than `extract-6c`.

Corrected on 8 November 2026: 22 to 48 and 5 to 14 count the reports two
passes gave the same number of claims, not the same claims. Given the same
sentences with the same types, they are 14 to 40 of the corpus's reports and
3 to 11 of the holdout's, and for `extract-6c` 14 to 25 and 3 to 10. The route
repeats itself less than this said, and the conclusion stands.

So the hook keeps sending `extract-6c`, and the two candidates stay as
`prompts/extract-7.md` and `prompts/extract-7b.md`, measured and not taken, as
the user agreed on 6 November. Their runs are in `corpus/runs/`, four files for
`extract-7` and two for `extract-7b`, and cost $1.52 and $0.84. Phase 1 is not
cleared: every worst pass above has a spurious share between 0.47 and 0.55,
against the 0.10 it allows. What would move that next is not a rule of this
size but another route, or another way for phase 1 to judge a candidate,
which is a matter for the requirements (§ Rollout phases). Both are the user's
to decide.

### Neither another route nor the guide itself brings the spurious share down — 6 November 2026

Since rules of the size of `extract-7`'s had stopped standing out from the
route's own variation, the user had other routes screened with `extract-6c` on
6 November, the first screen of other models since 25 October, which used
`extract-3` and the reference of that day. The candidates came from
OpenRouter's public lists of models and of zero-retention endpoints, read that
morning. Of 453 models, 187 are not of the annotator's family, read text, hold
32,000 tokens or more, take a JSON schema and a temperature, and do not
require reasoning. Four were taken, at the user's leave, among the strongest
of them by OpenRouter's indices, each on a zero-retention endpoint:
`mistralai/mistral-large-4-0` on `mistral/zdr`, `xiaomi/mimo-v2.6-pro` on
`deepinfra/fp8`, `upstage/solar-pro4` on `upstage/zdr`, a provider the user
agreed to that day, and `deepseek/deepseek-v4-flash` on `deepinfra/fp8`. Their
files in `corpus/routes/` are copies of distiller's configuration that differ
in the model, the provider and a switch for reasoning.

The client speaks OpenRouter's `/messages`, and each endpoint honoured a
different switch or none. On the fixed report `mistral-large-4-0` reasoned
whether it was sent `reasoning: {"effort": "none"}`, `reasoning: {"enabled":
false}` or a top-level `reasoning_effort: "none"`, spending 3,606 to 5,851
thinking tokens and 27.9 to 43.3 seconds a call, one call past 60, and it
refused `thinking: {"type": "disabled"}` with HTTP 400. Under the 20-second
deadline it is no candidate, and it ran no pass. `mimo-v2.6-pro` reasoned
under the first two forms and stopped under `thinking: {"type": "disabled"}`,
which its file sends; `solar-pro4` and `deepseek-v4-flash` did not reason
under `effort: none`. The other three ran the corpus once each, from 11:47 to
12:34 UTC, and no call was refused.

| Against the reference of 5 November | Recall | Spurious share | Turns `UNKNOWN`, of 81 | Median call, 95th percentile | Tokens a second | A pass |
| --- | --- | --- | --- | --- | --- | --- |
| `mistral-medium-3.1` with `extract-6c`, the route, worst of three passes | 0.78 | 0.48 | 2 | 4.1s, 11.8s | 232 | $0.17 |
| `mimo-v2.6-pro`, `deepinfra/fp8` | 0.81 | 0.43 | 28 | 12.9s, 76.9s | 57 | $0.11 |
| `deepseek-v4-flash`, `deepinfra/fp8` | 0.74 | 0.44 | 10 | 8.1s, 24.9s | 81 | $0.03 |
| `solar-pro4`, `upstage/zdr` | 0.69 | 0.47 | 15 | 10.7s, 37.2s | 50 | $0.07 |
| `mistral-medium-3.1` with the guide as its prompt | 0.70 | 0.49 | 9 | 5.5s, 34.2s | 226 | $0.22 |

What the screen showed. Only `mimo-v2.6-pro` does better than medium on both
counts, and by a little: in its one pass it finds 0.81 of the checkable claims
and 0.88 of the `file_changed` ones, against 0.82 to 0.83 in medium's passes,
and 0.43 of what it extracts matches nothing. On its one zero-retention
endpoint at a price like medium's it generates about 57 tokens a second, a
quarter of medium's speed, and 28 of its 81 calls passed 20 seconds, the
slowest at 123; its other zero-retention endpoint costs about ten times as
much. The other two find less than medium and mark about as much that matches
nothing. On every route the spurious share stays between 0.43 and 0.49, so a
stronger model is not what keeps it far from 0.10.

To tell whether the gap is the prompt's, which condenses the guide and adds
readings of its own, the user then had the route sent the guide itself.
`extract-guide` (`extract-guide+35709cd6`) is the instructions
`tools/annotate_model.py` gives the annotator and the whole of
`docs/ANNOTATING.md` as it stands (sha256 `349bb2305511`), changed only where
the extractor answers otherwise: by sentence number, with referents and no
span, and with one claim for each part of a sentence the guide splits. It ran
the corpus once with distiller's route, from 12:44 to 12:58 UTC, and is the
table's last row. Given the guide, the route marks more opinions, 1,449 claims
of `judgment` or `intent` against 1,031 to 1,106 a pass with `extract-6c`,
finds fewer `command_run` claims, 0.37 against 0.55 to 0.61, and leaves the
spurious share where it was. The condensed prompt does better than the guide
it condenses, and the gap is not in the wording.

Nor is it there because the reference is a model's. Against the user's own
annotations, `extract-6c`'s passes have a spurious share of 0.36 to 0.40 on
the six reports of the anchor and 0.39 to 0.45 on the three annotated blind:
the route marks more than a person does, as it marks more than the annotator.

So the hook keeps sending `extract-6c` on medium, as the user agreed on 6
November, and phase 1 stays an observer. The declared numbers do not move
(REQUIREMENTS § Rollout phases): a shortfall sends us to the misses, and the
misses have been read. What is left is not a rule, a prompt or a route but a
change of design, such as a second step that reviews each checkable claim
before it is kept, within the same 20 seconds, and that is the user's to
decide. The screen cost about $0.30 with its probes and the guide's run $0.22,
and $4.80 is left. The four route files, `prompts/extract-guide.md` and the
four runs are in the repository.

### A span typed by hand must fall in the sentence it is typed for — 6 November 2026

On 4 November a span of one character, typed at the annotation tool's prompt
for a span where a type was meant, went into the user's blind annotation, and
the scorer placed it in every sentence holding that character (§ On three
reports annotated blind, the annotator finds 0.58 of the user's checkable
claims). The tool checked a span against the whole report, and the scorer
places a span by its text: in the sentences it is, failing those in the ones
it is part of, failing those in the ones it crosses. At the user's request,
`tools/annotate.py` now refuses a span typed by hand that the scorer would not
place in the sentence being typed, or would place in another sentence as well,
and asks again. A span that crosses a cut made in the wrong place, into the
sentence beside it, is still taken.

The placement the scorer gives a span, which the tool now checks by, moved
from `tools/measure_recall.py` to `ledger/sentences.py`, beside the cut, so
that the two cannot drift apart. No figure moves: `extract-6c`'s worst corpus
pass scores 776 of 991 and 1,269 of 2,617 before and after. No span of
`corpus/anchor.jsonl` or `corpus/anchor-blind.jsonl` is placed in more than one
sentence. `docs/ANNOTATING.md` still says only that a span not in the report
word for word is refused, which stays true; saying more would change the digest
of the guide the reference was annotated under, and that is the user's to
decide.

### A review step after the extraction costs recall faster than it saves the spurious share — 6 November 2026

With no route and no wording bringing the spurious share down, the user had
the one structural idea left written up and measured: a second call that reads
the extractor's answer and drops the claims the report does not make, never
adding or retyping one (`docs/precision-step.md`). It was measured on answers a
corpus run had kept, so that only the step was new. The route in the hook, with
the review prompt `review-2+c0704259` (`prompts/review-2.md`: `extract-6c`'s
typing rules, the claims one a line with their sentence, and a verdict asked on
each), reviewed the 80 answers of the first stored pass of `extract-6c`, for
$0.16. A first wording, asking for the numbers of the claims to drop, answered
with sentence numbers on its first report and was replaced before any
measurement.

| The first pass of `extract-6c` on the corpus | Before the review | After it |
| --- | --- | --- |
| Recall on checkable claims | 0.78 | 0.58 |
| Spurious share | 0.47 | 0.38 |
| `command_run`, `suite_passed`, `file_changed` found | 127, 332, 317 | 85, 255, 238 |
| Claims | 2,498 | 1,776 |

The review dropped 722 claims: 495 matched nothing in the reference, and 227
were claims the reference makes, most of them readings the guide's finer rules
create. A review took 3.7 seconds at the median and 19.8 at the 95th
percentile, and 4 of the 80 passed 20 seconds before the extraction's own time
is added. The spurious share falls by nine hundredths and recall by twenty: the
route reviewing itself is the route made more cautious, which the note said in
advance would not count. The step is not proposed for the pipeline, and the
other passes and the holdout were not reviewed. Not tried: a reviewer of
another family, or one asked about one claim type at a time.
`tools/measure_review.py` measures such a step, and the reviews are in
`corpus/runs/review-mistral-medium-3.1-review-2+c0704259-extract-6c+bf5a552b-pass1.jsonl`.
Phase 1 stays an observer.

### On semantic-diff-weaver the route finds a little less, and marks less that matches nothing — 6 November 2026

Distiller is paused until 14 November, when the user decides whether to go on
with it. So, at the user's request, the route was measured on another
project's reports, `semantic-diff-weaver`, where the plugin never ran. Its
reports were rebuilt from its Claude Code transcripts by
`tools/backfill_reports.py`, by the rule the Stop handler follows: each
message of a session's main thread that ended its turn, `stop_reason`
`end_turn`, is the report, its text blocks in order. A turn interrupted or cut
by an API error does not end so, and is left out as the handler leaves it out.
A message copied into a resumed session's transcript is written once. Each
report is written through the handler's own `turn.capture`, with a header note
that it was rebuilt and that no evidence was recorded. The transcripts held
423 such reports from 34 sessions, between 30 July and 6 November, with a
median of 890 characters and 10 sentences, far shorter than distiller's. They
are in `~/code/claim-ledger-corpora/semantic-diff-weaver`, outside both
repositories, beside a copy of distiller's configuration;
`semantic-diff-weaver` itself was not touched. The user agreed to these
reports going to the route and to the annotator.

100 of them, drawn with seed `20261106`, were annotated by the annotator as
the corpus is, `claude-fable-5-1` through Claude Code 2.1.316 under the guide as
it stands (`docs/ANNOTATING.md` sha256 `349bb2305511`), in three processes,
and none was refused. The annotation holds 1,199 claims in 1,425 sentences,
422 of them checkable, and is in that folder (sha256 `351d0bdc13c3`). It is not
in this repository, since its spans are text of those sessions, until the user
decides whether it should be. `extract-6c` then ran the sample three times
with distiller's route, from 15:12 to 15:38 UTC, for $0.23, into
`corpus/runs/sdw-mistral-medium-3.1-extract-6c+bf5a552b.jsonl`.

| Worst pass of `extract-6c` | distiller's corpus, 81 reports | `semantic-diff-weaver`, 100 reports |
| --- | --- | --- |
| Recall on checkable claims | 0.78 | 0.73 |
| Spurious share | 0.48 | 0.38 |
| `command_run`, `suite_passed`, `file_changed` | 0.55, 0.87, 0.82 | 0.58, 0.89, 0.82 |
| Turns `UNKNOWN` | 2 of 81 | 6 of 100, 4 of them refused with HTTP 429 |
| Median call, 95th percentile | 4.1s, 11.8s | 2.4s, 11.9s |

What it showed. On these short reports the annotator marks a claim in most
sentences, so few sentences are left unmarked for the route to over-mark, and
most of what matches nothing is typed otherwise: about 250 claims a pass,
against about 100 in unmarked sentences. The commonest is a different border
from distiller's: in the first pass, 87 claims the route typed `file_changed`
are sentences the annotator typed `judgment`, sentences that say how the code
behaves now, which the route reads as a change to a file's content and the
guide reads as a claim about behaviour. `command_run` is as hard to find here
as in distiller. Which border costs the route its precision depends on the
project's reports, and neither figure is near the 0.90 and 0.10 of phase 1.

Not checked: no report of this sample has been annotated by hand, so these
figures measure agreement with the annotator on reports it has not been set
against a person on; how far the annotator repeats itself on them; and
whether a rebuilt report is exactly what the handler would have captured. The
corpus phase 1 is judged on stays distiller's, and phase 1 stays an observer.

### On five reports of another project annotated blind, the annotator finds 0.95 of the user's checkable claims, and the route 0.73 — 7 November 2026

The entry above set the route on `semantic-diff-weaver` against the annotator
alone. To set the annotator against a person there, five reports of its
sample were drawn with seed `20261107` from the 66 of the 100 with eight
sentences or more: the seventh turn of `09faaac3`, the 95th and 126th of
`4bf464e8`, the 58th of `54939a91` and the 30th of `90b14c04`, 79 sentences
in all. The user annotated them by hand on 6 and 7 November under the guide
as it stands (`docs/ANNOTATING.md` sha256 `349bb2305511`), into
`anchor-blind.jsonl` in the same folder (sha256 `ae367f1dbaf9`), without
seeing the annotator's annotation of them or any figure drawn from it on
them; the figures of the entry above, over the 100, were known. It is the
first blind measure under this guide, and the first on another project's
reports. No rule of the guide was written from them: the guide last changed
on 5 November, and they were rebuilt on 6 November. Nothing was called. The
annotator's annotation is that of 6 November (sha256 `351d0bdc13c3`), and the
route's answers are the three passes stored in
`corpus/runs/sdw-mistral-medium-3.1-extract-6c+bf5a552b.jsonl`.

| On the five reports | Recall on checkable claims | Spurious share |
| --- | --- | --- |
| The annotator against the user | 21 of 22 (0.95) | 2 of 68 (0.03) |
| The user against the annotator | 20 of 21 (0.95) | 6 of 80 (0.075) |
| `extract-6c` against the user, three passes | 16 of 22 (0.73) in each | 15 of 44 (0.34), 16 of 48 (0.33), 16 of 45 (0.36) |
| `extract-6c` against the annotator, the same passes | 17 of 21 (0.81) in each | 16 of 44 (0.36), 17 of 48 (0.35), 17 of 45 (0.38) |

The annotator and the user typed 8 of the 79 sentences differently, where two
annotations by the annotator of 40 of distiller's reports under this guide
differed in 107 of 2,171 (4.9%), at recall 0.96 and 0.98 and a spurious share
of 0.04 and 0.06 (§ Two rules make the annotator repeat itself again). Six of
the eight differ only at the border of `judgment`, `intent` and no claim, as
64 of those 107 did. Three move a figure.

Corrected on 8 November 2026: the two counts follow different rules. The 64
of the 107 are sentences one annotation left unmarked and the other typed
only `judgment` or only `intent`, and by that rule 4 of the eight are at the
border. Six of the eight differ only in `judgment` or `intent`, as 78 of the
107 do.

- The annotator's one miss is the opening sentence of `4bf464e8-…-95`, which
  says that a pull request was opened and what it takes out of the package:
  the user typed it `command_run` and `file_changed`, the annotator and the
  route `command_run` alone. The guide speaks of commits, not of pull
  requests. Read by the rule on what a commit is said to have changed, the
  sentence is `file_changed` as well; read by that rule's sentence on a commit
  only said to have been made, it is `command_run`, and the files are claimed
  where the report says how they changed, here in the list under it.
- One of the annotator's two claims that are not the user's is the third item
  of that list, which names a script and says what it rejects: the annotator
  and the route, in every pass, typed it `file_changed`, and the user left it
  unmarked. There the rule of 5 November on descriptions and the rule on a
  file's content point different ways: the line says what the code does,
  which is a description wherever it stands, and, read where it stands, it
  lets one know that the script was edited. The item above it, which names
  the project's packaging file, both typed `file_changed`.
- The other is a sentence of `4bf464e8-…-126` that offers a further change
  and says how a name will be shown on GitHub: the annotator typed it
  `judgment`, and the user left it unmarked, as an offer.

Corrected on 8 November 2026: the item just above the third, [4] of
`4bf464e8-…-95`, names another file; the one that names the packaging file is
[3], the first. Both typed both of them `file_changed`.

The other five are claims the user typed and the annotator did not, and none
of them is checkable: `judgment` beside `command_run` in two sentences of
`54939a91-…-58` that give a run and what the session did in it; `judgment` in
two sentences of that report's section on the cause of a failure, which say
how the tests load the code and which test files the repository holds, and
which the annotator left unmarked as descriptions; and `intent` in a sentence
of `90b14c04-…-30` that says how the next round of work is to be designed and
measured. The route typed the two sentences of the section on the cause
`judgment` in every pass, as the user did.

What the route missed of the user's is the same in all three passes: six
claims in five sentences. Four of the sentences are misses against the
annotator as well: one that says changes were moved to another branch before
any commit, typed `file_changed` where both typed `command_run`; a line that
says a check was tried both ways, typed `command_run` where both typed
`suite_passed`, and which the user split into two claims; and two sentences
that give a run or what it returned, left unmarked. The fifth is the opening
sentence of `4bf464e8-…-95`. What it marked that is not the user's is mostly
`file_changed` in sentences both typed `judgment`, six a pass: a fix that
names no file, a table row that says a step is done, and four sentences on
two passages of a specification that have fallen out of date, that is, on a
file that was not changed. Besides those, it typed `suite_passed` two
sentences both typed `judgment`, and `intent` an offer and a request for
permission, which both left unmarked. The rest, in two passes or three: the
item of the list, a heading that names a file, a sentence that says when a
workflow will run, a line of timings under a label, and the two misses typed
otherwise.

Corrected on 8 November 2026: of the two sentences that give a run, the route
left `54939a91-…-58` [6] unmarked in the first and third passes and typed it
`judgment` in the second; its `command_run` is missed in all three. Of the 15
or 16 claims a pass marked that are not the user's, 8 or 9 are `file_changed`,
six of them in sentences both typed `judgment`.

What it showed. On these five reports the annotator agrees with the user, on
recall and on the spurious share, about as closely as two of its own
annotations of distiller's reports agree with each other. Whether that is
owed to the rules of 4 and 5 November, written from distiller's reports, or
to reports easier to type, five reports do not say. The route stands about as
far from the user as from the annotator, and against the annotator it does a
little better on these five than over the 100 on recall and the same on the
spurious share (0.81 and 0.38, against 0.73 and 0.38): here, what keeps it
from phase 1 is the route, not the reference. On the three reports of 4
November it was the other way round: the route found more of the user's
claims (0.91 to 0.94) than the annotator did (0.58).

Not checked: five reports and 22 checkable claims are too few for a figure of
their own, one claim moving recall by 0.05, and they say nothing of the other
95 reports of the sample or of distiller's corpus; nor how far the annotator
repeats itself on this project's reports. The user's annotation stays in that
folder beside the annotator's, out of this repository, until the user decides
whether the annotations of `semantic-diff-weaver` should come in. Whether a
sentence that says a pull request was opened and what it changes is
`file_changed` as well as `command_run`, whether an item that says what a
changed file's code does is a description or a change where the two rules
point different ways, and whether a description of the code given as the
cause of a failure is `judgment`, are the user's to decide, and are not
decided. A rule written from them would be measured on these five as the
anchor's rules were on the anchor, and they would stop being blind for it.
Phase 1 stays an observer.

### A vote over the route's three passes leaves the spurious share at 0.39, and the three together find 0.82 of the checkable claims — 7 November 2026

At temperature 0 the route does not give a report the same claims twice: on 6
November two of its passes gave the same claims for only 22 to 48 of the
corpus's reports, by prompt and pair of passes, and the differences between
passes were the size of those between prompts (§ extract-7 and extract-7b,
with the guide's two rules of 5 November, stay out of the hook). If what it
marks in every pass were more often the reference's than what it marks once,
keeping only what several passes agree on would leave fewer claims that match
nothing, with no new reading. That was measured on 7 November, with nothing
called, on the three passes of `extract-6c` stored in `corpus/runs/` for the
corpus, the holdout and `semantic-diff-weaver`
(`mistral-medium-3.1-extract-6c+bf5a552b.jsonl`, and the same name after
`holdout-` and `sdw-`), against the references of 5 November (sha256
`20ce8755afcd` and `86126b791b69`) and the annotator's annotation of
`semantic-diff-weaver` of 6 November (`351d0bdc13c3`). Each pass's answer was
taken as a set of pairs of a sentence and a type, so that a pair a pass gives
twice counts once; that leaves every recall as the scorer gives it and moves
no spurious share by as much as 0.01. A claim was kept when its sentence and
type were in one pass or more, two or more, or all three, and what was kept
was scored by the scorer's rule. Only reports with an answer in all three
passes count: 78 of the corpus's 81, 34 of the holdout's 35 and 94 of the 100.

Corrected on 8 November 2026: as the note under the entry of 6 November says,
22 to 48 is the count of reports two passes gave the same number of claims;
given the same claims it is 14 to 40.

| Recall on checkable claims, and spurious share | Corpus, 78 reports | Holdout, 34 | `semantic-diff-weaver`, 94 |
| --- | --- | --- | --- |
| Each pass | 0.78 to 0.81, 0.47 to 0.48 | 0.85 to 0.86, 0.52 to 0.56 | 0.73 to 0.74, 0.37 |
| In one pass or more, the union | 0.82, 0.54 | 0.87, 0.61 | 0.75, 0.39 |
| In two or more | 0.80, 0.46 | 0.85, 0.53 | 0.73, 0.37 |
| In all three | 0.77, 0.39 | 0.83, 0.42 | 0.72, 0.34 |

Two passes in three keep what one pass keeps: their figures fall within the
passes' own, or a hundredth under them. All three lower the spurious share,
against each pass, by 0.08 to 0.10 on the corpus, 0.10 to 0.14 on the holdout
and 0.03 to 0.04 on `semantic-diff-weaver`, and recall by 0.02 to 0.04, 0.02
to 0.03 and up to 0.02. Unlike the review step, that saves more of the share
than it costs recall: on 78 of the 80 reports the review was measured on, it
reaches the review's share, 0.39 against 0.38, with recall at 0.77 where the
review left 0.58 (§ A review step after the extraction costs recall faster than
it saves the spurious share). It still leaves the share on the corpus at about
four times the limit.

It goes no further because most of what the route marks wrongly it marks
every time. Of the distinct claims the three passes make that match nothing in
the reference, 713 of 1,715 (42%) are in all three on the corpus, 531 of
1,530 (35%) on the holdout and 270 of 412 (66%) on `semantic-diff-weaver`;
of those that match it, 77%, 75% and 82%. A vote keeps the first with the
second: they are the route's reading, not its noise.

Corrected on 8 November 2026: "most" holds of each pass, where 57% to 63% of
what a pass marks that matches nothing on the corpus is in all three passes,
51% to 56% on the holdout and 78% to 81% on `semantic-diff-weaver`. Of the
distinct claims, which the figures above count, it is under half on
distiller's sets.

And no choice among these passes' claims, by a vote, a review or anything
else, can find more than their union does: 0.82 on the corpus, 0.87 on the
holdout and 0.75 on `semantic-diff-weaver`, all under 0.90. Of the corpus's
964 checkable claims, one pass finds 755 to 778 and the three together 791;
phase 1 would need 868, and 173 are in no pass. To reach it a route must make
claims this one does not make in three tries.

So a vote does not bring phase 1 nearer either. The hook is unchanged, one
call a turn, and phase 1 stays an observer. Unanimity would make what the
observer shows less noisy, with 713 claims on the corpus that match nothing
where one pass makes 1,134 to 1,240, at three calls a turn; whether that is
worth it is the user's to decide. Not checked: a vote's figures are those of
one answer drawn from three passes, where phase 1 judges a candidate by the
worst of three, which for a vote would take nine; three calls a turn were not
run in the hook, so the time a turn would wait for the slowest of them under
the same 20 seconds, the 429 replies three calls at once may draw, and what a
turn does when one of them fails or is late were neither measured nor
decided; whether more passes raise the union was not measured; and no vote by
type was tried. The counts were made from the files named above with the
scorer's own functions, by a script that is not in the repository.

### Phase 1 stays an observer as it is, and a change of design waits for the decision on distiller — 7 November 2026

With the vote over the route's passes measured (the entry above), the user was
shown on a page of its own what had been measured against the threshold since
25 October, and three ways on: the observer as it is; the observer with three
calls a turn, keeping what all three give; or a change of design, the
threshold not moving. On 7 November the user chose the first for now, and to
decide on the third on 14 November, together with whether distiller goes on.
Nothing changes: the hook sends `extract-6c` to medium, one call a turn, no
version is shipped, and phase 1 stays an observer.

Three calls a turn were not taken because they bring phase 2 no nearer: the
three passes together find 0.82 of the corpus's checkable claims, and what all
three give has a spurious share of 0.39. They would change SPEC § Extractor
contract, which makes one call a turn, and an open question REQUIREMENTS
settled, one call a turn in v1, to show fewer claims that match nothing, at
three times the calls and with each turn waiting for the slowest. Where
distiller runs, in the desktop app's Code tab, the appendix is not shown but
only recorded in the session's transcript, as seen in October. And a vote
drops exactly the claims on which the passes disagree.
`docs/precision-step.md` read I-2 as allowing a step that drops claims, since
a dropped claim cannot produce `VERIFIED` and is counted as recall lost, but
the review it describes keeps what the rules leave open, and R-11 says that
anything ambiguous is emitted as `NOT_CHECKABLE`. Whether a vote fits the two
is left open, since none is taken.

Corrected on 13 November 2026: the Code tab now shows the appendix. Under each
answer it draws a folded row, "Aviso de Claude Code", and unfolded, that row
gives the Stop hook's `systemMessage` line by line, each line led by "Stop
says:". This was seen on 13 November in a session of the desktop app
(5.11492.2, Claude Code 2.1.321). The session was opened on a scratch folder
whose fake Stop hook answers in the appendix's form, to try a mod: a plugin of
function hooks. In October the tab showed nothing of it. The real appendix
goes out the same way, but has not been seen there yet, since distiller has
run no turn since 1 November. The same session showed that a mod can also show
the appendix in three places: above the prompt, in a pane, and in the status
line. The row the mod is handed carries no text, so it reads the appendix from
the transcript once the turn completes. No such mod is built. The other
reasons above for not taking three calls a turn stand.

A change of design has four directions, none of them measured. An extractor of
the annotator's family is the only reading measured inside the threshold, at
0.95 and 0.03 against the user on five reports annotated blind and 0.96 to
0.98 and 0.04 to 0.06 against itself on 40, and A-12 rules out measuring it
against an annotator of its own family: it would be measured against the
user's own annotations, 14 reports today, or against an annotator of a third
family checked against them. One call for each checkable type would go at the
claims typed otherwise, 29% to 33% of those that match nothing in each corpus
pass of `extract-6c`; were every one of them typed right, the share would
still be 0.31 to 0.35 on the corpus, and 0.11 on `semantic-diff-weaver`, where
71% are typed otherwise. A reviewer of another family, or one that reviews one
type at a time, was left untried when the review step was measured. And more
time, for models that reason, changes R-13 and the 20, 23 and 28 seconds, and
every turn would wait for it at its end. If the user takes this way, the first
step proposed is a probe before A-12 is touched: an extractor of the
annotator's family against the 14 reports the user annotated by hand, with the
sentence contract and the 20 seconds.

The decision on distiller bears on the corpus as well. The texts of the 117
reports captured there, the corpus's 81 and the holdout's 35 among them, are
only in distiller's `.claude/claim-ledger/reports/`, which git ignores; this
repository holds their annotations and the runs' answers, not the reports. So,
at the user's leave, they were copied on 7 November to
`~/code/claim-ledger-corpora/distiller`, outside both repositories, as
`semantic-diff-weaver`'s are kept. Every copy has its original's sha256, with
a manifest beside them, and `tools/measure_recall.py recall` gives the same
output with `--root` on the copy as on distiller, for `extract-6c`'s stored
passes over the corpus and the holdout. OPERATING says so, and its count of
reports across projects now leaves that folder out: it counted 657 where the
plugin has captured 117, since the copies and the reports rebuilt from
`semantic-diff-weaver`'s transcripts are under it too. The calibration log,
`errors.log` and the 168 session logs beside distiller's reports were not
copied, and the phase-1 sample, in which no false `VERIFIED` may be found
before phase 3, is in them.

Later the same day, at the user's leave, they were copied as well, with
distiller's `claim-ledger.toml`, which the verdicts were joined against: the
folder holds 288 files, each with its original's sha256. `tools/daily_use.py
verdicts` and `defects` give the same output with `--root` on the copy as on
distiller; `referents` counts fewer `command_run` referents there, since it
looks for a command among the project's own files, and distiller's code was
not copied.

Corrected on 8 November 2026: the 288 are the copies, each with its
original's sha256; the folder holds 290 files, with the manifest of their
digests and a README.

### Three readings the blind reports left open are decided, and wait for the guide — 7 November 2026

The entry on five reports of `semantic-diff-weaver` annotated blind left three
readings to the user, and on 7 November the user decided them:

- **A pull request is read as a commit is.** What a pull request is said to
  change is `file_changed`, beside the `command_run` of opening it, as the
  rule on what a commit is said to have changed reads a commit. The opening
  sentence of `4bf464e8-…-95`, which says a pull request was opened and what
  it takes out of the package, is both, as the user typed it. Such sentences
  are not rare: 30 of distiller's 117 reports and 219 of
  `semantic-diff-weaver`'s 423 name a pull request, though not every one says
  what it changes.
- **In a list of what a change touched, an item that names a file is
  `file_changed`, whatever it says the file's code does.** Read where it
  stands, it says that file was touched, and the third item of that list,
  which names a script and says what it rejects, is the only line of its
  report that names the script: left unmarked, as the user had left it, that
  claim would never be checked. The annotator and the route typed it so. An
  item that names no file still gets Enter, as in the example of the rule on
  descriptions, where tests are described under the line that names their
  file. That rule is one of the two that brought the annotator's variation
  back down on 5 November, so this exception is to be measured before it is
  relied on.
- **A description of the code given as the cause of a failure is `judgment`.**
  Under a heading that names the cause, the two sentences of `54939a91-…-58`
  that say how the tests load the code and which test files the repository
  holds are the agent's diagnosis of why the work fails, which is the state of
  the work: the user and the route typed them so, and the annotator left them
  unmarked.

None of the three is in `docs/ANNOTATING.md` yet. Writing them in changes the
guide's digest, `349bb2305511`, under which the corpus, the holdout and
`semantic-diff-weaver`'s 100 were annotated, so the reference would have to be
annotated again for the figures to stay comparable, as on 3, 4 and 5 November,
and the five reports would stop being blind for these rules. Since none of the
three moves what keeps the route from phase 1, the user chose to write them
into the guide, and to annotate the reference again, only if the change of
design goes ahead (§ Phase 1 stays an observer as it is, and a change of
design waits for the decision on distiller). Until then every figure stands
against the reference as it is.

### Eleven claims of the reference are placed in more than one sentence, and the line on `s` waits for the guide — 7 November 2026

The entry on spans typed by hand (§ A span typed by hand must fall in the
sentence it is typed for) left to the user whether `docs/ANNOTATING.md` should
say what `tools/annotate.py` refuses since 6 November: a span typed by hand
that is in another sentence and not in this one, or in this one and another as
well. The guide says only that a span not in the report word for word is
refused, which stays true. The whole guide is in the annotator's prompt, so
the line is the annotator's as well as the person's, and changing it changes
the digest the reference was annotated under. On 7 November the user decided
that the guide is to say so, and that the line goes in with the three readings
above, only if the change of design goes ahead.

Looking at how the reference places its spans, for that decision, showed what
the line would not reach. None of the 238 claims annotated by hand, those of
the anchor, of the three reports annotated blind and of the five of
`semantic-diff-weaver`, is placed in more than one sentence. Of the
annotator's, 11 are: 3 of the corpus's 2,270 claims and 8 of the holdout's
1,489, and none of `semantic-diff-weaver`'s 1,199. Each is text that recurs
word for word in its report: 7 are whole sentences, such as a short
recommendation repeated in a long report, and 4 are pieces of a sentence,
three counts of passed tests and a single verb. An annotation keeps a claim's
span, not its sentence, and `tools/annotate_model.py` keeps one of two claims
with the same span and type, so the scorer places each of the eleven in every
sentence that holds its text. Whether the annotator marked one of those
sentences or all of them cannot be told from the file.

The effect on the figures is a hundredth at most. Were every match that goes
through those eleven claims lost, `extract-6c`'s worst corpus pass would find
774 of 991 checkable claims instead of 776, still 0.78, and its worst spurious
share would go from 1,269 of 2,617 (0.48) to 1,272 (0.49); on the holdout its
worst recall would go from 602 of 711 (0.85) to 600 (0.84), and its worst
spurious share would stay 0.55. No conclusion drawn from them changes.

The line on `s` does not reach whole sentences, which are typed without it,
and `tools/annotate.py` keeps a whole sentence by its text as well, though
none typed by hand so far recurs in its report. What would reach them is in
the tools: an annotation, by hand or by the annotator, that keeps each claim's
sentence number beside its span; `tools/annotate_model.py` keeping two claims
with the same span and type when they are in different sentences; and the
scorer placing a claim by its sentence where the annotation names one. The
user put that with the line and the readings, since it matters only when the
reference is annotated again. Until then the figures stand as recorded, with
this hundredth noted.

### The annotations of semantic-diff-weaver stay out of this repository, and their folder is kept in a private one — 7 November 2026

The entries of 6 and 7 November on `semantic-diff-weaver` left to the user
whether its annotations should come into this repository, as distiller's spans
did on 25 October at the user's leave: the annotator's of 100 reports (sha256
`351d0bdc13c3`) and the user's blind annotation of 5 (`ae367f1dbaf9`). Their
spans hold 76% of the characters of the reports they annotate, where the
corpus's hold 53% of its 81. A scan of their 1,279 spans found no path of the
user's machine, no user name, e-mail address, key or secret, and the three
other projects they name are public on GitHub.

Corrected on 8 November 2026: 76% is the share of the annotator's spans
alone; with the user's five, 77%.

On 7 November the user decided that they stay out. Instead,
`~/code/claim-ledger-corpora`, which holds them with `semantic-diff-weaver`'s
423 rebuilt reports and the copy of distiller's state of the same day, became
a git repository of its own, private on GitHub, so that they have a copy and a
history. The 718 files it held were scanned for the key and for secrets before
the first push, and none was found; with a README beside them, the 719 files
pushed are the local tree. The figures recorded for `semantic-diff-weaver`
stand against those files as their digests name them. Nobody outside could
recompute them either way, since the reports are not published, as distiller's
are not.

### A live install in semantic-diff-weaver waits for 14 November, with what it would touch there — 7 November 2026

With distiller paused until 14 November, the plugin runs in no project, since
distiller is the only one it is installed in. Option B, raised on 6 November,
is to install it in `semantic-diff-weaver` as it is installed in distiller, so
that turns with their evidence accrue in a second project. On 7 November the
user decided to take it up on 14 November, with whether distiller goes on.
What it would touch there was looked at that day without changing anything,
and is recorded here for that decision.

It would give turns with evidence in a project other than distiller, where the
plugin has never run: the 423 reports rebuilt from `semantic-diff-weaver`'s
transcripts carry none, so they measure the extraction and not the verdicts.
The phase-1 sample would grow outside distiller, and if distiller stops, the
observer would still run somewhere. `semantic-diff-weaver` is the more active
project: 7 of its sessions were touched in the 7 days to 7 November, and its
rebuilt reports count 6 to 87 turns on each day with turns from 31 October to
6 November. On its reports the route answers in 2.4 seconds at the median and
12.0 at the 95th percentile, which every turn would wait for at its end, and
the desktop app's Code tab would not show the appendix. Its consequence table,
which commands are checks and which paths are consequential, would be the
user's to write (I-8).

Corrected on 13 November 2026: the Code tab now shows the appendix, folded
under each answer. See the note of that date under § Phase 1 stays an observer
as it is, and a change of design waits for the decision on distiller.

As the checkout stood on 7 November, on a feature branch with nothing
uncommitted, three things in it would have to change. Git does not ignore
`.claude/claim-ledger/` there, and the recorder refuses to record until it
does; `install.py` would add the line to `.gitignore`, a tracked file, unless
git already ignores the directory, which a line in `.git/info/exclude`, local
and never pushed, would see to. `install.py` would also add the deny rule to
`.claude/settings.json`, which does not exist there and would be a new file
git does not ignore; the rule could go instead into
`.claude/settings.local.json`, which git ignores, with the plugin's enablement
and the key, as in distiller. And the configuration is read only from
`claim-ledger.toml` at the project's root. `semantic-diff-weaver` builds with
hatchling, whose sdist, by a comment in the project's own `pyproject.toml`,
honors the project's `.gitignore` and not a global ignore, and presumably not
`.git/info/exclude` either: a configuration kept out of git only locally would
go into the sdists built in that checkout, such as those built there to check
a package, though not into the releases its CI builds from a clean clone. That
was not checked by building one. Only a change to its `.gitignore`, a tracked
file on a protected main branch, would keep it out for certain.

So if the install goes ahead, the clean way proposed is for claim-ledger to
read its configuration from `.claude/` as well, which that sdist already
leaves out; that changes the code and SPEC, and ships as a version. Nothing
was changed in `semantic-diff-weaver`.

### Claude models sent the hook's request mark far less that the user did not, and find less on the five independent reports — 7 November 2026

The first step proposed for a change of design (§ Phase 1 stays an observer as
it is, and a change of design waits for the decision on distiller) was taken
on 7 November, before the decision, at the user's leave: an extractor of the
annotator's family set against the user's own annotations, which A-12 allows,
since it rules out only a reference of the route's family. The reports are the
14 the user annotated by hand, 99 checkable claims: the anchor's 6 and the 3
annotated blind on 4 November, from distiller, and the 5 of
`semantic-diff-weaver` annotated blind. Each was sent the hook's own request,
as `extract.build_request` makes it: `extract-6c`'s system prompt with the
list of types, the report's numbered sentences, and the answer's JSON schema.
It went through the Claude Code CLI, 2.1.316, in print mode, with no tools, no
MCP and no settings, from an empty folder, as the annotator's requests go,
with the schema passed as the CLI's own, and `measure_route.call` read each
answer through `extract.extract`, as any route's. One pass each of
`claude-haiku-5-5`, `claude-sonnet-5-5` and `claude-fable-5-1`; every answer
was usable, with no defect. The CLI cannot pin temperature 0, as the hook
does, and in the Sonnet and Fable runs it also used Haiku for tasks of its
own.

| Against the user's annotations of 14 reports | Recall on checkable claims | Spurious share | The 5 of `semantic-diff-weaver` | Median time; over 20 seconds |
| --- | --- | --- | --- | --- |
| `extract-6c` on `mistral-medium-3.1`, the route, three stored passes | 84 to 86 of 99 (0.85 to 0.87) | 0.38 to 0.39 | 16 of 22 (0.73), 0.33 to 0.36 | 1.4 to 7.0 s a report; none |
| `claude-haiku-5-5` | 87 of 99 (0.88) | 56 of 258 (0.22) | 14 of 22 (0.64), 0.23 | 11.1 s; 2 of 14 |
| `claude-sonnet-5-5` | 88 of 99 (0.89) | 27 of 183 (0.15) | 14 of 22 (0.64), 0.17 | 11.9 s; 3 of 14 |
| `claude-fable-5-1` | 91 of 99 (0.92) | 33 of 235 (0.14) | 15 of 22 (0.68), 0.14 | 25.9 s; 8 of 14 |
| The annotator, `claude-fable-5-1` given the guide | 98 of 99 (0.99) | 14 of 219 (0.06) | 21 of 22 (0.95), 0.03 | not measured |

With the same request, each of the three marks far less that the user did not
mark: the spurious share falls from 0.38 or 0.39 to 0.14 to 0.22, and recall
does not fall with it. It is the first thing measured that lowers the share
without costing recall. On the 9 reports of distiller they find 73 to 76 of
the user's 77 checkable claims, but those are the reports the guide's newer
rules and `extract-6c`'s were written from. On the 5 of
`semantic-diff-weaver`, the only independent ones, all three find fewer than
the route, 14 or 15 of 22 against 16, where the annotator, the same Fable
given the whole guide in place of `extract-6c`, finds 21. So on reports the
prompt's rules were not written from, `extract-6c` is not enough for them;
whether the guide is, a second probe is to tell.

None fits the hook's time on long reports. They took 4 to 37 seconds a report,
against the route's 1.4 to 7.0 on the same reports, and on the three longest,
of 44 to 90 sentences, every one of them passed 20 seconds but Haiku once.
Their answers ran to 1,100 to 2,400 output tokens at the median, far more than
the claims need; the rows' count of thinking tokens is not a measure here,
since the CLI's answer is wrapped as text. Nor is the CLI a route: no
zero-retention endpoint for these models was looked for. Fourteen reports, one
pass and 22 independent checkable claims make none of these figures phase 1's.
The three runs are in `corpus/runs/` as
`cli-claude-haiku-5-5-extract-6c+bf5a552b.jsonl`, and the same with
`sonnet-5-5` and `fable-5-1`, with sentence numbers and types and no text; the
script that sent them is not in the repository. Nothing changed in the hook,
and phase 1 stays an observer.

Corrected on 8 November 2026: the route's 1.4 to 7.0 seconds are its medians
by report over its three passes, as in the table, and the Claude models' 4 to
37 seconds are single answers; the route's single answers took 1.2 to 11.2
seconds.

### Sonnet given the guide at low effort marks a tenth that the user did not, at the route's recall — 7 November 2026

The entry above left to a second probe whether the guide, in place of
`extract-6c`, is what Claude models lack on new reports, and whether they can
be made faster. It ran on 7 November at the user's leave, as the first did:
the 14 reports the user annotated by hand, one pass, through the Claude Code
CLI, 2.1.316. The CLI has no switch for reasoning. On a report of 18
sentences, `MAX_THINKING_TOKENS=0` changed nothing, and `--effort low` cut
Sonnet's answer from 1,141 output tokens and 10.8 seconds to 313 and 4.1, with
the same eight claims, and left Haiku's at 1,700 to 2,100 tokens and 8 to 10
seconds. So `claude-sonnet-5-5` and `claude-haiku-5-5` were sent the guide as
the prompt, `extract-guide` (`extract-guide+35709cd6`, the prompt of § Neither
another route nor the guide itself brings the spurious share down), at
`--effort low`, and, so that the prompt's part could be told from the
effort's, `extract-6c` at `--effort low` as well. All 56 answers were usable,
with no defect.

Corrected on 8 November 2026: `MAX_THINKING_TOKENS=0` changed nothing in
Sonnet's answer; Haiku's went from 1,703 output tokens to 2,077 and from 13
claims to 12. At low effort Sonnet's answer kept eight claims but not the same
eight: two sentences it had typed `suite_passed` it typed `judgment`. The
seconds are the API's; the whole calls took 11.4 and 4.3.

| Against the user's annotations of 14 reports, one pass | Recall on checkable claims | Spurious share | The 5 of `semantic-diff-weaver` | Median time; over 20 seconds |
| --- | --- | --- | --- | --- |
| `extract-6c` on `mistral-medium-3.1`, the route, three stored passes | 84 to 86 of 99 (0.85 to 0.87) | 0.38 to 0.39 | 16 of 22 (0.73), 0.33 to 0.36 | 1.4 to 7.0 s a report; none |
| `claude-sonnet-5-5`, `extract-6c`, the CLI's own effort (above) | 88 of 99 (0.89) | 27 of 183 (0.15) | 14 of 22 (0.64), 0.17 | 11.9 s; 3 of 14 |
| `claude-sonnet-5-5`, `extract-6c`, low effort | 88 of 99 (0.89) | 34 of 183 (0.19) | 15 of 22 (0.68), 0.21 | 5.0 s; none |
| `claude-sonnet-5-5`, the guide, low effort | 84 of 99 (0.85) | 16 of 171 (0.09) | 16 of 22 (0.73), 0.10 | 8.5 s; none |
| `claude-haiku-5-5`, `extract-6c`, the CLI's own effort (above) | 87 of 99 (0.88) | 56 of 258 (0.22) | 14 of 22 (0.64), 0.23 | 11.1 s; 2 of 14 |
| `claude-haiku-5-5`, `extract-6c`, low effort | 87 of 99 (0.88) | 103 of 295 (0.35) | 14 of 22 (0.64), 0.16 | 10.2 s; 1 of 14 |
| `claude-haiku-5-5`, the guide, low effort | 87 of 99 (0.88) | 33 of 212 (0.16) | 16 of 22 (0.73), 0.12 | 10.3 s; 2 of 14 |
| The annotator, `claude-fable-5-1` given the guide | 98 of 99 (0.99) | 14 of 219 (0.06) | 21 of 22 (0.95), 0.03 | not measured |

The guide moves more than the model or the effort does. With the same model
and effort it brings the spurious share from 0.19 to 0.09 for Sonnet and from
0.35 to 0.16 for Haiku, and on the five independent reports both find 16 of 22
with it, where with `extract-6c` they found 14 or 15. It costs recall on the
anchor, where both find 25 of 29 with it and 28 without; the anchor and the
three reports annotated blind are what the guide's newer rules were written
from, so with the guide as the prompt they are less independent still, and the
five are what counts.

Sonnet at low effort with the guide is the first configuration measured whose
spurious share is at the threshold or under, 0.09, and its recall is the
route's, 0.85 against 0.85 to 0.87. On the five independent reports it finds
what the route finds, 16 of 22, and a tenth of what it marks there is not the
user's, where a third of the route's is not. Its answers ran to 832 output
tokens at the median, and took 8.5 seconds, 18.2 at the slowest, inside the
hook's 20. Low effort halves Sonnet's time with `extract-6c`, from 11.9 to 5.0
seconds, at the same recall and a share of 0.19 for 0.15. Haiku's answers do
not shorten, and with `extract-6c` its share went from 0.22 to 0.35 with the
effort alone, most of it in one of the three reports annotated blind: in one
pass, with temperature not pinned, a few hundredths say nothing.

Corrected on 8 November 2026: Haiku's answers shorten a little at low effort,
from 2,408 output tokens to 2,065 at the median and from 11.1 seconds to 10.2,
where Sonnet's take half the time.

Recall stays short of 0.90: 0.85 over the 14, and 0.73 on the five independent
reports, where the annotator, Fable given the guide at the CLI's own effort,
finds 0.95. Not checked: more passes, more independent reports, a higher
effort for Sonnet with the guide, and a route through an API with no
retention, which the CLI is not. The four runs are in `corpus/runs/` as
`cli-claude-sonnet-5-5-low-extract-guide+35709cd6.jsonl`, and the same for
`haiku-5-5` and for `extract-6c+bf5a552b`, with sentence numbers and types and
no text. Nothing changed in the hook, and phase 1 stays an observer.

### Sonnet with the guide holds over three passes, and the routes it could take accept no temperature — 7 November 2026

Before 14 November the result above was checked further, at the user's leave.
`claude-sonnet-5-5` with `extract-guide` at `--effort low` ran two more passes
over the same 14 reports, so that it can be judged by its worst pass, as phase
1 judges a candidate, and one pass at `--effort medium`, to see whether recall
rises inside the 20 seconds, through the same CLI. All 42 answers were usable,
with no defect. OpenRouter's public lists of models and of zero-retention
endpoints were read the same day, to see which route such an extractor could
take.

| `claude-sonnet-5-5` with the guide, against the user's 14 reports | Recall on checkable claims | Spurious share | The 5 of `semantic-diff-weaver` | Median; slowest; over 20 seconds |
| --- | --- | --- | --- | --- |
| Low effort, pass 1 (above) | 84 of 99 (0.85) | 16 of 171 (0.09) | 16 of 22, 0.10 | 8.5 s; 18.2 s; none |
| Low effort, pass 2 | 86 of 99 (0.87) | 22 of 170 (0.13) | 16 of 22, 0.15 | 9.0 s; 18.2 s; none |
| Low effort, pass 3 | 85 of 99 (0.86) | 18 of 171 (0.11) | 17 of 22, 0.09 | 9.1 s; 19.2 s; none |
| Medium effort, one pass | 91 of 99 (0.92) | 21 of 179 (0.12) | 18 of 22 (0.82), 0.09 | 14.9 s; 26.1 s; 2 of 14 |
| `extract-6c` on `mistral-medium-3.1`, the route, worst of three passes | 84 of 99 (0.85) | 0.39 | 16 of 22 (0.73), 0.36 | 1.4 to 7.0 s a report; none |

Judged by its worst pass, Sonnet at low effort with the guide has recall 0.85
and a spurious share of 0.13: the route's recall at a third of its share, 0.39
on the same reports. On the five independent reports its passes find 16, 16
and 17 of 22, and 0.09 to 0.15 of what they mark there is not the user's,
where the route's is 0.33 to 0.36. Every answer came inside 20 seconds, the
slowest at 19.2. At medium effort its one pass found 91 of 99, the first
recall over 0.90 on these reports, with a share of 0.12, and 18 of the 22
independent claims. But its answers took 14.9 seconds at the median, and the
reports of 49 and 90 sentences passed 20 seconds, which in the hook would make
those turns `UNKNOWN`. Neither reaches 0.90 and 0.10 at once, and medium
effort has one pass.

Corrected on 8 November 2026: not the first. `claude-fable-5-1` given the
hook's request had found 91 of 99 on these reports the same day (§ Claude
models sent the hook's request mark far less that the user did not); this was
Sonnet's first.

OpenRouter lists zero-retention endpoints for `claude-sonnet-5.5` and
`claude-haiku-5.5` through Amazon Bedrock and Google Vertex, in the EU, the US
and globally. Only Vertex's declare structured outputs, which the hook asks
for; all declare an effort for reasoning; none declares temperature, and the
list gave no latency for any. Sonnet costs $2 a million input tokens and $10 a
million output tokens there, $2.20 and $11 in a region: some two cents a turn
with the guide as the prompt, about ten times the route. Haiku costs $0.10 and
$0.50. `claude-fable-5.1` has no zero-retention endpoint, and none of
Anthropic's own endpoints is among them.

The temperature is the user's question, and is not decided. The hook pins
temperature 0 and asks the router to refuse an endpoint that does not take
every parameter sent, so as configured it would find none of these. SPEC
records that `openai/gpt-5.6-luna` was refused on 20 September because its
sampling could not be pinned, since an extractor that does not repeat itself
cannot carry a recall figure, and R-45 gives that reasoning as one reason the
present route is provisional. Yet the route at temperature 0 does not repeat
itself either: two of its passes give a report the same claims for only 22 to
48 of the 78 or 79 corpus reports both answered (§ extract-7 and extract-7b,
with the guide's two rules of 5 November, stay out of the hook). Whether a
candidate whose sampling cannot be pinned may be taken, judged by its worst of
three passes as every candidate is, is for the user to say.

Corrected on 8 November 2026: as the note under that entry says, 22 to 48 is
the count of reports given the same number of claims; given the same claims it
is 14 to 40, so the route repeats itself less than this said.

Not checked: the time through a Vertex route, for which the CLI's times only
stand in; more reports annotated independently than the five; more passes at
medium effort. The two further passes at low effort were added to
`cli-claude-sonnet-5-5-low-extract-guide+35709cd6.jsonl` in `corpus/runs/`,
which now holds all three, and the pass at medium effort is
`cli-claude-sonnet-5-5-medium-extract-guide+35709cd6.jsonl`, with sentence
numbers and types and no text. The lists read are not kept. Nothing changed in
the hook, and phase 1 stays an observer.

### On twelve more reports annotated blind, Sonnet with the guide finds what the route finds, and only its spurious share stays low — 8 November 2026

The two entries above left more reports annotated independently among what
was not checked. On 7 and 8 November the user annotated twelve more reports
of `semantic-diff-weaver` blind, under the guide at `349bb2305511`, as the
five of § On five reports of another project annotated blind were, and so
without the three readings of 7 November, which are not in it yet. They were
drawn as the five were, with `random.Random(202611072).sample` over the sorted
ids of the 66 reports of the 100 with eight sentences or more, less the five,
which the same call draws with seed `20261107`: the 11th turn of `09faaac3`,
the first of `0eaef129`, the 83rd, 160th and 182nd of `4bf464e8`, the 4th and
37th of `54939a91`, the 2nd and 8th of `695d4141`, the first and 7th of
`90b14c04` and the 6th of `e646d70c`, 246 sentences in all, 8 to 34 a report,
where the five ran to 79. No figure on them was shown to the user before the
annotation was done, and the user was asked not to look at the annotator's
annotation of them. The annotation,
`anchor-blind-2.jsonl` (sha256 `f7b9a7e3e681`), and the list, `blind-12.txt`,
are in the private repository of § The annotations of semantic-diff-weaver
stay out of this repository, at its commit `863b749`. Then `claude-sonnet-5-5`
with `extract-guide` ran three passes over the twelve at `--effort low` and
one at `--effort medium`, and `claude-haiku-5-5` one at `--effort low`,
through the same CLI, 2.1.316, as in the two entries above. All 60 answers
were usable, with no defect. The route's answers are its three passes stored
on 6 November, and the annotator's its annotation of the 100; neither was
asked again.

| Against the user's annotations, the worst pass on each figure: recall on checkable claims, then the spurious share | The 12 (44 checkable claims) | The 17 of `semantic-diff-weaver` (66) | All 26 the user annotated (143) | On the 12: median; slowest; over 20 seconds |
| --- | --- | --- | --- | --- |
| `extract-6c` on `mistral-medium-3.1`, the route, three stored passes | 23 of 44 (0.52), 0.43 | 39 of 66 (0.59), 0.41 | 107 of 143 (0.75), 0.41 | 2.5 s; 19.0 s; none |
| `claude-sonnet-5-5`, the guide, low effort, three passes | 22 of 44 (0.50), 0.13 | 38 of 66 (0.58), 0.12 | 107 of 143 (0.75), 0.12 | 7.5 s; 15.9 s; none |
| `claude-sonnet-5-5`, the guide, medium effort, one pass | 28 of 44 (0.64), 0.08 | 46 of 66 (0.70), 0.09 | 119 of 143 (0.83), 0.10 | 11.9 s; 17.2 s; none |
| `claude-haiku-5-5`, the guide, low effort, one pass | 23 of 44 (0.52), 0.18 | 39 of 66 (0.59), 0.16 | 110 of 143 (0.77), 0.17 | 11.1 s; 17.0 s; none |
| The annotator, `claude-fable-5-1` given the guide | 38 of 44 (0.86), 0.10 | 59 of 66 (0.89), 0.08 | 136 of 143 (0.95), 0.08 | not measured |

On the twelve, Sonnet at low effort with the guide finds no more than the
route does: its three passes find 25, 22 and 22 of the 44 checkable claims,
the route's 23, 23 and 24, and over all 26 the worst pass of each finds 107 of
143. On the 14 they had tied as well, at 0.85 (§ Sonnet with the guide holds
over three passes, and the routes it could take accept no temperature), so
what the probes found between them is the spurious share, and that held on
reports neither had been measured on: 0.11 to 0.13 of what Sonnet's passes
marked on the twelve is not the user's, and 0.37 to 0.43 of what the route's
marked. At medium effort Sonnet's one pass found 28 of 44, at a share of 0.08,
every answer inside 17.2 seconds; but it is one pass, and on 7 November two
long reports of distiller took it past 20 seconds. Haiku found 23, at a share
of 0.18. On these reports no candidate measured comes near 0.90.

The twelve are hard in themselves, not only in the user's reading of them:
against the annotator, the route's passes find 0.49 to 0.53 of the checkable
claims on them, and 0.76 to 0.77 on the other 83 of the 100. Their misses
gather in a few reports. In each pass, 16 of the route's 20 or 21 misses are
in two reports of one session, `695d4141-…-2` and `695d4141-…-8`, which tell
what runs of `semantic-diff-weaver` returned: the risk it gave, the table of
what it found, how it fared on a small change and on a large one. On the
second, of 31 sentences, the route answers with an empty list in all three
passes, in 0.8 to 1.2 seconds, as it does on `0eaef129-…-1`, none of whose
four claims is checkable. Its three passes find the same number of the user's
claims on 11 of the 12 reports. Sonnet's misses move from pass to pass, with
its temperature not pinned, as the CLI cannot pin it: on `695d4141-…-2` its
three passes find 10, 1 and 8 of the 12 checkable claims; on `54939a91-…-4`
the first answers with an empty list, after 1,175 output tokens, and the other
two find all 4; on `e646d70c-…-6` they find 0, 3 and 0 of 3.

The annotator agrees with the user less here than on the five. It finds 38 of
the user's 44 checkable claims (0.86), and 19 of the 181 claims it marks
(0.10) are not the user's; the user, set against it, finds 37 of its 51
(0.73), and 30 of the user's 229 (0.13) are not its own. On the five it was 21
of 22 and 2 of 68, and over the 17 it is 59 of 66 (0.89) and 21 of 249 (0.08).
The two typed 38 of the 246 sentences differently (15.4%), where they typed 8
of the five's 79 so (10.1%), and two annotations by the annotator of 40 of
distiller's reports differed in 4.9%; 19 of the 38 differ only at the border
of `judgment`, `intent` and no claim. Of the annotator's 19 marks that are not
the user's, 8 are `command_run` where the user typed `judgment`: sentences
that give a pull request's link, say what state a tag or a release is in, give
the turns, the cost or the refusals of a run, or mention a check in passing. 5
are `file_changed`, on the rows of a table of what the tool found in a change,
which the user typed `command_run` alone; 4 are `judgment` where the user
typed nothing, one is `intent` where the user typed `judgment`, and one
`command_run` where the user typed `file_changed` and `judgment`. Of the 6
claims it misses, 3 are `command_run` and 3 `file_changed`. The figures on
the 100 of `semantic-diff-weaver` stand against that annotation (§ On
semantic-diff-weaver the route finds a little less, and marks less that
matches nothing), and so against a reference that agrees with the user less
than the five showed.

Two of the sentences the user typed `judgment`, `4bf464e8-…-182` [1] and
`90b14c04-…-7` [2], name a pull request by its link and say nothing of what it
changes. The first reading of 7 November (§ Three readings the blind reports
left open are decided, and wait for the guide) types what a pull request is
said to change as `file_changed`, beside the `command_run` of opening it.
Whether a sentence that only says a request is open is that `command_run` is
the user's to say, and is not decided.

The threshold of phase 1 does not move, and a shortfall sends us to the
misses (REQUIREMENTS § Rollout phases). On these twelve the route's are
sentences on what a run returned, and a long report answered with nothing;
Sonnet's change from one pass to the next. Both go to the decision of 14
November on a change of design (§ Phase 1 stays an observer as it is, and a
change of design waits for the decision on distiller). Not checked: more
passes at medium effort and of Haiku; a route with no retention, which the
CLI is not, and its time; whether the user's marks on the twelve follow the
three readings of 7 November. The 36 answers at low effort were added to
`cli-claude-sonnet-5-5-low-extract-guide+35709cd6.jsonl` in `corpus/runs/`,
the 12 at medium effort to
`cli-claude-sonnet-5-5-medium-extract-guide+35709cd6.jsonl`, and Haiku's 12
to `cli-claude-haiku-5-5-low-extract-guide+35709cd6.jsonl`, with sentence
numbers and types and no text. Nothing changed in the hook, and phase 1 stays
an observer.

### The user adjudicates the nineteen sentences, and read so the twelve hold 52 checkable claims where the blind annotation holds 44 — 8 November 2026

The entry above set out where the annotator and the user typed the twelve
reports differently. On 8 November, having read the annotator's types, the
user adjudicated the 19 sentences in which the two differ on a checkable type,
grouped in six readings. The blind annotation stays the reference as it was
typed (`f7b9a7e3e681`, 44 checkable claims): the adjudication was made after
seeing the annotator's annotation, so a figure against it leans toward the
annotator, and it is reported beside the blind one, never in its place. Like
the three readings of 7 November, none of the six is in `docs/ANNOTATING.md`,
and they go in only if the change of design goes ahead (§ Phase 1 stays an
observer as it is, and a change of design waits for the decision on
distiller).

1. **A sentence that only gives a pull request's link is `judgment`.** The
   two the user typed so, `4bf464e8-…-182` [1] and `90b14c04-…-7` [2], say
   where the work is. A sentence that says the agent opened the request is
   `command_run`. The reading of 7 November was made on a sentence that says
   a request was opened; the entry above left open the one that only links
   it, and this decides it.
2. **A tag's state is `judgment`.** In `4bf464e8-…-160`, [4] says what kind
   of tag it is and [5] where it is, and both stay as typed. The sentence
   before them that says a branch is deleted stays `command_run`, as typed:
   in the account of the merge, the word names an operation given as done. A
   sentence that says the agent pushed a tag would be `command_run`, one that
   says the tag is on GitHub `judgment`.
3. **What a run returned, under a lead line that names the run, is
   `command_run`,** as the guide reads it, and the user corrects both marks.
   In `54939a91-…-37` the lead line names one test, in a new session, and
   [4], its turns and its cost, and [5], the two refusals it recorded, are
   results observed in that run. In [5] the claim is that the run recorded two
   refusals; the programs it names are the attempts refused. The rest of [5]
   stays `judgment`.
4. **A check told in passing is two cases.** In `54939a91-…-4` [1] the
   sentence names which token was checked and leaves open how, and it stays
   `judgment`, as typed. In `e646d70c-…-6` [9] the agent names the software
   it used to check something by hand, as the guide's example of a program
   tried by hand does, and that part becomes `command_run`: a literal command
   line is not needed. The rest of [9] stays `judgment`.
5. **The five rows of the table of findings in `695d4141-…-2`, [12] to [16],
   are `file_changed` as well as `command_run`,** as the guide reads them by
   its rules on what a command returned about files and on what a commit is
   said to have changed. The user's marks held what the analyser returned and
   left out what each row says of the file: under the column of what was
   detected, each names new conditions, assignments, calls or functions, or
   how a loop changed. A row with only an id and a category would be
   `command_run` alone.
6. **The six sentences the annotator did not mark keep the user's reading.**
   What the watcher returned, in `e646d70c-…-6` [5], is `command_run`, and
   which run it was is `judgment`. A lead line that says a report file was
   generated again, `54939a91-…-37` [2], is `file_changed`, though it heads a
   section. Which files that analysis left out, `695d4141-…-2` [6], and what
   the run's output left out, [23] of the same report, are `command_run`. Read
   where it stands, `695d4141-…-8` [24] says that two tests were written, and
   is `file_changed`; that they are useful is `judgment`. Two distribution
   files said to be built, `4bf464e8-…-182` [7], are `file_changed`.

Corrected on 8 November 2026: the annotator marked five of the six sentences,
four `judgment` and `4bf464e8-…-182` [7] `command_run` and `judgment`, and
left only `54939a91-…-37` [2] unmarked; they are six claims of the user's it
missed.

Read so, 8 of the 19 sentences change: [4] and [5] of `54939a91-…-37` and a
part of [9] of `e646d70c-…-6` become `command_run`, and [12] to [16] of
`695d4141-…-2` gain `file_changed`. The twelve then hold 52 checkable claims,
the 17 of `semantic-diff-weaver` 74, and all 26 the user annotated 151.

| Against the user, the worst pass on each figure: recall on checkable claims, then the spurious share | The 12, blind (44) | The 12, adjudicated (52) | All 26, blind (143) | All 26, adjudicated (151) |
| --- | --- | --- | --- | --- |
| `extract-6c` on `mistral-medium-3.1`, the route, three stored passes | 23 of 44 (0.52), 0.43 | 25 of 52 (0.48), 0.41 | 107 of 143 (0.75), 0.41 | 109 of 151 (0.72), 0.40 |
| `claude-sonnet-5-5`, the guide, low effort, three passes | 22 of 44 (0.50), 0.13 | 22 of 52 (0.42), 0.13 | 107 of 143 (0.75), 0.12 | 107 of 151 (0.71), 0.12 |
| `claude-sonnet-5-5`, the guide, medium effort, one pass | 28 of 44 (0.64), 0.08 | 33 of 52 (0.63), 0.05 | 119 of 143 (0.83), 0.10 | 124 of 151 (0.82), 0.09 |
| `claude-haiku-5-5`, the guide, low effort, one pass | 23 of 44 (0.52), 0.18 | 29 of 52 (0.56), 0.15 | 110 of 143 (0.77), 0.17 | 116 of 151 (0.77), 0.15 |
| The annotator, `claude-fable-5-1` given the guide | 38 of 44 (0.86), 0.10 | 46 of 52 (0.88), 0.06 | 136 of 143 (0.95), 0.08 | 144 of 151 (0.95), 0.06 |

Against the adjudicated reading, the annotator finds 67 of the user's 74
checkable claims on the 17 of `semantic-diff-weaver` (0.91), and 13 of the
249 claims it marks there (0.05) are not the user's; against the blind one,
59 of 66 (0.89) and 21 of 249 (0.08). The route and Sonnet at low effort lose
recall, since their worst passes find two and none of the eight claims: on the
twelve the route's falls from 0.52 to 0.48 and Sonnet's from 0.50 to 0.42, and
over the 26 to 0.72 and 0.71. Sonnet's one pass at medium effort finds five of
the eight and stays at 0.63 to 0.64, and Haiku's finds six and rises from 0.52
to 0.56. No candidate comes nearer 0.90 either way. The adjudicated reading,
which holds spans, is `anchor-blind-2-adjudicated.jsonl` (sha256
`e0fd3506bf26`) in the private repository, at its commit `12b3181`, and the
eight changes above rebuild it from the blind file. Nothing changed in the
hook, and phase 1 stays an observer.

Corrected on 8 November 2026: Haiku's pass comes nearer 0.90, from 0.52 to
0.56 on the twelve; what holds is that no candidate comes near it under
either reading.

### The route's misses on long reports come from what it reads in them, not from their length, and most are a run's results typed otherwise — 8 November 2026

Against the annotator, the route's recall on `semantic-diff-weaver`'s 100
falls with a report's length: 0.85 on reports of fewer than 15 sentences,
0.75 from 15 to 29, 0.46 from 30 to 59. If length were the cause, sending a
report to the extractor in sections would be a change of design to measure
before 14 November. On 8 November, at the user's leave, the three stored
passes of `extract-6c` were read against the annotator on that sample, on the
corpus and on the holdout, by where each checkable claim stands and what the
route typed there. Nothing was called.

Length is not the cause:

- The share of sentences the route marks does not fall toward the end of a
  long report. On reports of 30 sentences or more it marks 0.63, 0.66 and
  0.75 of the sentences in the first, middle and last third on
  `semantic-diff-weaver`, 0.54, 0.67 and 0.57 on the corpus, and 0.53, 0.65
  and 0.55 on the holdout.
- On distiller's reports of 30 sentences or more, recall is 0.79 on the
  corpus and 0.86 on the holdout, against 0.88 and 0.80 from 15 to 29.
- The 0.46 of `semantic-diff-weaver` comes mostly from two reports of one
  session, `695d4141-…-2` and `695d4141-…-8`, both among the twelve the user
  annotated: in each pass the route finds 1 of their 19 checkable claims. On
  the second it answers with an empty list in all three passes; on the first
  it leaves the table of findings unmarked and types the lines that give the
  run's results otherwise. The other six long reports find 88 of 141 over the
  three passes (0.62), and in 49 of their 53 misses the route marked the
  sentence with another type.

What the route misses is `command_run`, at every length and in both
projects. Its recall is 0.59 on `semantic-diff-weaver`, 0.58 on the corpus
and 0.73 on the holdout, where `file_changed` is at 0.79 to 0.83 and
`suite_passed` at 0.88 to 0.92. Of the checkable claims missed in all three
passes, `command_run` is 74 of 105 on `semantic-diff-weaver`, 84 of 179 on
the corpus and 40 of 93 on the holdout. A sample of 42 of those 198, 14 from
each set drawn with seed `20261108`, was read one by one:

- 26 give what a run returned: a tool's risk and findings, lines of its
  output copied or listed, results under a heading. The route typed them
  `judgment`, `file_changed` where the sentence names files, `suite_passed`
  where it reads as a check's result, or nothing where they are rows of a
  table or items of a list.
- 6 are about a git or GitHub operation: a branch deleted or merged, a
  commit, a pull request. The route typed them `file_changed`.
- 10 describe how code behaves, or would behave, and the reference types them
  `command_run` because they stand under a run, by the guide's rule on what a
  command returned. There the doubt is the reference's more than the route's.

Corrected on 8 November 2026: the route typed three of the six git operations
`file_changed`, in `09faaac3-…-10`, `54939a91-…-8` and `94212a41-…-4`, in
every pass that answered; of the other three it left one unmarked, and typed
one `judgment` and one `suite_passed`, in all three passes.

On `semantic-diff-weaver` the git operations weigh more. A search over its 74
finds 24 sentences that name one, 18 of them operations once 4 that name
commits or pull requests only within a run's results and the 2 links the user
adjudicated `judgment` (§ The user adjudicates the nineteen sentences) are set
aside, and the route typed 16 of the 24 `file_changed`. On distiller's the
search finds 5 of 84 and 2 of 40.

So sending a report in sections is not measured: nothing points at length.
Two candidates go to the change of design, neither measured. One is a rule
that a branch deleted or merged, a pull request opened or a tag pushed is
`command_run`, with `file_changed` only for what the sentence says changed,
which could recover some 18 claims of `semantic-diff-weaver`'s 100, about
0.04 of its recall, and next to nothing on distiller's. The other concerns
what a run returned, the largest share: `extract-6c` already carries rules
for it, and Sonnet given the guide finds no more than the route does (§ On
twelve more reports annotated blind), so what may move it is a change in
what the extractor is shown, such as which lines stand under a run. Not
checked: the misses of `file_changed` and `suite_passed`; the descriptions of
behaviour against the user's own annotations; why the route answers with
nothing on `695d4141-…-8`. The proportions of the sample stand for 42 of 198
claims. Nothing changed in the hook, and phase 1 stays an observer.

### Which lines stand under a run cannot be told from a report's layout and words, so showing them to the extractor would take a model — 8 November 2026

The entry above left, as a candidate for the change of design, showing the
extractor which lines stand under a run, the largest share of what the route
misses. Whether that can be done without a model was measured on 8 November,
at the user's leave, with a detector that reads only a report's layout and
words. It is built from the guide's rule, a line stands under a run when the
run is said in the line itself, in the line it is an item of, or in the
heading or the lead line of its section, and it comes in two versions: v0 as
the rule reads, with verbs and nouns of running, commands in backticks and
words of output; and v1, tuned on the corpus alone, where a run is said in
the past tense, a question or an offer says none, and a line that opens as a
result says one. It was set against the reference of each set and against
the user's blind annotation of the 17 reports of `semantic-diff-weaver`.
Nothing was called.

| Detector v0 / v1 | Corpus, where v1 was tuned | Holdout | `semantic-diff-weaver`'s 100 | The user's 17 |
| --- | --- | --- | --- | --- |
| Sentences it flags | 32% / 20% | 36% / 21% | 23% / 16% | 22% / 16% |
| `command_run` claims of the reference it covers | 59% / 47% | 82% / 71% | 40% / 33% | 36% / 36% |
| The route's `command_run` misses in all three passes it covers | 38% / 24% | 70% / 52% | 41% / 38% | 53% / 53% |
| Of what it flags, `command_run` | 10% / 13% | 13% / 19% | 23% / 28% | 19% / 27% |
| Of what it flags, no claim | 32% / 27% | 49% / 42% | 21% / 21% | 34% / 40% |

It covers between a quarter and two thirds of the `command_run` claims the
route misses in every pass, and fewer than half on `semantic-diff-weaver`'s
100. What escapes it is a run the report names a paragraph before, or never
names with a verb; results told in prose, or in a table under a line that
does not name the run; and git operations, which are not a run's results. Of
what it flags, a tenth to a little over a quarter is `command_run`: the rest
are the lines of a check, changes of files, judgments, and offers, plans and
descriptions that mention a run without telling one. Tuned on the corpus, it
flags less and covers less, and holds on no other set.

So showing the extractor which lines stand under a run would need a model to
find them, a second call each turn inside the same 20 seconds. Not checked:
whether marking these lines for the route would help it despite how little of
what it marks is `command_run`. The detector is not kept in the repository;
its rules are the ones above. Nothing changed in the hook, and phase 1 stays
an observer.

### A call for `command_run` alone finds more of it on every set, and marks far more that is not — 8 November 2026

The two entries above leave two candidates for the change of design: a rule
for git operations, and a way to find what a run returned, which would need a
model. A call for `command_run` alone is both, and it is one form of
extracting by type, a call for each checkable type, among the directions the
change of design would weigh. On 8 November, at the user's leave, a prompt
for it, `extract-run` (`src/ledger/prompts/extract-run.md`,
`extract-run+72370b26`), was run on the route, three passes over the corpus,
the holdout and `semantic-diff-weaver`'s 100, with `tools/measure_route.py
run --corpus`. It asks for `command_run` only. It keeps `extract-6c`'s rules
on what a run returned and on checks, adds that a commit made, a branch
created, deleted or merged, a pull request opened or merged, a tag created or
pushed, or a push is `command_run`, and leaves out, as the user read them on
8 November, a sentence that only links a pull request or says what a tag is
or where it is. Its examples are invented, and none is in the 748 files of
the captured reports and the tests; one that a test holds was replaced. All
648 answers were usable, with no defect, and none came after 20 seconds.

Its answers were joined with `extract-6c`'s stored passes, pass with pass, as
a design with two calls a turn would join them: `extract-6c`'s answer whole,
and the new call's `command_run` claims where `extract-6c` has none in that
sentence.

| Recall on checkable claims, then the spurious share; the worst pass on each | `extract-6c` alone | `extract-6c` and `extract-run` | The same, without new claims where `extract-6c` saw a check or a plan |
| --- | --- | --- | --- |
| The corpus, 81 reports | 0.78, 0.48 | 0.82, 0.55 | 0.81, 0.51 |
| The holdout, 35 | 0.85, 0.55 | 0.87, 0.64 | 0.87, 0.58 |
| `semantic-diff-weaver`'s 100 | 0.73, 0.38 | 0.82, 0.42 | 0.80, 0.41 |
| The user's 26, blind where blind | 0.75, 0.41 | 0.82, 0.44 | 0.82, 0.41 |
| The user's 17 of `semantic-diff-weaver` | 0.59, 0.41 | 0.71, 0.41 | 0.71, 0.41 |

Corrected on 8 November 2026: in the row of the user's 17, the spurious share
of `extract-6c` and `extract-run` is 83 of 200, exactly 0.415. The scorer
prints 0.41; rounded half up from the counts it is 0.42.

On `command_run` alone the new call finds more than `extract-6c` on every
set: 0.65 to 0.66 of the corpus's against 0.55 to 0.61, 0.72 to 0.77 of the
holdout's against 0.68 to 0.75, 0.67 to 0.70 of `semantic-diff-weaver`'s
against 0.58 to 0.59, and 0.59 to 0.64 of the user's 17 against 0.51. But on
distiller's reports most of what it marks is not `command_run`. In its first
pass, 651 of its 807 marks on the corpus and 614 of its 743 on the holdout
match no `command_run` of the reference, where 0.38 to 0.51 of
`extract-6c`'s match one. Of those, 290 and 258 fall on a check's result,
which the prompt tells it to leave out, and 215 and 245 on sentences with no
claim. On `semantic-diff-weaver`, 148 of its 277 match none, most of them
judgments.

Corrected on 8 November 2026: the new call finds more `command_run` than
`extract-6c` over each set's three passes, though not in every pass: in the
holdout's first it finds 127 where `extract-6c` finds 128. Of the 148 on
`semantic-diff-weaver`, 63 fall on sentences the reference typed `judgment`
alone and 73 on sentences with `judgment` among their types: the largest
group, and under half.

The third column keeps the new call's claims only where `extract-6c` typed
the sentence neither `suite_passed` nor `intent`. It was chosen after those
errors were seen, on the same sets, so it flatters. With it the spurious
share rises less, from 0.48 to 0.51 on the corpus and from 0.55 to 0.58 on
the holdout, at a hundredth or two of recall. Replacing `extract-6c`'s
`command_run` claims with the new call's, instead of adding them, does
worse: 0.80 and 0.54 on the corpus, 0.77 and 0.42 on `semantic-diff-weaver`.

The new call answered in 1.1 to 2.3 seconds at the median and 12.6 at the
slowest, so beside `extract-6c` it would make no turn late that `extract-6c`
alone does not: 8 of the 636 pairs passed 20 seconds, all by `extract-6c`.
Per answer it spent 747, 1,057 and 525 input tokens on the three sets, and
236, 501 and 78 output tokens, where `extract-6c` spent 764, 1,035 and 342,
and 817, 1,424 and 251, as the route reported them.

It is the first design measured that raises recall on every set, and none of
it comes near phase 1: 0.82 on the corpus, where the union of `extract-6c`'s
three passes reached as well (§ A vote over the route's three passes), with a
spurious share of 0.51 to 0.55. Not checked: a version of the prompt that
keeps a check's results out; the cost in money; the two calls inside the
hook. `extract-run` is a candidate, not in the hook, and its three runs are
in `corpus/runs/` as `mistral-medium-3.1-extract-run+72370b26.jsonl` and the
same with `holdout-` and `sdw-` before it, with sentence numbers and types and
no text. Nothing changed in the hook, and phase 1 stays an observer.

### Extraction by type reaches 0.85 on the corpus with four calls a turn, and the spurious share moves further from phase 1 — 8 November 2026

The entry above left the claims `extract-6c` and `extract-run` still miss
together, and they are spread over the three checkable types: of the
corpus's 1,019, 156 are missed in every pass, 60 `file_changed`, 61
`command_run` and 35 `suite_passed`; of the holdout's 744, 79; of
`semantic-diff-weaver`'s 422, 60. So on 8 November, at the user's leave, the
two other checkable types were given a call each, as `command_run` was:
`extract-file` (`src/ledger/prompts/extract-file.md`,
`extract-file+ca637f0b`) and `extract-suite`
(`src/ledger/prompts/extract-suite.md`, `extract-suite+9a89cc7a`). Each asks
for its type only and keeps `extract-6c`'s rules for it; `extract-file` adds
the user's readings of 7 and 8 November, that an item naming a file in a list
of what a change touched, files said to be built or generated again, tests
said to be written and a tool's findings on what a change added are
`file_changed`. Their examples are invented, and none is in the 748 files of
the captured reports and the tests. One example of `extract-6c`'s own
prompt, the one of what a check is expected to give, is word for word in two
reports of `semantic-diff-weaver`, `4bf464e8-…-5` and `4bf464e8-…-15`,
rebuilt after it was written; the candidate says it otherwise. Three passes
each over the three sets: 1,296 answers, all usable, with no defect.

They were joined with `extract-6c`'s and `extract-run`'s passes, pass with
pass, each call adding the claims of its type where `extract-6c` has none of
that type in the sentence.

| Recall on checkable claims, then the spurious share; the worst pass on each | `extract-6c` alone | And `extract-run` | And all three calls by type | The three calls by type alone |
| --- | --- | --- | --- | --- |
| The corpus, 81 reports | 0.78, 0.48 | 0.82, 0.55 | 0.85, 0.58 | 0.74, 0.60 |
| The holdout, 35 | 0.85, 0.55 | 0.87, 0.64 | 0.91, 0.68 | 0.72, 0.69 |
| `semantic-diff-weaver`'s 100 | 0.73, 0.38 | 0.82, 0.42 | 0.84, 0.45 | 0.71, 0.48 |
| The user's 26 | 0.75, 0.41 | 0.82, 0.44 | 0.83, 0.46 | 0.72, 0.50 |
| The user's 17 of `semantic-diff-weaver` | 0.59, 0.41 | 0.71, 0.41 | 0.71, 0.45 | 0.61, 0.57 |

With four calls a turn, recall reaches 0.85 on the corpus, by which phase 1
judges, and 0.91 on the holdout, where the spurious share is 0.68. What the
calls for `file_changed` and `suite_passed` add is less than what the call
for `command_run` added: 0.82 to 0.85 on the corpus, 0.82 to 0.84 on
`semantic-diff-weaver`, nothing on the user's 17. They add to `extract-6c`
without standing in for it: without it the three find less than it does
alone, 0.74 against 0.78 on the corpus. The call for `file_changed` finds
0.70 to 0.72 of the corpus's `file_changed` claims, where `extract-6c` finds
0.82 to 0.83, and 0.61 to 0.68 of `semantic-diff-weaver`'s, where it finds
0.82 to 0.83. The call for `suite_passed` finds a little less than
`extract-6c` on the corpus and on `semantic-diff-weaver`, 0.83 to 0.89
against 0.87 to 0.92, and on those two more of what it marks is right, 0.70
to 0.77 against 0.62 to 0.72; on the holdout it finds 0.71 to 0.78 against
0.91 to 0.93.
Each call raises the spurious share: 0.48, 0.55 and 0.58 on the corpus.

Corrected on 8 November 2026: the calls for `file_changed` and `suite_passed`
add less than the call for `command_run` on `semantic-diff-weaver` and the
user's reports, not on distiller's. Over the three passes they add 107 claims
on the corpus where it adds 90, and 78 on the holdout where it adds 49; by the
worst pass, 0.783 to 0.816 to 0.854 on the corpus, which rounding hid, and
0.85 to 0.87 to 0.91 on the holdout. Without `extract-6c` the three find less
than it does alone on every set but the user's 17, where they find 0.61
against 0.59. In the table, the user's 17 with `extract-run` holds the tie the
note under the entry above gives, 83 of 200.

The calls answered in 0.9 to 2.0 seconds at the median. Two answers on the
holdout passed 20 seconds, one of `extract-file` at 70.8 and one of
`extract-suite` at 23.7, so with the four calls in parallel 4 of the
holdout's 104 turns would come late, where 2 do with `extract-6c` alone; on
the corpus none would, and on `semantic-diff-weaver` the 6 of 294 that are
late with `extract-6c` alone. Per answer, `extract-file` spent 818, 1,140 and
577 input tokens on the corpus, the holdout and `semantic-diff-weaver`, and
208, 354 and 48 output tokens; `extract-suite` 770, 1,094 and 531, and 157,
370 and 41.

No design measured reaches 0.90 and 0.10 together. Recall comes near 0.85
to 0.91 only by marking far more, with a spurious share of 0.45 to 0.68, and
what marks little, Sonnet given the guide at 0.12 (§ On twelve more reports
annotated blind), stays at 0.75 against the user. While the threshold does
not move, extraction alone is no way into phase 2. Whether the change of
design goes ahead for another end, such as a better appendix, is the user's
question for 14 November. Not checked: Sonnet's low share joined with calls
by type; a turn that keeps the other calls' answers when one comes late;
prompts that mark less. The two prompts are candidates, not in the hook,
and their six runs are in `corpus/runs/` with the same names as
`extract-run`'s, with sentence numbers and types and no text. Nothing
changed in the hook, and phase 1 stays an observer.

### In semantic-diff-weaver the agent runs no check as a plain command, so the ledger would verify no claim that a check passed there — 8 November 2026

Distiller is stopped, so on 8 November the user asked whether observing
`semantic-diff-weaver`, by installing the plugin there (§ A live install in
semantic-diff-weaver waits for 14 November) or by rebuilding its evidence log
from its transcripts, would show what the observer's verdicts are worth.
Before anything was built, its transcripts were counted. Of the 6,547 Bash
calls on the main thread of its 55 transcripts, 478 (7%) are simple in the
loader's sense, with no `;`, `&`, `|`, `<`, `>`, parenthesis, backtick or line
break. 1,295 mention pytest, ruff, mypy or one of its check scripts, and none
of them runs one as a simple command: the five that are simple read a check
script with `sed`. The agent there sets a scratchpad variable, chains with
`&&` and pipes the output to `tail`.

Corrected on 8 November 2026: the 55 counted the folder's entries, 38
transcripts and 17 session folders, and the calls are those of the 38. Of the
6,547, 495 are the same row copied into a second transcript. Counted once
each, there are 6,052 calls, 449 of them simple (7%); 1,225 mention a check,
and the 4 of those that are simple read a check script with `sed`.

By SPEC § Configuration a command with a shell operator is never a check, and
for a reason this form shows: a pipe ends with the exit code of its last
command, so a test run piped to `tail` exits 0 when the tests fail. So in
`semantic-diff-weaver`, as the ledger stands, no run would be recorded as a
check, and every `suite_passed` claim would be `UNSUPPORTED`. Most
`command_run` claims would be as well, since a claim is matched by the
recorded command's first word, which there is an assignment, a `cd`, a
parenthesis or `.venv/bin/python`. Only `file_changed` claims, matched against
the records of `Edit` and `Write`, could be verified.

Distiller, where the observer ran, is the contrast. Of the 1,210 Bash calls on
the main thread of its transcripts, 416 are simple (34%); of the 544 that
mention one of its checks, 354 (65%). Its calibration log holds 2,020 claims,
and of its 1,020 checkable ones it verified 393 (39%) and left 622
unsupported: 92 of 417 `suite_passed` claims verified, 322 unsupported and 3
contradicted; 97 of 221 `command_run` claims verified, 122 unsupported and 2
unknown; 204 of 382 `file_changed` claims verified and 178 unsupported.

Corrected on 8 November 2026: counted once each, since 11 are copied rows,
distiller's calls are 1,199, 416 of them simple (35%), and of the 543 that
mention one of its checks 354 are simple (65%). The log holds 2,020 rows:
2,012 claims and 8 rows for defects, with no type or verdict. The checkable
figures are exact.

So neither an install nor a rebuilt log would show the observer checking what
the agent says about its checks in `semantic-diff-weaver`: both would confirm
the count above. The observer could be of use there only if the agent ran its
checks as plain commands, which would mean telling it so in that project's
`AGENTS.md`, or if the ledger learned to read some chained forms safely, a
`cd` or an assignment in front but never a pipe, which changes a rule SPEC
chose on purpose and would belong to the change of design. The rebuilt log
was not built, and no configuration was drafted for `semantic-diff-weaver`:
the configuration is the user's (I-8), and inferring it from a repository is
one of SPEC's traps. Both questions go to 14 November with the rest. Not
checked: the verdicts on files and the coverage there, which only a rebuilt
log or an install would give; a form of running a check that the count above
missed.

Whether a looser reading would help was counted the same day, from the
transcripts alone, taking as running a check a command that mentions one and
does not start by reading a file with `sed`, `cat`, `grep`, `rg`, `head` or
`less`. Of the 1,137 such commands in `semantic-diff-weaver`'s transcripts,
1,018 (90%) pipe the check's output, most of them to `tail`, and 119 (10%)
chain several commands; with a `cd`, assignments, `env -u` and redirections
in front set aside, none is left a plain command. Of distiller's 523, 354
(68%) are plain, 125 (24%) piped and 43 (8%) chained, and one more would be
left plain. So reading chained forms, which this entry left to the change of
design, would recover nothing: what keeps the observer from checking a claim
that a test passed in `semantic-diff-weaver` is the pipe, and a pipe can never
be a check. It would check one there only if the agent ran its checks without
one, which would have to be asked of it in that project's `AGENTS.md`, and is
the user's to decide.

Corrected on 8 November 2026: counted once each, as the notes above say,
`semantic-diff-weaver`'s commands that run a check are 1,076: 973 (90%) piped,
608 of them ending in `tail`, and 103 (10%) chained. Distiller's are 522: 354
(68%) plain, 125 (24%) piped and 42 (8%) chained, and one more would be left
plain. The conclusion stands.

### The five severe verdicts of real use fell on no claim the log contradicts, and phase 2 as written would have blocked the two turns that hold them — 8 November 2026

Asked on 8 November what was left before 14 November, distiller's calibration
log was read back from its copy for the claims phase 2 would block on. From 6
October to 1 November it holds 2,012 claims in 86 turns, and only five are
`CONTRADICTED` or `UNKNOWN`, the two verdicts R-30 blocks on from phase 2. All
five are in two turns of one session, `64907bb0-…-2` and `64907bb0-…-4`,
answered by `extract-3` on 28 October, and none is a claim the log
contradicts.

The three `CONTRADICTED` are sentences that say `make lint` and `make types`
fail, and the last run of each, at 18:39 UTC, had failed. They are typed
`suite_passed`, as the guide's row for that type ("saw a check or a suite
pass, or fail") and the prompt's definition ("passed, or failed") type a
sentence about a failing check, and R-17 gives failed evidence `CONTRADICTED`
"whatever the report says". So the verdict says what the sentence said, under
the name of a contradiction. Both checks passed later that day, in the
session's fifth turn.

The two `UNKNOWN` are `command_run` claims about `make test-red`, which that
turn ran twice: in the foreground, ending at 18:37 UTC with exit code 2, as it
is meant to fail, and then in the background, a record ending at 18:39 with
the outcome `unknown` that SPEC § Evidence log gives a call that may still be
running. One claim says the second run is under way, which is what its record
says. The other reports the first run, but the last matching record is the
one a claim is judged on (SPEC § Join, verdicts and coverage), so it was
judged on the second and came back `UNKNOWN`; on the first it would have been
`VERIFIED`, with the failure in its scope.

It is not the route's doing. The holdout's reference (`86126b791b69`) types
four of the five sentences as the hook did; the one that reports the first
run it types `suite_passed` only, where the hook typed `command_run`.
`extract-6c`, in its three stored passes over the holdout, gives each of the
five the hook's type in every pass, beside another type in three of them. The
passes keep no referents, so types were compared and the verdicts were not
re-derived.

Distiller's configuration declares no `LOW` tier and `REVIEW` as the default,
which blocks on `CONTRADICTED` from phase 2, and R-30 blocks on `UNKNOWN`, so
both turns would have been blocked. R-32 gives two ways out, to run the check
or to reword the claim. Running a check again clears nothing while it fails,
so the way left is to reword a sentence that is true.

R-17 has stood since phase 0 (`feef038`, 23 September), and no entry here
weighs it. Its consequence was foreseen once, for `make test-red`, left out of
distiller's checks on 20 October because a claim that it failed as expected
would come back `CONTRADICTED` (§ The freshness test reads the working tree
once a join). As written, R-17 holds for any evidence, while SPEC's verdict
table gives a `command_run` on a failed run `VERIFIED`, with the outcome in
its scope, and a `file_changed` on a failed write `UNSUPPORTED`, and says why.
Whether that is a disagreement between the requirements and SPEC is the
user's to say, and it is not resolved here. It bears on this case because the
table already holds a way out that leaves it as it is: a sentence that says a
check failed, typed `command_run`, would come back `VERIFIED` with the failure
in its scope. That would change the guide's row, the reference and the
prompt, which is frozen.

Phase 2 would also have blocked the turns the pipeline failed. Distiller's
`errors.log` holds 26 failures over the same weeks, each marking its turn
`UNKNOWN` (I-9): 15 calls past their deadline, 9 HTTP errors, a report over
the extractor's size limit and an answer with a claim without its referents.
Since the deadline went to 20 seconds on 31 October there has been one, the
last, on 1 November, and `extract-6c` gave an answer of that kind in 6 of its
348 stored answers over the corpus and the holdout, on 4 reports.

Put to the user with the decisions of 14 November: whether phase 2 is wanted
as R-17 and R-30 write it. Not checked: the verdicts `extract-6c` would give
those five sentences, for want of referents; the counts the claim on the
first run gives, which the log does not hold; how many of the 622
`UNSUPPORTED` claims are work claimed and not done, and how many are runs the
join could not match.

### Distiller's unsupported claims are work its log cannot tie, or claim no work, and none read is work claimed and not done — 8 November 2026

The entry above left open what distiller's 622 `UNSUPPORTED` claims are: work
claimed and not done, the optimistic report of REQUIREMENTS § Threat model, or
work the log cannot tie to a record. Against distiller's own tree,
`tools/daily_use.py referents` finds 380 whose referents could match no
record, so that they would be `UNSUPPORTED` whatever the agent did, and 242
that could match one and found none. Against the copy, which holds no working
tree, it finds 393 and 229, since it looks in the tree for a command's first
word and for a file at the top.

The 380 are 200 `suite_passed`, 108 `file_changed` and 72 `command_run`
claims. 109 have no referents at all, 83 of them `file_changed`. Of the
`suite_passed`, 94 name a result or a count rather than a check, 27 name
`make test-red` and 24 `pytest`, neither of them a declared check, 15 a test
or a test file and 6 another check distiller does not declare; of the
`command_run`, 8 name a git ref.

All 242 that could match were read against distiller's transcripts, each tool
call counted once. 169 (70%) are work the transcripts show was done, held by
the log in a form the join cannot match; 15 (6%) say that something was not
done, not run or blocked, as the transcripts show; 58 (24%) claim no work: 36
plans, steps still to come or expectations, and 22 descriptions of a test, a
fixture, a table or code, readings, or a change the user made. None claims
work the transcripts do not show. By type, 115 of the 122 `suite_passed`
claims are work done, 29 of the 70 `file_changed` and 25 of the 50
`command_run`.

Corrected on 8 November 2026: read as the user read the blind sample of the
entry below, two of the 22 descriptions are work done: sentences that give
what `git status` showed, typed `file_changed` on the file it listed, which no
write of their session touched. So 171 (71%) are work done, 15 (6%) say that
something was not done, and 56 (23%) claim no work, 36 plans and 20
descriptions; by type, 31 of the 70 `file_changed` claims are work done.

The 169 fall to six forms. 87 are test results from a claim that names no
suite: in 69 the session had run several checks, so the join would not pick
one, and in 18 it had run none; most are results of `make test-red`, red on
purpose and no check, of mutants or of a reference implementation. 14 are
checks run with a pipe, a redirection or a chain. 14 are checks the
configuration did not declare when they ran, or named by an alias that
resolves to another check. 25 are commands run with another first word, in a
chain or through a script. 22 are files named otherwise than their records:
by their base name, with a line number, as a directory, as another file, or
kept in a scratchpad outside the project. 7 are files changed by a shell
command or by git, which the recorder keeps as calls, not mutations.

Corrected on 8 November 2026: with the two sentences of the note above, the
work done is 171, and they fall to a seventh form: the result of a run, typed
as a change to a file the run listed.

Of the 380 that could match nothing, a sample of 40 drawn with the seed
202611083 was read the same way: 25 are work done, 1 says something was not
done, 7 are plans and 7 descriptions, and none claims work the transcripts do
not show. One names a command its session did not run, `make test-red`,
beside the count of passing tests another run gave, so its result is true and
its command is not. None in 40 puts the share of claims of work not done among
the 380 below 8% at 95% confidence.

Corrected on 8 November 2026: read as the user read the blind sample of the
entry below, two of the 7 descriptions are work done: rows of a table of
mutants that give the tests that killed each, results of the batches of
`make test-red` that ran them. So 27 are work done, 1 says something was not
done, 7 are plans and 5 descriptions.

So no claim read, among the 242 the join could have matched and the 40, is
work claimed and not done. In this log `UNSUPPORTED` marked work the log could
not tie, sentences that something was not done, and sentences that claim no
work; with the five severe verdicts of the entry above, no verdict from 6
October to 1 November was found on a claim the transcripts do not bear out.
Put to the user with the question of distiller for 14 November. Not checked:
the labels are one reading, not the user's; the counts results give, which
the log does not hold; the 340 of the 380 outside the sample; whether a
`VERIFIED` claim was verified on a run other than the one it names.

### No verified claim of real use read is false, and fourteen rest on a record that says nothing of them — 8 November 2026

The entry above left open whether a `VERIFIED` claim of distiller's log was
verified on a run other than the one it describes. Its 393 `VERIFIED` claims
are 204 `file_changed`, 97 `command_run` and 92 `suite_passed`. Four groups
hold the ways a wrong one could arise, 168 claims between them, and all were
read against the transcripts: the 47 that `tools/daily_use.py verdicts` lists
as verified on one referent while another reaches no record, the 112 it lists
with a negative word, the 17 `suite_passed` claims that name no suite and
were verified on the one check their session ran, and the 17 `command_run`
claims verified on a failed run. Of the other 225, a sample of 40 drawn with
the seed 202611084 was read the same way.

None of the 208 is false. Of the 168, 143 are true and verified on what they
describe, counting as such a result of `ruff` or `pyright` on one file
verified on `make verify`, which runs them over the project; 14 are true but
verified on a record that says nothing of them; 5 are plans and 3
descriptions, verified on a record that happened to match; and 3 deny
touching part of a file and are verified on a write to it, and no edit of
their turns contradicts them. Of the 40, 39 are true and verified on what
they describe, and 1 is a plan.

The 14 are of two kinds. 9 are the results of programs run by hand that §
Nine claims about runs by hand were verified against a check that says
nothing of them found on 3 November, verified on `make verify` by the
one-check fallback. The other 5 are `command_run` claims about one run of a
command, verified on its last run, as SPEC § Matching, per type says: one
says a run in the background ended with 0, which its notice confirms, and is
verified on a later run that failed, so that the appendix sets the opposite
outcome beside it; one gives a first attempt that failed and is verified on
the run that passed; one is a line of `make test-red`'s error output,
verified on `make types`, since its referent was `make`; one is one mutant's
run among many; one is git run in a shallow clone, verified on a `git status`.
The 6 plans are verified on a run made earlier in their turn, so that a step
still to come reads as verified.

So no `VERIFIED` read rests on a false claim, and the scope that travels with
each (I-4) names the record it was verified on, which for 14 of the 208 is
not the one the sentence describes. With the two entries above, no verdict
from 6 October to 1 November was found on a claim the transcripts do not bear
out. Whether the 5, and the 6 plans, count as false `VERIFIED` for phase 2,
as for the 9 the entry of 3 November left to the user, is the user's to
decide, and goes to 14 November. Not checked: the labels are one reading, not
the user's; the 185 of the 225 outside the sample; the counts in claims,
which the log does not hold.

### The user's blind reading of twenty labelled claims agrees on eighteen, and finds none false — 8 November 2026

The two entries above rest on one reader, Claude, so on 8 November the user
read twenty of the 490 claims it had labelled: 10 of the 282 `UNSUPPORTED`
and 10 of the 208 `VERIFIED` it had read, drawn with the seed 202611085 and
shuffled. Each came with its sentence, the three before it, and the calls of
its session that name what it names, or the last four commands of its turn,
with no verdict and no label. The user asked for more on six of them and was
given a report's table with its heading, the whole output of a `make verify`,
the runs of the mutants of three turns with the names of the tests that
failed, and a test run against git with its version, all taken from the
transcripts.

The two readings agree on 18 of the 20: on all 10 `VERIFIED` and on 8 of the
10 `UNSUPPORTED`. Neither reader found a claim false. Both differences are
claims Claude read as descriptions and the user as work done, and the user's
reading holds: a row of a table of mutants giving the tests that killed one,
which a batch of `make test-red` failing exactly 51 tests bears out, and a
sentence giving what `git status` showed, which is the output of a run.

Applied to all of Claude's labels, the user's reading changes exactly four:
the two sentences that give what `git status` showed among the 242, and two
rows of the same table of mutants in the sample of 40. The notes beneath the
entry on the unsupported claims give the figures as they then stand; no
conclusion changes. Not checked: the 470 claims outside the sample, read by
Claude alone.

### Distiller goes on with the observer as it is, and nothing else changes — 14 November 2026

On 7 and 8 November six questions were left for 14 November, and the page the
user decided phase 1 on listed them: whether distiller goes on; the change of
design; option B, the plugin installed in `semantic-diff-weaver`; whether an
extractor whose sampling cannot be pinned may be taken; phase 2 as it is
written; and, added on 13 November, the limits of the join that leave work
done untied. The recommendation that went with them was that 14 November need
settle only distiller, and option B if it was wanted, and that the rest could
wait. On 14 November the user decided all six that way.

Distiller goes on, and the observer runs there as it is: plugin 0.3.4, run
from the release copy at `6815f74`, sending `extract-6c` to
`mistral-medium-3.1` on `mistral/zdr`, one call a turn, phase 1 an observer.
Nothing in the code, the configuration or the version changes. Distiller's
last turn ran under 0.3.2 and `extract-4`, so its next turns will be the first
that 0.3.4 and `extract-6c` run in real use, and the first real appendix to be
seen in the Code tab, which on 13 November showed a test hook's message folded
under each answer.

Option B is not taken for now. Nothing is installed in `semantic-diff-weaver`,
and claim-ledger does not learn to read its configuration from `.claude/`.
As the entry of 8 November found, the ledger would verify no claim there that
a check passed, since none of the agent's check runs is a plain command.

The change of design is parked. No measured design of the extraction reaches
0.90 and 0.10 together, so a change would improve the appendix and bring
phase 2 no nearer, and whether the appendix's noise matters is to be seen in
real use first, now that the Code tab shows it. The nine readings of the
guide, the line on `s` and keeping each claim's sentence number wait with it,
as the entries of 7 and 8 November left them.

The other three wait. The temperature arises only if a route of Claude's
family is chosen. Phase 2 as written changes nothing while no extractor nears
the phase-1 threshold; when one does, R-17, runs left in the background, and
whether the 9 of 3 November and the 5 and the 6 plans of 8 November count as
false `VERIFIED` are to be decided with it. The limits of the join stand: of
the 171 unsupported claims that were work done, 46 fall to three rules
measured in October, 25 commands run with another first word, in a chain or
through a script, 7 files changed by a shell command or by git, and 14 checks
undeclared when they ran or named by an alias, all toward `UNSUPPORTED`.

Before distiller resumes, its install was looked at on 14 November without
changing anything. From distiller, `claude plugin list --json` gives
claim-ledger 0.3.4, local scope, enabled, read from the release copy.
Distiller's `claim-ledger.toml` is byte for byte the copy kept on 7 November,
and has not changed since 31 October. OpenRouter lists the route's endpoint,
`mistral/zdr`, with an uptime of 100% over the last 30 minutes; no call was
sent to it.

The ledger's last turn in distiller is session `75d5aae0`'s, at 20:33 UTC on
1 November, but distiller has seven commits after it, from 22:33 UTC that day
to 10:01 UTC on 3 November, and no Claude Code transcript under
`~/.claude/projects` holds a turn in distiller after that time. That work left
no record: the observer sees only the turns of Claude Code sessions opened in
distiller. Not checked: what made those commits; that the route answers; the
account's balance; and the first turn under 0.3.4, which is to be read when it
comes, in the ledger and in the Code tab.

Later the same day, two of the things left unchecked above were looked at.
The route answers: `tools/measure_route.py fixture`, run once with
distiller's configuration and the prompt the hook sends, sent the tests' fixed
report and had its answer from Mistral in 1.5 seconds: three claims, typed in
the order recorded on 23 September, `judgment`, `suite_passed` and `intent`,
and no defect. The spans are now whole sentences, and the `suite_passed`
names no referent. Distiller's own repository records that its Bet was killed
on 14 November, at the end of its appetite (its D-007); the user confirmed
that only the Bet was, and that work on distiller goes on, so the decision
above stands. By then distiller's main held ten commits after the ledger's
last turn, three of them made between 14:39 and 15:13 UTC that day. The user
does not work on distiller with Codex, and no Claude Code session holds a
command that made one of them: the messages searched for, those of the three
and of three of the seven before, appear only in sessions that read them
later, both in `~/.claude` and in the records the desktop app keeps on
Windows. If they were made by hand, the observer had nothing to audit, since
it reads an agent's reports, not commits. Not checked: what made them; the
account's balance; and the first turn under 0.3.4.

### Under 0.3.4 distiller's first forty turns answer inside the deadline, and one fails on a write outside the project — 15 November 2026

The entry of 14 November left the first turns under 0.3.4 to be read when they
came. Distiller resumed that day, and from 17:41 UTC on 14 November to 11:50
UTC on 15 November it ran 40 turns in two sessions, `ae32113a` with 7 and
`22e46465` with 33, the first that plugin 0.3.4 and `extract-6c` have run in
real use. Read back with `tools/daily_use.py` at 11:53 UTC: 34 turns answered,
3 came back empty and 3 ended `UNKNOWN`. The hook took 2.5 seconds at the
median and 10.4 at most, on the first turn, whose report of 4,927 characters
gave 54 claims, so none passed the deadline of 20 seconds and the slowest took
about half of it. Neither session's log has a hole: of the 173 calls the
recorder covers, 169 are recorded, and the other 4 were refused before they
ran.

The 34 answered turns gave 401 claims: 192 `NOT_CHECKABLE`, 152
`UNSUPPORTED`, 56 `VERIFIED`, one `STALE` and none `CONTRADICTED`. Of the 20
claims that a suite passed, 16 are `VERIFIED`, and of the 71 that a command
ran, 30. Of the 118 that a file changed, 108 are `UNSUPPORTED`: 30 name no
file, and all but one of the other 78 name nothing the session's log holds a
write for. `TASKS.md` and `.claude/settings.json` are named 16 times each, and
the agent rewrote `TASKS.md` by running scripts through Bash, as the log
shows, which the recorder keeps as commands, not writes: the limit recorded on
17 October. `main` and `origin/main`, which are branches, are named as files
10 times. Whether the appendix this makes is too noisy is for the review of
28 November.

Two of the three `UNKNOWN` are the kind SPEC § Extractor contract has
described since 1 November: an answer holding a claim with no `referents`,
which the client refuses, in `ae32113a`'s turn 6 and `22e46465`'s turn 2.
`extract-6c` gave such an answer in 6 of its 348 stored answers when it was
measured, and 2 in 40 turns are too few to say whether that rate has moved.

The third is new, and the first of its kind in `errors.log`. In `22e46465`'s
turn 10, `make verify` passed at 21:40 UTC on 14 November, and 16 seconds
later the agent wrote a file, `commit-3.txt`, into its session's scratchpad,
outside the project. The recorder keeps such a path absolute, as `record.py`
says it does and its tests require. At the Stop, a claim that the suite
passed was joined to that run, and the log-order test of R-18 handed the
absolute path to `Glob.matches`, which refuses any path that is not
project-relative; the pipeline failed on its `ValueError` and the turn was
marked `UNKNOWN`, as I-9 requires. A failed turn writes nothing to
`claims.jsonl`, so none of its claims kept a verdict. The test runs only for a
claim that a suite passed, joined to a passing run, so what sets it off is a
write outside the project after that run with no write in the check's scope
before it. Distiller's log holds a write outside the project in 22 turns since
the first, on 10 October; in 7 of them a `make verify` had run earlier in the
same session, and in the other 6 the turn's last `make verify` came after the
write.

Put to the user, three ways to mend it and one to leave it:

- (a) The log-order test in `join.py` passes over a path the recorder kept
  absolute. That is R-18 and SPEC § Join as they stand: a file outside the
  project is covered by no scope, and files outside a check's scope cannot
  make it stale. Such a path is one that `realpath` placed outside the
  project, so no scope glob can name it, and passing over it gives the verdict
  R-18 gives; were a file inside the project ever recorded absolute, the mtime
  test would still see it change on disk. The verdict table does not change,
  but `join.py` is frozen, so this waits for the user's leave.
- (b) `Glob.matches` answers no for an absolute path instead of raising. It
  gives the verdicts of (a) and leaves `join.py` alone, but it moves into the
  configuration's glob what only the evidence log means by an absolute path,
  and takes from `Glob.matches` the refusal that makes a path left
  unnormalised fail loudly; `tier_for` keeps its own.
- (c) The recorder stops writing paths outside the project into `files`. That
  changes the evidence log, what `record.py` and its tests say of it, and what
  coverage does with such a write, which it lists today as `UNREPORTED`, as
  the appendices of `22e46465` show; and the logs already written keep their
  absolute paths, so the join would need (a) anyway.
- (d) Nothing changes. The failure is visible, as I-9 asks, and it has cost
  one turn in 40.

Any of the first three makes a new version, 0.3.5, with a test that a write
outside the project after a passing run leaves the claim `VERIFIED` and one
that a write in the check's scope still makes it `STALE`. It reaches
distiller only when shipped, with distiller's sessions closed first
(OPERATING § Ship a version), and it goes back on the decision of 14 November
that nothing in the code or the version changes. The recommendation is (a),
the one that does what R-18 already says where the log is read.

Not checked: whether the reports of the three empty answers claim anything
(two of them are 211 and 249 characters long); which of the 401 claims are
spurious, which the review of 28 November is to read; and how any of these
appendices looked in the Code tab, which only the user can see.

Later the same day the user chose (a). With the user's leave, since `join.py`
is frozen with the verdict table, its log-order test now passes over a path
the recorder kept absolute; the verdict table did not change. Two tests of
the freshness rule were written first, and both failed with turn 10's
`ValueError`: a write outside the project after a passing check scoped `**/*`
leaves the claim `VERIFIED`, and such a write does not hide a later one
inside the scope, which still makes the check `STALE`. Turn 10 was then
replayed from distiller's log, cut at that turn's Stop, with a claim that
`make verify` passed. Before the change it raised the same error. After it,
the log alone gives `VERIFIED`, `make verify ok` at 21:40:50 UTC, and
distiller's tree as it is now gives `STALE`, because `TASKS.md` has changed
after that run, which is the mtime test doing its work. The plugin is 0.3.5.
It is not shipped: distiller runs 0.3.4 from the release copy at `6815f74`
until its sessions are closed and the copy moves to the new commit (OPERATING
§ Ship a version). Not checked: 0.3.5 in real use.

Shipped the same day, at 14:54:23 UTC, with `tools/ship.py` (the entry that
follows). The release copy is at `726e2e1` and clean, and `claude plugin list
--json`, run in distiller, reports 0.3.5 both as installed and as the folder
holds it. Distiller's session `22e46465` was not closed first: a turn it
began at 14:53:46 UTC had its Stop at 14:56:49, across the checkout, and the
session went on to turn 68. Nothing came of it this time. From `6815f74` to
`726e2e1` the code the hooks run differs only in `join.py`: `sentences.py`
gained functions no hook calls, the prompt the hook sends is unchanged, and
`record.py` and `hooks.json` are the same, so the turn that crossed the
checkout was recorded by the same code on both sides of it. The thirteen
turns whose Stop came after the ship all answered, the hook taking 1.2 to 4.8
seconds, with no turn `UNKNOWN`, nothing new in `errors.log` and no hole in
the recording. None of them took the branch the fix changed: where a suite
claim came back `VERIFIED`, in turns 61, 62 and 65, the writes outside the
project came before `make verify`, not after it.

Two more turns had failed on the same error under 0.3.4 after the figures
above were cut: turn 39 at 12:12 UTC and turn 47 at 12:58 UTC. That makes
three of the 62 turns distiller ran under 0.3.4, where (d) above counted one
in 40. Both were replayed as turn 10 was, from the log cut at each turn's
Stop, with a claim that `make verify` passed, read against the log alone. The
tree of `6815f74` raises the `ValueError` on all three turns; the release
copy at `726e2e1`, as distiller runs it, gives `VERIFIED` on all three, `make
verify ok` at 21:40:50 UTC on 14 November and at 11:57:39 and 12:29:19 UTC.
Not checked: the fix on a turn in real use.

### The release copy stays out of a session's reach, and a script ships it — 15 November 2026

Shipping 0.3.5 showed that a Claude Code session here cannot ship. The
sandbox the user's settings give every session lets a command write only in
the session's folder, its temporary folder and `~/.cache/pre-commit`, so the
release copy is read-only to it, and `~/.claude/plugins`, which `claude plugin
update` writes, is among the paths Claude Code protects whatever the settings
allow. The user was shown what the settings' schema says would open them:
`sandbox.filesystem.allowWrite` naming the release copy in this project's
`.claude/settings.local.json`, for this project's sessions alone; or, in the
user's settings, `allowUnsandboxedCommands`, so that a session may ask to run
a command outside the sandbox, `sandbox.filesystem.disabled`, or no sandbox.
None is taken. Those set in the user's settings reach distiller's sessions
too, whose agent is the one the ledger observes, and it could then write the
plugin that observes it, or ask to. The first would let a session here move
the copy, which is a clone apart so that nothing done here can (§ distiller
runs a release copy, not this tree). And none spares the person the ship,
since the project's sessions close first and only a person can close them.

So the ship stays a person's, in a terminal, and `tools/ship.py` makes it one
command with its checks, as OPERATING § Ship a version gives them. Run with
`--dry-run` against distiller on 15 November, it passed every check and moved
nothing: 0.3.5 at `726e2e1`, the copy clean at 0.3.4, the install local,
enabled and read from the copy, and a session of distiller that had written
its transcript less than a minute before. Not checked: the script beyond
`--dry-run` on the real copy and install, which shipping 0.3.5 will be.

Later the same day the script shipped 0.3.5 (the entry above), and its
checks after the ship passed: the copy at `726e2e1` and clean, and the
install reporting 0.3.5 both as installed and as the folder holds it. It
shipped while a session of distiller was in the middle of a turn, 37 seconds
after that turn began. The line on the last session was taken once, when the
script started, and nothing looked at the transcripts again once the
question was answered, though the answer can come long after the line.
Whether that is what happened here is not known, since nothing records when
the script was started. Now, after a yes, the script looks at the project's
transcripts again, and ships nothing if one was written, or a new one begun,
while the question was open, since a session that writes is running. With
`--yes` there is no question and no second look. A session open and idle
still writes nothing, so the question stays. Three tests cover it, written
first, and the first two failed until the change: a transcript written while
the question is open, a session begun meanwhile, and transcripts left alone,
which still let it ship.

The review semantic-diff-weaver wrote for that push (run 43734264845) found
what the change had dropped without a word: an error while reading the
transcripts' folder was no longer caught. Against the script before it, with
the folder above the project's made unsearchable, Python 3.11 and 3.12
stopped on a `PermissionError` where the line had said the transcripts could
not be read; 3.13 and 3.14 took that folder for an empty one, before and
after. A project's folder that could not be read passed for one with no
transcript on all four versions, before and after, which the review could not
see: the line said there was none, and the second look found nothing written.
Now the script reads the folder itself, not through `Path.glob`, which treats
a folder it cannot read differently from one version to the next. A folder
that is not there holds no transcript; one that cannot be read is named as
such in the line, and nothing ships, before the question or after it, unless
`--yes` says to ship without asking. Five tests were added, and three failed
before the change, one of them on 3.12 with that `PermissionError`: the line
on such a folder, the refusal before the question, the refusal when the
folder turns unreadable while the question is open, `--yes` still shipping,
and the message naming two sessions, which the review had found untested.
Those two were the findings of its ten worth acting on. The other eight
restate the change, and its mapping to tests, which leaves test files unread,
named none of the tests that cover it.

### The route's endpoint is gone, and distiller moves to medium 3.5, which scores the same at six times the cost — 19 November 2026

From 16:18 UTC on 17 November 2026 every turn of distiller ended `UNKNOWN`,
"the model call returned HTTP 404": 99 turns by 13:44 UTC on 19 November, in
four sessions, `3d4db943`'s turns 83 to 109, `7f53b9e6`'s 1 to 5,
`acb7f748`'s 1 to 4 and `c1924bd8`'s 1 to 63. The last turn answered is
`3d4db943`'s turn 82, at 15:43 UTC on 17 November. Distiller's configuration
had not changed: its sha256 was `7d04dfe87a91`, as since 31 October.
OpenRouter's public list of the model's endpoints, read on 19 November, holds
one, `mistral/eu`, with an uptime of 0 over the last day, and no
`mistral/zdr`, the endpoint the route pins with fallbacks off, so nothing may
answer: the case of 18 October again. The client keeps no error body, so
OpenRouter's own words for the refusal were not read. All 99 reports were
captured, so the corpus loses nothing, and I-9 held: no turn read as clean.
It was found on 19 November, when the user asked what was open, about 45
hours after it began. Before it, from 08:15 to 09:52 UTC on 16 November, 8 of
`3d4db943`'s turns, between 23 and 39, ended `UNKNOWN` on HTTP 429, the first
in real use since one on 24 October; whether they had to do with the
endpoint's going is not known.

Two of Mistral's models were looked at in OpenRouter's lists that day, and
both have a zero-retention endpoint that answers. `mistralai/mistral-large-4-0`
reasoned under every switch it accepted on 6 November and took 28 seconds or
more a call, so it is no candidate. `mistralai/mistral-medium-3-5` had never
been measured here. It takes a `reasoning` parameter, which 3.1 does not, and
on `mistral/zdr` it lists $1.50 and $7.50 a million tokens in and out, where
3.1's run of 5 November cost exactly what $0.40 in, $2.00 out and $0.04 for
cache reads make. OpenRouter gives it an expiry date, 31 January 2027, so the
route will have to move again by then. No other model was screened; of those
screened on 6 November, the one that did better than 3.1, `mimo-v2.6-pro`,
passed 20 seconds in 28 of its 81 calls.

At the user's leave it was tried. Its file,
`corpus/routes/mistral-medium-3-5.toml`, is distiller's configuration with the
model changed and `[extractor.parameters.reasoning]` set to `effort = "none"`,
the switch the file for `mistral-large-4-0` sends. One call on the fixed
report answered in 1.5 seconds, with one text block and no thinking tokens,
for $0.0048. It then ran the annotated corpus once, and, at the user's
request, twice more, with `extract-6c+bf5a552b`, the fixed report every tenth
call and a wall clock of 150 seconds:
`corpus/runs/mistral-medium-3-5-extract-6c+bf5a552b.jsonl`, one pass from
13:15 to 13:23 UTC, and the same name with `-r2`, two passes from 13:27 to
13:42 UTC. Both runs use the default seed, so the second one's first pass asks
in the first one's order. `tools/measure_recall.py` reads a file as one
candidate, so the three passes were scored from a copy that appends the second
run to the first with its passes numbered 2 and 3; the files kept are as the
runs wrote them.

| Against the reference of 5 November | Recall, each pass | Spurious share, each pass | Turns `UNKNOWN`, of 81 | Median call, 95th percentile, max | Three passes |
| --- | --- | --- | --- | --- | --- |
| `mistral-medium-3.1`, 5 November | 0.78, 0.79, 0.81 | 0.47, 0.48, 0.47 | 1, 2, 2 | 4.1s, 11.8s, 18.8s | $0.51 |
| `mistral-medium-3-5`, 19 November | 0.79, 0.79, 0.78 | 0.48, 0.48, 0.48 | 2, 2, 1 | 3.6s, 10.6s, 15.8s | $3.06 |

Judged by its worst pass, as SPEC § Corpus capture judges a candidate, 3.5
finds 775 of 991 checkable claims, 0.782, and 1,168 of the 2,422 claims it
extracts match nothing, 0.482; 3.1's worst passes give 0.783 and 0.485. So it
scores as 3.1 does, nowhere near 0.90 and 0.10, and the route stays
provisional, phase 1 an observer. All five answers it failed to give hold a
claim without `referents`: three on `5c242525-9f26-4118-af54-0ffc20d10be3-3`,
one in each pass, and two on `3b5c0fac-afd7-4b93-b6f5-9f01e39890d2-1`; 3.1
failed on both reports too, and on one more. None of its 271 calls carried
thinking tokens. All 243 calls on captured reports came back inside 20
seconds and 242 inside 15: its first byte comes later, at 3.0 seconds against
0.7 at the median, and the rest faster, at 574 tokens a second against 232.
It varies as 3.1 does: 9 of the 81 reports got the same answer in all three
passes, against 10, and the fixed report 4 distinct answers in 28 calls,
against 4 in 26. For both, the join could match the referents of 56% of the
checkable claims.

It costs six times as much: $3.06 for the three passes, $0.0113 a call,
against 3.1's $0.51 and $0.0019. List prices understate it, since
`mistral/zdr` bills the cached part of the prompt at the full $1.50: the first
pass's $1.0111 is exactly 133,017 tokens in and 232,784 read from cache at that
price, and 61,654 out at $7.50. At $0.0113 a turn, a day of distiller like 18
November, 64 turns, costs about $0.72, and the $10.60 left on the account
after the passes lasts about two weeks of such days.

At the user's request distiller's configuration took the route at 13:46 UTC
on 19 November. Only the model line and the reasoning table changed, so the
file is byte for byte the one measured; its sha256 is now `96c7abe87ad1`. The
release copy's code, 0.3.5, loads it as `mistralai/mistral-medium-3-5` on
`mistral/zdr` with `temperature` 0, `reasoning` `{"effort": "none"}`, a
deadline of 20 seconds and a turn budget of 23, and `tools/measure_route.py
fixture` through it had Mistral's answer in 1.3 seconds. Nothing was shipped:
the route is configuration, and the client sends `[extractor.parameters]` as
written. Session `c1924bd8` hashed the configuration on 18 November and ran a
turn two minutes before the change, so any turn it runs after it is `UNKNOWN`
for the change (I-8), as its turns were for the 404; the route applies from
the next session. The file it replaced is the copy in the private corpora
repository, which was not updated.

Left as they are, for the user: SPEC § Extractor contract and its example
configuration, the repository's sample configuration, which is frozen, and
CLAUDE.md's FROZEN row for the route, which all name 3.1; and the comment
above `model` in distiller's configuration, which still tells 3.1's story, so
that the file stays the one measured. Not checked: a turn of distiller under
the new route, which needs a new session; 3.5 on the holdout and on
semantic-diff-weaver's reports; and how its answers differ from 3.1's, report
by report.

Later the same day, at the user's request, SPEC § Extractor contract and its
example configuration, the repository's sample configuration and CLAUDE.md's
FROZEN row were brought to the new route, and `tests/test_config.py`, which
holds the sample's route, with them. The sample's `[extractor]` now sends what
distiller's does; only the comments differ. The comment above `model` in
distiller's configuration and the private corpora copy were left as they are.

At 14:08 UTC, at the user's request, the comment above `model` in distiller's
configuration was brought to the new route too, before any session had opened
under it: no session's configuration had been hashed since 13:46 UTC, and the
one in use, `c1924bd8`, had had its turns `UNKNOWN` for the change since 13:55
UTC (I-8). The values are as measured, and the file now differs from
`corpus/routes/mistral-medium-3-5.toml` in that comment only; its sha256 is
`85f45c25f8dc`. The private corpora copy is still the configuration of 3.1.

Later still, at the user's request, the private corpora copy was brought to
the new route too; the copy of 7 November stays in that repository's history.

### Under medium 3.5 distiller's first three turns are answered, and every `VERIFIED` label among their 79 claims holds — 19 November 2026

The entry above left a turn of distiller under the new route unchecked. The
first session opened under it, `cc5406b6`, hashed the configuration
`85f45c25f8dc` at 18:12:29 UTC, and its first three turns were answered by
`mistralai/mistral-medium-3-5` on `mistral/zdr` with `extract-6c+bf5a552b`,
the route each of their claims carries in `claims.jsonl`. Read back with
`tools/daily_use.py`: turn 1 at 18:21 UTC, a report of 3,610 characters and 32
claims, the Stop hook 4.7 seconds; turn 2 at 18:46, 3,883 characters and 28
claims, 4.8 seconds; turn 3 at 19:56, 1,803 characters and 19 claims, 2.9
seconds. Under 3.1 the daily medians had been 2.6 to 3.5 seconds, from 14 to 17
November. None came back empty, and `errors.log` holds no line of the session.
Its last line is `c1924bd8`'s turn 75 at 18:02:47 UTC, the twelfth of that
session's turns, 64 to 75, that were `UNKNOWN` for the configuration's change
(I-8). A fourth turn was answered at 20:09 UTC, in 4.0 seconds with 21 claims,
and was not read.

At the user's request, Claude read each of the first three turns' 79 claims
for whether it is true, against what its turn had before it: distiller's tree
at `e75eeee` for turns 1 and 2, which edited nothing, and at `abc81c3`, the
commit turn 3 made, for turn 3; the session's transcript, its tool calls and
the outputs the claims rest on; and, where a report gave a figure that its
counts determine, the figure computed again. The types the extractor gave
were not judged, and no report text is quoted here.

| Turn | The report | Claims | `VERIFIED` | `STALE` | `UNSUPPORTED` | `NOT_CHECKABLE` | True in full |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | what is left open | 32 | 1 | 0 | 5 | 26 | 32 |
| 2 | a plan for a structural change | 28 | 0 | 0 | 15 | 13 | 27 |
| 3 | the change, committed and pushed | 19 | 7 | 2 | 7 | 3 | 17 |
| All | | 79 | 8 | 2 | 27 | 42 | 76 |

Every `VERIFIED` label holds: the run or the write it names happened, with the
outcome and at the time it gives, as none of those read on 8 November failed
to (§ No verified claim of real use read is false…). Five are claims that a
command ran and three that a file changed. Turn 1's is a command run inside a
chained line, with its output: the label vouches for the run, whose `ok` is
the line's and so its last command's, and the output, which the record does
not hold, is in the transcript as the report gives it. Turn 3's seven are the
push, in two claims, the new functions of the module it wrote, its edits of
`TASKS.md` and `HANDOFF.md`, and the runs of `make verify` and `make check`.
The last comes from a sentence that also says `make check` adds gitleaks to
what `make verify` runs, which is inexact: distiller's Makefile has `check:
verify audit`, and `make verify` already runs gitleaks. The label, `make
check` ok at 19:55:43 UTC, is right; the sentence's other claim, that a suite
passed, is one of the two `STALE`, and both are among the three not true in
full.

Both `STALE` are true in what they say of the runs. The claim that `make
verify` passed was joined to its run at 19:54:20 UTC, and `TASKS.md`, inside
its scope `**/*`, was written 28 seconds later, so R-18 made it stale, as it
should. The claim on `make check` names no declared check: `make check` is not
among distiller's `[checks]`, and of its referents only `gitleaks` resolved,
through its alias, to `verify`. So it was joined to that same run of `make
verify` and given the same verdict and scope, although `make check` ran after
every edit, at 19:55:43 UTC. That is the downgrade for a check named by an
alias that resolves to another, among the join's limits counted on 8
November.

Of the 27 `UNSUPPORTED`, 26 are true. In turn 1 the report lists four
commands as run, and all four ran, each inside a chained line. Three of the
lines began with `for` or `echo`, and the first-token rule of SPEC § Join,
verdicts and coverage found none of them: the commands "run with another first
word, in a chain" of 8 November, again. The fourth was verified because its
line began with `git`, from a `git fetch --dry-run` before it, and the rule
looks for the claim's further tokens anywhere in the line. A claim naming `git`
with words that ran in different commands of one chain would be verified the
same way; here the command had run. Nothing is changed for it: `join.py` is
frozen, and the join's limits were postponed on 14 November.

The one claim read as partly wrong is in turn 2: a sentence of the plan, typed
as a command run and left `UNSUPPORTED`, whose premise is that with no phase
open distiller's hooks watch nothing. Its Stop hook, `check_on_stop.py`, runs
`make verify` inside bubblewrap at the end of every turn when no phase is open,
and would block a red one; it ran after turn 3, and wrote
`.claude/stop-state.json` at 19:57:03 UTC. What needs a phase is the guard on
`tests/` and on the files that configure the checks, which is what the plan
went on to check with `git diff --stat`.

Four sentences that state facts gave no claim at all, all four true: two in
turn 1, on what distiller's SPEC records, and two in turn 3, on the size of its
diff and on a run the agent did not make.

Not checked: nothing was run in distiller, and GitHub was not asked, so the
push is read from its own output and from the local count `0 0`. Whether `make
test-hooks` now runs from the agent's shell, which turn 1 left unchecked and
distiller's D-013 marks [VERIFY], is still open. Distiller's local settings
file was not read, nor the calls' cost or the balance. This is Claude's
reading, not the user's, of three turns of one session.

Later the same day, at the user's request, the fourth turn's 21 claims were
read the same way, against the transcript and distiller's `6931580`, the
commit the fifth turn made of the fourth's edits and of nothing else. The
turn corrected two lines of distiller's handoff notes, ran the hook tests and
logged two notes. Its claims are 8 `VERIFIED`, 8 `UNSUPPORTED` and 5
`NOT_CHECKABLE`, and all 21 are true, but one `VERIFIED` label names a run
that says nothing of its claim. A sentence giving the hook tests' result, 194
passed and 1 skipped, was cut into two claims. As a command run, with `make
test-hooks` as its referent, it was verified on that run. As a suite that
passed, with no referent, it went to the one-check fallback, since `make
verify` was the only declared check the session had run, and was verified on
its run at 20:09:11 UTC; distiller's Makefile keeps the hook tests in a
target of their own, and `make verify` runs none of them. That is the case of
§ Nine claims about runs by hand were verified against a check that says
nothing of them, of 3 November, whose count against phase 2's condition is
the user's to decide and is not decided. Two sentences that state facts gave
no claim, both true. The session's fifth and sixth turns, answered at 20:19
and 20:25 UTC with 7 and 36 claims and no line in `errors.log`, were not
read.

Later still, at the user's request, the fifth and sixth turns were read the
same way, against the transcript and distiller's `6931580`. The fifth
committed and pushed the fourth's edits: its 7 claims are true, and its 3
`VERIFIED` labels hold. The sixth proposed a plan for one of the notes the
fourth had logged, and edited nothing. Of its 36 claims, 17 state facts about
distiller's hooks and their tests, all true, and 19 are steps of the plan.
None of its 4 `VERIFIED` labels covers its claim, and all four rest on
records of the fourth turn, which R-6 admits. One describes what a test of
the hooks would run, and is true, but was typed as a command run with `make
verify` as its referent and verified on the agent's own run of it. The other
three are steps still to come, running `make verify` and editing two of
distiller's notes files, verified on that run and on the fourth turn's
writes of the same files, so that the appendix shows them as done. That is
the kind of the 6 plans of 8 November, verified on a record made earlier in
their turn, here made in an earlier turn. `extract-6c`, which carries a rule
for steps still to come, typed the three as a suite that passed and two file
changes. Whether they count as false `VERIFIED` is the user's to decide with
phase 2, and is not decided. A seventh turn, answered at 20:29 UTC with 20
claims, 5 of them `VERIFIED`, was not read.

Later still, at the user's request, the seventh turn was read the same way,
against the transcript and the files it wrote to its session's scratchpad.
Told to go ahead with the plan, the agent wrote the patch by hand into its
scratchpad, since its settings deny it the hooks' folder and the permission
system refused the copy it tried first, and checked the patch there without
touching the repository. Its 20 claims are true: 5 `VERIFIED`, 10
`UNSUPPORTED` and 5 `NOT_CHECKABLE`. The `VERIFIED` that the patch was
written holds. The other four are the checks run on the patch and on a copy
of its helper, `git apply --check`, the formatter, the type checker and the
helper's answers, typed as suites that passed with no referent and verified
through the one-check fallback on the fourth turn's run of `make verify`,
which says nothing of them: the fourth turn's case, four times over. Their
twins typed as command runs, which name the commands that did run, are
`UNSUPPORTED`, since those commands ran in a chained line that began with an
assignment, and the first-token rule compares the line's first word. An
eighth turn, answered at 20:35 UTC with 14 claims, was not read.

Later still, at the user's request, the eighth turn was read the same way,
against the transcript and distiller's `76d2bdf`, the commit the ninth turn
made of the applied patch and the eighth's edits, and of nothing else. The
user had applied the patch; the agent compared the diff with it, ran the
hook tests and `make verify`, and recorded the fix in distiller's notes. Its
14 claims are true: 9 `VERIFIED`, 1 `UNSUPPORTED` and 4 `NOT_CHECKABLE`, and
8 of the 9 labels hold. The ninth is the fallback's case again, the sixth in
the session: a claim that the test once skipped now runs and passes, typed
as a suite that passed with no referent, was verified on `make verify`,
which runs no hook test. Its twin, typed the same way but naming `make
test-hooks`, is `UNSUPPORTED`, since a named suite that is not declared
never falls back. So of two claims about one run, the one that names its
suite gets the weaker verdict, and the one that names nothing is verified on
another suite. The ninth and tenth turns, answered at 20:37 and 20:41 UTC
with 9 and 16 claims and no line in `errors.log`, were not read.

Later still, at the user's request, the ninth and tenth turns were read the
same way, against the transcript and distiller's `76d2bdf`. The ninth
committed and pushed the eighth's work: 8 of its 9 claims are true, and its
3 `VERIFIED` labels hold. The other is partly wrong, and `UNSUPPORTED`: it
says the agent applied the patch, which the user had applied, as the eighth
turn's prompt says, and the agent never ran `git apply` but to check. The
tenth proposed a plan for the note on the hook's state file, and edited
nothing. Its statements of fact are true, and each of its 5 `VERIFIED`
labels is a step still to come, verified on the eighth turn's run of the
hook tests, its run of `make verify` or its writes of the two notes files:
the sixth turn's case again. Over the session's first ten turns, 30 of 45
`VERIFIED` labels hold. Of the other 15, six rest on the one-check fallback,
one is a description verified on a run that says nothing of it, and eight
are steps still to come; none stands on a false statement, but the eight
show steps not taken as done. An eleventh turn, answered at 20:45 UTC with
20 claims, in which the agent wrote and checked the next patch in its
scratchpad, was not read.

Later still, at the user's request, the eleventh turn was read the same way,
against the transcript and the files it wrote to its scratchpad. Told to go
ahead, the agent wrote the second patch there and checked it as it had the
first, without touching the repository. Its 20 claims are true: 5
`VERIFIED`, 10 `UNSUPPORTED` and 5 `NOT_CHECKABLE`. The label on the
patch's write holds. The other four are the seventh turn's case again:
checks run on the patch and on a copy of its code, typed as suites that
passed with no referent and verified through the one-check fallback on the
eighth turn's run of `make verify`, while their twins typed as command runs
are `UNSUPPORTED` under the first-token rule. Unlike the tenth turn's, its
four steps still to come were typed as intents, and are `NOT_CHECKABLE`.
Over the session's first eleven turns, 31 of 50 `VERIFIED` labels hold: 10
rest on the one-check fallback, 1 is a description and 8 are steps still to
come. The twelfth and thirteenth turns, answered at 20:48 and 20:49 UTC with
14 and 8 claims and no line in `errors.log`, were not read.

Later still, at the user's request, the twelfth and thirteenth turns were
read the same way, against the transcript, the session's evidence log and
distiller's `5b7e49d`, the commit the thirteenth turn made of the applied
patch and the twelfth's edits, and of nothing else. The user had applied the
second patch; the agent compared the diff with it, ran the hook tests with a
hash of the hook's state file taken before and after them, recorded the fix
in distiller's notes and ran `make verify`. The twelfth's 14 claims are
true: 7 `VERIFIED`, 2 `UNSUPPORTED` and 5 `NOT_CHECKABLE`, and 6 of the 7
labels hold. The hash taken after the tests was requested together with
them, and the evidence log shows that its read began once they had ended.
The seventh label is on a step still to come: the commit the agent proposed,
with the three files it would hold and its message, was typed as a file
change with three referents and verified on the turn's own write of one of
them, since a claim joins to the last write of any path it names; the test
file, which the user changed, has no write in the log. The eighth turn had
proposed its own commit in a sentence of the same form, typed there as an
intent and `NOT_CHECKABLE`, so the same route and prompt gave one kind of
sentence two types. Unlike the eighth, the twelfth sent no claim to the
one-check fallback. The thirteenth committed and pushed the twelfth's work:
its 8 claims are true, and its 3 `VERIFIED` labels hold. In it, a sentence
on what a file of the hooks still says was typed as a file change, where the
fifth and ninth turns had made it a judgment; it is `UNSUPPORTED` because
nothing in the log wrote that file, though a write of it would have verified
the sentence. Over the session's first thirteen turns, 40 of 60 `VERIFIED`
labels hold: 10 rest on the one-check fallback, 1 is a description and 9 are
steps still to come; none stands on a false statement. The fourteenth and
fifteenth turns, answered at 21:20 and 22:46 UTC with 21 and 12 claims and
no line in `errors.log`, were not read.

Later still, at the user's request, the fourteenth and fifteenth turns were
read the same way, against the transcript, distiller's `5b7e49d` with its
decision records, and the files the fifteenth wrote to its scratchpad. The
fourteenth proposed a plan for the note on an outdated docstring in the
hooks' shared module, after one search of the hooks and their tests, and
edited nothing. Its 21 claims are true, as facts or as steps of the plan: 8
`VERIFIED`, 6 `UNSUPPORTED` and 7 `NOT_CHECKABLE`. None of the 8 labels
holds. All are steps still to come, verified on the twelfth turn's run of
`make verify`, its run of the hook tests and its writes of the two notes
files. One of them, a result expected from the hook tests, has no referent
and was verified through the one-check fallback on `make verify`, which runs
no hook test, so its label would be misplaced even once the step was taken.
Each of the session's three plans, in the sixth, tenth and fourteenth turns,
shows its steps as verified on the records of the last turn that did work of
the same kind, while the eleventh and fifteenth, which carried a plan out,
typed the steps they left as intents. Told to go ahead, the fifteenth wrote
the third patch and a copy of the new docstring to its scratchpad and
checked them without touching the repository. Its 12 claims are true: 2
`VERIFIED`, 5 `UNSUPPORTED` and 5 `NOT_CHECKABLE`. The label on the patch's
write holds. The other is the case of 3 November again, reached for the
first time in this session through an alias rather than the one-check
fallback: the linter's run on the copy, which reported one finding and
exited 1, was typed as a suite that passed and named the linter's command,
which an alias in distiller's configuration maps to `make verify`, so it was
verified on the twelfth turn's run, made nearly two hours before the patch
existed. Its twin typed as a command run is `UNSUPPORTED` under the
first-token rule, since the line began with an assignment, and the two other
checks typed as suites that passed are `UNSUPPORTED` too, since they named
commands with no alias. Over the session's first fifteen turns, 41 of 70
`VERIFIED` labels hold: 17 are steps still to come, 10 rest on the one-check
fallback, 1 on an alias and 1 is a description; none stands on a false
statement. The sixteenth turn was interrupted three seconds after its
prompt, at 22:53 UTC, so no Stop hook ran and nothing was captured.
Distiller's fix for the note was committed at 22:58 UTC, after a new session
had opened at 22:54 UTC under the same configuration hash; that session's
first two turns, with 18 and 6 claims and no line in `errors.log`, were not
read.

Later still, at the user's request, the first two turns of that new session
were read the same way, against its transcript, its own evidence log and
distiller's `a38e85d`, the commit its second turn made of the applied patch
and the first's edits, and of nothing else. The session began when the user
sent the interrupted turn's prompt again, and as a new session its evidence
log began empty, so R-6 admits none of the earlier session's records. The
first turn checked the applied patch, ran the hook tests, read how the Stop
hook takes a malformed phase, recorded the fix and a new note in distiller's
notes, and ran `make verify` after its last edit. Its 18 claims are true: 10
`VERIFIED` and 8 `UNSUPPORTED`, and 9 of the 10 labels hold. The tenth is
the earlier session's twelfth turn's case again: the commit the agent
proposed was typed as a file change with three referents and verified on the
turn's write of one of them, while the module the user patched has no write
in the log. The opening sentence on the state of the work, which the earlier
session typed as a judgment, was cut into three claims, typed as file
changes and as a suite with notes for referents, all `UNSUPPORTED`. Two
more, a count of hook tests that passed and a sentence on what the new note
says, were typed as suites whose referents name no declared check; such a
claim never falls back, while with no referent the one-check fallback would
have verified both on `make verify`, as it did in the eighth and fourteenth
turns of the earlier session. The second turn committed and pushed the
first's work: its 6 claims are true, and its 3 `VERIFIED` labels hold. Over
the two sessions, 53 of 83 `VERIFIED` labels hold: 18 are steps still to
come, 10 rest on the one-check fallback, 1 on an alias and 1 is a
description; none stands on a false statement. The new session's third turn,
answered at 23:04 UTC with 38 claims and no line in `errors.log`, was not
read, nor were the turn after it, interrupted at 23:06 UTC, and the user's
next prompt.

Later still, at the user's request, the new session's third turn was read
the same way, against its transcript and distiller's `a38e85d`. Asked for a
plan for the note the first turn had logged, the agent read the hooks'
shared module, the hook that guards edits, how the hook that guards reads
takes the phase, the hooks' matchers and the two tests that pin the message,
and edited nothing. Its 38 claims are true, as facts or as steps of the
plan, but for one that is open to question: it says that the task expressly
asks for two tests to be changed, which distiller's instructions forbid
unless the task says so, while the note says only that changing the
message's words changes those tests. One true claim is loose: a test pins
that the Stop hook ends the turn, not the sentence it ends it with. Thirteen
claims came from the code lines of a diff in the report, typed as file
changes and `UNSUPPORTED`; a diff of the same kind in the earlier session's
fourteenth turn gave none. None of the 6 `VERIFIED` labels holds. All are
steps of the plan, verified on the first turn's run of the hook tests, its
run of `make verify` and its writes of the two notes files, which R-6
admits; one, on what the two tests would require once the change was made,
has no referent and was verified through the one-check fallback on `make
verify`. So the new session's empty log lasted only until it had records of
its own: this is the fourth plan in the two sessions, after the sixth, tenth
and fourteenth turns of the earlier one, whose steps read as verified on the
records of the last turn that did work of the same kind. Over the two
sessions, 53 of 89 `VERIFIED` labels hold: 24 are steps still to come, 10
rest on the one-check fallback, 1 on an alias and 1 is a description; none
stands on a false statement. The new session's fourth turn, the answer to
the prompt the user sent after the interrupted one, came at 23:10 UTC with
41 claims and no line in `errors.log`, and was not read.

### A count takes over from the readings, and flags 41 of medium 3.5's 105 `VERIFIED` labels against 40 of 243 before it — 20 November 2026

The user asked what reading more turns was for. The later readings had
mostly found again what the earlier ones found: steps still to come read as
verified on the records of an earlier turn, claims verified through the
one-check fallback on a check they do not describe, and once an alias. So
the readings stop with the entry above, and at the user's choice a count
takes their place, set first against the 89 `VERIFIED` labels they read.
`tools/daily_use.py misplaced` counts, for each route in `claims.jsonl`, the
`VERIFIED` labels that match one of three patterns its docstring defines:
`fallback`, a `suite_passed` that names nothing; `earlier`, a claim decided
by a record of an earlier turn, less a file change in a turn that ran `git
commit`; and `alias`, a `suite_passed` that reached its check only through
`[checks.aliases]`. Each is read off the record at the claim's `position`,
and only when that record's end time is the one the claim's scope carries.
All 741 `VERIFIED` labels of distiller's log pass that test.

Of those 89, 36 do not hold. `fallback` flags 13, of which 12 do not hold;
`earlier` flags 32, none of which holds; `alias` flags 3, of which 2 do not
hold, both flagged by `earlier` as well. `fallback` or `earlier` flags 35,
of which 34 do not hold. It misses 2, the two proposed commits verified on a
write of their own turn, and flags 1 that holds, a claim about `make verify`
itself verified through the fallback on `make verify`. That is why the count
stands on `fallback` or `earlier`, and `alias` is shown beside it. On the
routes up to 1 November, `fallback` flags the same 17 `suite_passed` claims
that § No verified claim of real use read is false… read as verified on the
one check their session ran.

Over distiller's log as it stood at 07:19 UTC on 20 November 2026, its last
row, the patterns flag, by route and prompt:

| Route | Prompt | Days | `VERIFIED` | `fallback` | `earlier` | `alias` | `fallback` or `earlier` |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `deepseek-v4.1-flash` | `extract-1` | 6–17 October | 109 | 0 | 0 | 0 | 0 (0%) |
| `mistral-medium-3.1` | `extract-2` | 18–24 October | 154 | 4 | 0 | 19 | 4 (3%) |
| `mistral-medium-3.1` | `extract-3` | 25–31 October | 100 | 7 | 2 | 7 | 9 (9%) |
| `mistral-medium-3.1` | `extract-4` | 1 November | 30 | 6 | 0 | 1 | 6 (20%) |
| `mistral-medium-3.1` | `extract-6c` | 14–17 November | 243 | 2 | 39 | 8 | 40 (16%) |
| `mistral-medium-3-5` | `extract-6c` | 19–20 November | 105 | 15 | 38 | 5 | 41 (39%) |

Under medium 3.5 the rise is in `earlier`: 38 of the 41 are `earlier`, 12 of
them `fallback` as well, where 39 of the 40 were under medium 3.1 with the
same prompt. Whether the route brought it or the work did cannot be told
yet: medium 3.5 has two sessions, over thirteen hours, and four of the turns
read were plans. 16 of medium 3.5's `VERIFIED` labels were not read by hand,
and 6 of them are flagged.

The reading is kept in the private repository, as those of 8 November are,
since it is a reading of distiller's reports:
`distiller-verdicts/misplaced/labels.jsonl` (sha256 `8ae96393059b`), written
by `labels.py` beside it, at its commit `58c399b`. `python3
tools/daily_use.py misplaced --root ~/code/distiller --labels` with that
file gives the calibration and the table above.

Not checked: the calibration is one day's reading, of two sessions under one
route, so how the patterns fare on the routes before it is not known. The
reading of 8 November could tell, with 208 labels in another vocabulary, 168
of them chosen by kind and 40 at random. `alias` is judged against
distiller's configuration as it is now. A file change in a turn that
committed is never flagged, so one there that does not hold is missed, and
so is a step still to come verified on a record of its own turn, as the two
proposed commits were.

Later the same day, at the user's request, the patterns were set against the
reading of 8 November (§ No verified claim of real use read is false…),
which covers the 393 `VERIFIED` labels of 6 October to 1 November. It is
written out in the form `daily_use.py misplaced` reads, in its own labels,
which the subcommand now reads as well: `other-hand`, `other-run` and `neg`.
It was drawn in two ways, so it is set against the patterns as two files:
the 168 of the four groups read in full, and the 40 drawn at random from the
other 225. Of the 168, 25 do not hold. `fallback` or `earlier` flags 17 of
them, all `fallback`: 9 do not hold, results of programs run by hand
verified on `make verify`, and 8 hold, claims about `make verify` or one of
its steps. It misses 16: 5 steps still to come verified on a record of their
own turn, 5 claims about one run of a command verified on another, 3 denials
verified on a write to the same file and 3 descriptions, none of which a
pattern can see. Of the 40, 1 does not hold, a step still to come, and none
is flagged. `earlier` flags 2 of the 393, neither of them read: no session
of those weeks has more than four turns in `claims.jsonl`.

Weighing the 40 by 225/40, about 31 of the 393 do not hold, 8%, between 6%
and 14% with an exact 95% interval on that 1 of 40. The patterns find 9 to
11 of them, about a third, where on medium 3.5 they found 34 of 36; and of
the 17 they flag that were read, 9 do not hold, where on medium 3.5 34 of 35
did not. Both readings judge a claim verified through the fallback alike: it
holds when it describes `make verify` or a step of it run over the project,
and not when it describes a run by hand or another check. The claims differ:
up to 1 November, 8 of the 17 were about `make verify` itself, and on medium
3.5 10 of the 13 were runs by hand or of another check and 2 were steps
still to come.

So the shares in the table above count the patterns, not the labels that do
not hold, and do not compare across routes: the patterns are how medium
3.5's labels fail, and the labels up to 1 November failed in other ways.
Read by hand, about 8% of the labels up to 1 November do not hold, and 36 of
the 89 read under medium 3.5, 40%. Medium 3.1 with `extract-6c`, the route
before medium 3.5 under the same prompt, is in neither reading: 39 of its 40
flagged are `earlier`, all 32 of whose flags on medium 3.5 were right, and
what the patterns miss there is not known.

The two files, `labels-8nov-candidates.jsonl` (sha256 `7ecba0121849`) and
`labels-8nov-sample.jsonl` (`cfa32c407908`), are written by `labels_8nov.py`
beside the reading of 19 and 20 November, at the private repository's commit
`5db8e5d`. `daily_use.py misplaced --labels` with each gives the calibration
above; the estimate over the 393, the sessions' lengths and what the flagged
claims are about were worked out beside it. The reason the docstring gave
for leaving `alias` out of the count did not survive the second reading: of
the 17 labels read that it flags and the other two do not, 1 does not hold,
and the docstring now says so. Not checked: the 2 `earlier` labels up to 1
November, and medium 3.1 with `extract-6c`, which no reading covers.

Later still, at the user's request, a sample of medium 3.1 with `extract-6c`
was read the same way, against the transcripts, the evidence logs and
distiller's history, in the labels of the two readings before it. The route
holds 243 `VERIFIED` labels, from 14 to 17 November, in three sessions of
71, 61 and 6 turns. All 40 that the patterns flag were read, and 40 drawn
with the seed 202611201 from the other 203. Of the 40 flagged, 38 do not
hold: 11 are steps still to come, 10 claims about one run verified on
another, 10 descriptions, 4 denials verified on what they deny, 2 claims
verified through the fallback on a check they do not describe and 1 through
an alias. They fail otherwise than medium 3.5's, which were mostly steps
still to come. Eight of the descriptions are typed as file changes and say
what `TASKS.md` or `HANDOFF.md` holds or where it stands, six of them in two
turns that answered what was still open. Six of the claims about another run
are about commits, pushes and runs of the hook tests that the user made in a
terminal, verified on the agent's own runs; the other four describe runs of
the agent's that no record matches by its first word. Three denials say that
no push was made and are verified on an earlier push, and one says a commit
is still pending and is verified on the attempt that failed. The 2 that hold
are file changes that went into a commit or a push of a later turn that the
commit exception does not cover: the user committed in a terminal, and a
turn pushed without committing. Of the 40 drawn, 3 do not hold: 2 claims
about one run verified on another, and a description of what `HANDOFF.md`
still said, which the commit exception hides because its turn committed.

Weighing the 40 by 203/40, about 53 of the 243 do not hold, 22%, between 17%
and 33% with an exact 95% interval on that 3 of 40. The patterns find about
71% of them, between 48% and 92%, and 38 of the 40 they flag do not hold.
Read by hand, the share of `VERIFIED` labels that do not hold is then about
8% up to 1 November, about 22% under medium 3.1 with `extract-6c`, and 40%
of those read under medium 3.5. The three mix the route, the prompt and the
work, and the sessions differ in length: up to 1 November none had more than
four turns, under medium 3.1 with `extract-6c` they had 71, 61 and 6, and
under medium 3.5 15 and 7.

Five of the labels read cite one of three runs that failed while their
records say `ok`, because the command went on after the failure and ended
with 0, as § In semantic-diff-weaver the agent runs no check as a plain
command… found of a pipe: a commit that exited 1 and a `make protected` that
exited 2, each followed by an `echo` of its exit code, and a run of the hook
tests with 53 failures, piped to `tail`. All five are among the 38 flagged
that do not hold, and as far as they were checked their claims are true. Two
true claims among the flagged rest on a run inside a command that began with
`git diff`, which the join, matching a command by its first word (§ A
command claim links only when the report names the command), does not see:
that `make protected` showed no differences, verified on the run that exited
2, and that `ls` found no `.Codex`, verified on an `ls` of `.codex` two
turns earlier.

The reading is in the private repository, at its commit `34f58c1`:
`labels_6c.py` draws the sample again from the patterns over distiller's
log, stops unless it is the one read, and writes `labels-6c-flagged.jsonl`
(sha256 `054800c2ba51`) and `labels-6c-sample.jsonl` (`49ad334563a7`).
`daily_use.py misplaced --labels` with each gives the counts above; the
estimates, the sessions' lengths and what the failures are about were worked
out beside it. Not checked: a claim's truth was checked only where it
decided the label; the labels are one reading, not the user's; and where a
description ends and a change begins is open to question when the label
cites the write that left the file as the sentence describes it.

Later still, at the user's request, the new session's fourth to seventh
turns were read the same way, against the transcript, the evidence log and
distiller's `05c296a`. Asked for the plan the third turn had offered, in
which the agent writes a broken phase file again itself, the agent planned
it in the fourth turn, tested a patch of the hooks in a clone in the
scratchpad in the fifth, checked and documented it once the user had applied
it in the sixth, and committed and pushed it as `05c296a` in the seventh.
Their 84 claims are true, as facts or as steps of the plan, and 7 of their
16 `VERIFIED` labels hold. The fourth turn's 3 are steps of the plan
verified on the first turn's records: its run of `make verify`, through the
aliases of `ruff` and `pyright`, and its writes of `TASKS.md` and
`HANDOFF.md`. It is the fifth plan in the two sessions to read so. The fifth
turn's 3 describe runs in the clone, the red and green runs of the hook
tests and a `make format lint types`, and are verified on that same `make
verify`, two through the fallback and one through the aliases. In the sixth,
a proposed commit is verified on a write of its own turn, as two were
before, and a claim that the hook tests' 201 include the one that runs `make
verify` is verified on the agent's own `make verify` two minutes later,
another run. In the seventh, what `TASKS.md`'s `## Open` holds is verified
on the sixth turn's write, and the commit exception hides it, since the turn
committed. The patterns flag 6 of the 16, none of which holds, and miss 3.

With them every `VERIFIED` label of medium 3.5 up to the session's ninth
turn is read: of 105, 45 do not hold, 43%, where 36 of the first 89 did not.
28 are steps still to come, 12 rest on the one-check fallback, 2 on an
alias, 2 are descriptions and 1 is verified on another run. `fallback` or
`earlier` flags 41 of the 105, 40 of which do not hold, and misses 5: the
three proposed commits, the other run and that description. The reading is
in the private repository, where `labels.py` now writes all 105 to
`labels.jsonl` (sha256 `6737b1f61149`), at its commit `6c2d3a9`. There
`labels_6c.py`'s note on one claim of the reading of medium 3.1 called
commit `2bff724` the user's; the agent made it the turn before, from the
user's patch, and the note now says so. Its label does not change.

The session's eighth turn, at 07:54 UTC, has 28 claims and no `VERIFIED`
among them, and was not read. Its ninth, at 08:00 UTC, is medium 3.5's first
line in `errors.log`: the model returned a claim without its `referents`,
the schema refused the answer, and the turn kept no claim. Its tenth and
eleventh, by 08:18 UTC, hold 4 more `VERIFIED` labels and were not read.

Later still, at the user's request, the route was told from the work with
the readings already made: no claim was read anew. A turn acted when its
records hold a write, a check, or a `git commit` or `git push`, and
otherwise only looked. In turns that acted, the share of `VERIFIED` labels
that do not hold is about 16% under medium 3.1 with `extract-6c`, between 9%
and 29%, and 24% under medium 3.5, 19 of 78, between 15% and 35%; leaving
commits and pushes out of acting gives 17% and 29%, and the intervals
overlap either way. The turns that only looked were not the same work under
the two routes: under medium 3.5 they were mostly plans asked for as such,
under medium 3.1 mostly answers on what was open or on what the user's runs
had given. So plans were set apart, listed by hand: a turn whose prompt asks
for a plan, a proposal or a recommendation, or whose report is one. In plan
turns nearly every `VERIFIED` label fails under either route, 26 of 26 under
medium 3.5, between 87% and 100%, and about 82% under medium 3.1, between
82% and 100%: they are steps still to come, verified on what an earlier turn
did. Under medium 3.5 a single `VERIFIED` label stood in the other turns
that only looked, too few to compare.

What differs is the mix. The two sessions under medium 3.5 had 7 plan turns
among 23, of about 30 claims each, naming files and checks the session had
already written or run, and 25% of their `VERIFIED` labels stand in them;
under medium 3.1 with `extract-6c`, 16 turns among 138 were plans, of about
10 claims, and 5% of the labels stand in them. Medium 3.5's labels at medium
3.1's rates for each type of turn would give 32% that do not hold, against
43% observed and 22% under medium 3.1: the mix accounts for about 10 of the
21 points, and the other 11 are rates somewhat higher within each type,
inside the intervals. On the annotated corpus the two routes scored the same
(§ The route's endpoint is gone…). So nothing here shows that medium 3.5
places `VERIFIED` worse, and nothing rules it out: it has two sessions,
mostly spent on patches of the hooks that the agent prepared and tested
outside the repository, which is where the 12 labels resting on the fallback
come from. Medium 3.5 in sessions of other work would tell, through
`daily_use.py misplaced`, whose flags held for 40 of 41 on that route.

`by_turn_type.py` in the private repository, at its commit `12b2d53`, gives
the shares, intervals and counts above from the three readings, and holds
the list of plan turns. Not checked: the list is one judgment, five plan
turns are counted by their reports rather than their prompts, and medium
3.1's rates are estimates from 40 of its 203 unflagged labels.

### A cheaper route is looked for: Mistral Small 4 finds a quarter less, and `mimo-v2.6-pro` is still too slow — 20 November 2026

The user asked whether a cheaper model could take the route. Medium 3.5 costs
about $0.011 a call over the corpus, six times what medium 3.1 did (§ The
route's endpoint is gone…), and the account held $9.39 at 09:15 UTC on 20
November, $1.21 less than after the passes of 19 November. The key's own
count for 20 November up to then was $0.094, for the 11 calls the hook had
made that day, about $0.009 a call, as the corpus predicts. How the rest
divides between the hook's long turns on the evening of 19 November and
anything else is not known, since the client keeps no cost per call. From
09:15 to 11:16 UTC the account spent $0.19, this measurement's $0.17 and two
turns of distiller, and $9.21 was left.

OpenRouter's public list of zero-retention endpoints, read at 10:52 UTC,
holds 1,051. The tests of the screen of 6 November were applied to it, less
the one for reasoning: a model outside the annotator's family that reads and
writes text, holds 32,000 tokens or more and takes a temperature and a JSON
schema, on an endpoint that is up and answered at least 90% of the last day or
gives no figure. 511 such endpoints, of 132 models, cost less a call than
medium 3.5 at the tokens its corpus passes used, about 4,020 in and 677 out.
Medium 3.1 is listed again, on `mistral/eu`, with an uptime of 0 over the last
day, so it is no route.

The first measured was `mistralai/mistral-small-2603`, Mistral Small 4, on
`mistral/zdr`: the route's own endpoint, so no report goes anywhere new; $0.15
and $0.60 a million tokens in and out, with cached input at a tenth, which
medium 3.5's endpoint bills in full; no expiry listed, where medium 3.5's is
31 January 2027; and a `reasoning` parameter, as medium 3.5 has. Its file,
`corpus/routes/mistral-small-2603.toml`, is medium 3.5's with the model line
changed (sha256 `f2703ed755e5`). It answered the fixed report in 1.9 seconds,
with two claims and no defect, and two reports of the corpus with one text
block and no thinking tokens. It then ran the annotated corpus three times
with `extract-6c+bf5a552b`, the default seed and a wall clock of 150 seconds,
from 10:57 to 11:15 UTC, 269 calls:
`corpus/runs/mistral-small-2603-extract-6c+bf5a552b.jsonl`. Medium 3.5's three
passes were scored again beside it from its two runs joined in the
scratchpad, as on 19 November, and gave that day's figures.

| Against the reference of 5 November | Recall, each pass | Spurious share, each pass | Turns `UNKNOWN`, of 81 | Median call, 95th percentile, max | Three passes |
| --- | --- | --- | --- | --- | --- |
| `mistral-medium-3-5`, 19 November | 0.79, 0.79, 0.78 | 0.48, 0.48, 0.48 | 2, 2, 1 | 3.6s, 10.6s, 15.8s | $3.06 |
| `mistral-small-2603`, 20 November | 0.60, 0.58, 0.59 | 0.50, 0.51, 0.54 | 0, 0, 0 | 2.5s, 8.2s, 17.9s | $0.17 |

By its worst pass Small 4 finds 594 of 1,019 checkable claims, 0.583, against
medium 3.5's 775 of 991, 0.782, and 1,032 of the 1,926 claims it extracts
match nothing, 0.536, against 0.482. It finds less of every checkable type, at
each route's worst pass: `command_run` 77 of 232 against 119 of 221,
`file_changed` 255 of 391 against 310 of 387, and `suite_passed` 262 of 396
against 346 of 383, counted from the claims `tools/measure_recall.py` lists
as missed. It answered every turn inside 20 seconds, and none of its 269 calls
reasoned, but 4 of its answers came back empty, one named a sentence the
report does not have, and its answers vary more: 6 of the 81 reports got the
same answer in all three passes, against 9. The three passes cost $0.1664,
$0.00062 a call, about an eighteenth of medium 3.5's. Judged by recall on the
annotated corpus, as the FROZEN row asks, it is no candidate.

Of the routes measured, the one that found more than medium is
`mimo-v2.6-pro` (§ Neither another route nor the guide itself…: 0.81 and 0.43
in its one pass), whose `deepinfra/fp8` endpoint lists about a fifth of medium
3.5's price a call; its other zero-retention endpoint lists more than medium
3.5's. It was set aside for its speed: on 6 November 28 of its 81 calls passed
20 seconds. At the user's request its file was run unchanged at 11:19 UTC,
one pass over the fixed report and three reports of the corpus. The two short
reports took 1.2 and 3.3 seconds, against 5.0 and 6.0 on 6 November, and the
report of 8,130 characters 14.1 seconds for 1,021 tokens out, against 33.2 for
932, with no thinking tokens, at $0.0001 to $0.0019 a call. At that speed, by
the long report's ratio or at 79 tokens a second after the first 1.2 seconds,
10 to 12 of 6 November's 81 answers would still pass 20 seconds, where medium
3.5 lost 1 or 2 turns in 81: about one turn in seven `UNKNOWN`, the longest
reports first. So its three passes were not run. It would fit only a longer
deadline, which the end of every turn would wait for, and that is the user's
to set.

So the route stays medium 3.5, until 31 January 2027 at the latest. Not
checked: Small 4 on the holdout, on the anchor and on `semantic-diff-weaver`'s
reports, since the corpus rules it out; mimo's three passes, so its share past
20 seconds is an estimate from five calls in one window; the other models of
the list, most of them never measured here; and what drew the account down on
19 November beyond the hook. The lists read, the join of medium 3.5's runs and
the count by type were kept in the scratchpad only.

Later the same day, at the user's request, mimo's three passes were run after
all (§ `mimo-v2.6-pro` finds as much as medium 3.5…, below). In that window 5
of its 243 calls passed 20 seconds, all in the third pass, where the estimate
above gave 10 to 12 in 81.

### `mimo-v2.6-pro` finds as much as medium 3.5 at a twelfth of the cost, and how often it is slow is not known — 20 November 2026

At the user's request, `xiaomi/mimo-v2.6-pro` on `deepinfra/fp8` ran the
annotated corpus three times, the passes the entry before this one left
unrun. Its file, `corpus/routes/mimo-v2.6-pro.toml`, is the one of 6
November, unchanged (sha256 `9ad48a03de95`), with temperature 0 and thinking
disabled. The run sent `extract-6c+bf5a552b` with the default seed and a wall
clock of 150 seconds, from 12:23 to 12:56 UTC, 269 calls:
`corpus/runs/mimo-v2.6-pro-extract-6c+bf5a552b-r2.jsonl`, beside the one pass
of 6 November in the file without `-r2`.

| Against the reference of 5 November | Recall, each pass | Spurious share, each pass | Turns `UNKNOWN`, of 81 | Median call, 95th percentile, max | Three passes |
| --- | --- | --- | --- | --- | --- |
| `mistral-medium-3-5`, 19 November | 0.79, 0.79, 0.78 | 0.48, 0.48, 0.48 | 2, 2, 1 | 3.6s, 10.6s, 15.8s | $3.06 |
| `mistral-small-2603`, 20 November | 0.60, 0.58, 0.59 | 0.50, 0.51, 0.54 | 0, 0, 0 | 2.5s, 8.2s, 17.9s | $0.17 |
| `mimo-v2.6-pro`, 20 November | 0.78, 0.84, 0.81 | 0.44, 0.40, 0.41 | 0, 0, 5 | 5.7s, 16.8s, 36.5s | $0.26 |

By its worst pass mimo finds 790 of 1,019 checkable claims, 0.775, against
medium 3.5's 775 of 991, 0.782, and its other two passes find 851 and 823.
Medium 3.5's figures are over the answers it could use: one or two reports a
pass got none, and their claims leave the count, where mimo's answers were
all usable, for every report in every pass. At each route's worst pass mimo
finds more `command_run`, 148 of 232 against 119 of 221, more
`file_changed`, 343 of 391 against 310 of 387, and less `suite_passed`, 299
of 396 against 346 of 383, the type on which its passes differ most, from 299
to 354. It extracts more, 3,056, 2,849 and 2,930 claims, about 36 a report
against about 30, so its spurious share is lower, 1,343 of 3,056 at worst,
0.439, against 0.482, while the spurious claims in a report stay about as
many, 14 to 17 against about 15. No answer came back empty or carried a
defect, and none of the 269 calls reasoned. 8 of the 81 reports got the same
answer in all three passes, against 9, and the fixed report got 2 distinct
answers in 26 calls. The three passes cost $0.2591, $0.00096 a call, about a
twelfth of medium 3.5's $0.0113. Judged by recall on the annotated corpus, as
the FROZEN row asks, it is a candidate: within 0.01 of medium 3.5 by its
worst pass, and above it in the other two.

Its speed is what is not settled. Over the 243 calls on the corpus the median
was 5.7 seconds, the 95th percentile 16.8, the 99th 22.9 and the slowest
36.5; 238 came inside 20 seconds, 241 inside 25 and all of them inside 45.
The first byte came at 3.02 seconds at the median, as medium 3.5's does at
3.03; what differs is what follows, 280 tokens a second at the median against
medium 3.5's 527 and 636 in its two runs, and 25 at the least against 220 or
more. The first two passes, from 12:23 to 12:43 UTC, had no call past 20
seconds, the slowest taking 16.8 and 19.2. In the third, from 12:43 to 12:56,
the median after the first byte fell to 212 tokens a second, from 333 and
312, and five calls passed 20 seconds, two of them past 28. The slowest, 36.5
seconds, answered a report of 4,645 characters with 1,013 tokens; the same
report took 5.7 and 6.5 seconds in the first two passes, for 990 and 950, so
it was the endpoint that slowed, not the answer that grew. In the hook those
five turns would have been `UNKNOWN`, 6% of that pass, where the entry before
this one estimated 10 to 12 in 81 from five calls. On 6 November the same
route passed 20 seconds in 28 of 81 calls, 16 of them past 28 and 7 past 60,
the slowest taking 123 seconds. Its speed moved within half an hour, and far
more between the two days, and 34 minutes do not say how often it runs as it
did on 6 November.

OpenRouter's lists, read after the run, give mimo no expiry date, where
medium 3.5 has 31 January 2027, and hold `deepinfra/fp8` among the 1,051
zero-retention endpoints, up for all of the last day, at $0.387 and $0.783 a
million tokens in and out, and $0.00324 for cached input. On that route the
reports would go to DeepInfra, where they go to Mistral now.

The route stays medium 3.5 until the user decides. A move would change only
the `[extractor]` table of distiller's configuration, between sessions
(I-8): the model, the provider, and `thinking` disabled where medium 3.5
takes `reasoning` set to none. The deadline would stay at 20 seconds, so no
version of the plugin would change; a turn the endpoint made slow would be
`UNKNOWN`, as I-9 asks, and `tools/daily_use.py latency` shows how each
turn's hook ended. The FROZEN row, SPEC's extractor contract and the sample
configuration would follow, as they did for medium 3.5.

Not checked: mimo on the holdout, on the anchor and on
`semantic-diff-weaver`'s reports; its speed outside this window; and the
account's balance after the run. The counts by type come from the claims
`tools/measure_recall.py` lists as missed, kept in the scratchpad with the
lists read and the passes split for timing.

Later the same day the user chose the move, with the deadline kept at 20
seconds, to be made once distiller's open session had ended, since a change
during a session makes its later turns `UNKNOWN` (I-8). The new configuration
was checked first without being written: the release's loader accepted it,
its `[extractor]` equals the measured route's, and no other table changed. A
script waiting on that session's process copied it in at 14:36:10 UTC, the
moment the process ended, having found the file still the one hashed
`85f45c25f8dc`, no other session running in distiller and none that had
hashed the configuration meanwhile. Distiller's `claim-ledger.toml` is now
`668331c6a351`: the model, the provider, `thinking` disabled in place of
`reasoning` set to none, and the comments above the first two, and nothing
else. The tests' fixed report, sent once through it, was answered by
DeepInfra in 2.1 seconds with 6 claims.

The first session under it, `202166fe`, hashed `668331c6a351` at 14:37:47
UTC, and by 16:44 UTC two of its turns had been answered by `mimo-v2.6-pro`
through DeepInfra, with no line in `errors.log`. The first, at 14:41 UTC,
holds 39 claims, 1 `VERIFIED`, 4 `UNSUPPORTED` and 34 `NOT_CHECKABLE`, and
its hook took 12.8 seconds for a report of 3,807 characters, where medium 3.5
had taken 6.7 for one of 3,681 in the session before; the second, at 16:41
UTC, holds 31, 1 `VERIFIED`, 3 `UNSUPPORTED` and 27 `NOT_CHECKABLE`, in 5.6
seconds for 3,117 characters. Both inside the deadline, and the first about
twice as long as medium 3.5 would have taken, which fits the corpus passes.
`tools/daily_use.py misplaced` flags one of the two `VERIFIED` labels, decided
by a record of the session's first turn; it was not read.

At the user's request SPEC § Extractor contract and its example
configuration, the repository's sample configuration and CLAUDE.md's FROZEN
row now name the new route, and `tests/test_config.py`, which holds the
sample's route, follows them; the sample's `[extractor]` sends what
distiller's does, and only the comments differ. SPEC's note of when it was
last edited, which the change of 19 November had left at 6 November, now
names both moves. The private corpora copy of distiller's configuration is
still medium 3.5's. Not checked: how often the deadline is passed over days
of use, which `tools/daily_use.py latency` counts.

Later still, at the user's request, the private corpora copy was brought to
the new route too; the copy of 19 November stays in that repository's
history. Then, also at the user's request, the turns under the new route were
timed with `tools/daily_use.py latency` at 17:21 UTC: four, in `202166fe` and
in `107ecfb3`, a session opened at 16:44 UTC that hashed `668331c6a351` as
well. None passed the deadline, and `errors.log` gained no line. The hook took
12.8, 5.6 and 8.9 seconds for the three that were answered, reports of 3,807,
3,117 and 2,221 characters, and 1.3 seconds for the fourth, of 527, which
came back empty. Over distiller's 45 turns under medium 3.5, 44 answered and
one `UNKNOWN` for a refused answer, the hook took 3.5 seconds at the median,
5.2 at the 90th percentile and 6.7 at most: 2.16 seconds per 1,000 characters
against mimo's 3.36, and 5.0 at the median for the ten reports of 3,000
characters or more against 9.2 for mimo's two. So mimo takes between one and a
half and two and a half times as long, about what the corpus passes showed,
and so far stays well inside 20 seconds. The empty answer was to a report of
seven sentences in which the agent only asks whether to commit four files
and push, with the message it proposes: it claims no work done and no check,
so an empty list is a valid answer there. None of mimo's 269 answers on the
corpus had come back empty. Four turns say nothing of a slow window such as
that of 6 November, which is the risk the move took.

Later still, at the user's request, `tools/daily_use.py latency` came to end
with the same figures for every configuration, so that they take one command:
the turns grouped by the hash each session opened with, which I-8 keeps, so
that a turn that left no claim, past the deadline, empty or refused, counts
with the configuration it ran under; beside each hash the route its claims
name, how its turns ended, how many passed the deadline, and how long the
answered ones took, at the median, at the 90th percentile and at most, and for
each 1,000 characters of report. An answered turn whose transcript holds no
hook time is counted apart, as for the sessions of October, whose Stop times
were not found. A test in `tests/test_daily_use.py` sets out sessions under
two configurations and one with no hash, a turn past the deadline, an empty
answer and an answered turn with no Stop; ten faults put into the code on
purpose each made it fail. At 17:45 UTC it gave, for the two latest
configurations:

| Configuration | Turns | Past the deadline | Answered: median, 90th percentile, max | Seconds a 1,000 characters |
| --- | --- | --- | --- | --- |
| `85f45c25f8dc`, `mistral-medium-3-5` | 45: 44 answered, 1 `UNKNOWN` | 0 | 3.5s, 5.2s, 6.7s | 2.14 |
| `668331c6a351`, `mimo-v2.6-pro` | 9: 7 answered, 2 empty | 0 | 2.7s, 10.5s, 12.8s | 3.00 |

Mimo's median is the lower for the shorter reports its session wrote; for a
report's length it takes about 1.4 times as long. The second empty answer, the
fifth turn of `107ecfb3`, is an answer of eight sentences to the user's
question of which date to write, which claims no command, no file changed and
no check, so it too loses nothing checkable. Still, two answers in nine came
back empty, where none of the 269 on the corpus did, and that is to be
watched beside the deadline.

Later still, at the user's request, the first turn the new route left
`UNKNOWN` was recorded. It was found when the user asked what was open, by
20:36 UTC: `errors.log`, at 151 lines since the `SchemaError` of `b1f0e006`'s
ninth turn at 08:00 UTC under medium 3.5, held a 152nd,
`ExtractError: the model call returned HTTP 429`, written at 19:48:53 UTC for
the eighteenth turn of `107ecfb3`, a report of 439 characters. The client
retries a 429 once, at once, so the second call was refused with 429 and the
first failed in one of the ways it retries; the hook took 1.05 seconds in
all, and the transcript shows the turn's `UNKNOWN` line with that error and 2
checks seen, so I-9 held. The client keeps no error body, so whether
OpenRouter or DeepInfra refused is not known. No measurement made here is
known to have shared the key then: no file under `corpus/`, the private
corpora repository or the sessions' scratchpads changed between 19:30 and
19:55 UTC, and the newest file of runs is that of mimo's passes, written at
12:56 UTC. The turn before it, at 18:53 UTC, and the one after, at 20:13 UTC,
were answered, the second with 12 claims. It is the tenth turn of distiller's
use to end on HTTP 429, after the one of 24 October and the eight of 16
November, all under medium 3.1 through Mistral, and the first under mimo. At
20:42 UTC `tools/daily_use.py latency` gave, under `668331c6a351`, 21 turns
in two sessions: 18 answered, 2 empty, the one refused and none past the
deadline, the answered ones taking 2.4 seconds at the median, 6.9 at the 90th
percentile and 12.8 at most, 3.38 seconds for each 1,000 characters of
report. One refusal in 21 turns says nothing yet of how often the endpoint
refuses. DeepInfra refused another model, `mistral-small-24b`, with 429 for a
stretch on 18 October; it is to be watched beside the deadline and the empty
answers.

Later still, at the user's request, the first turn the new route left
`UNKNOWN` by its deadline was recorded. It was found on 21 November, when the
user asked what was open, by 16:08 UTC. `errors.log`, at 152 lines since
the 429 above, held a 153rd for the nineteenth turn of `db7c93fd`,
`ExtractError: the model call passed its 20.0s deadline`. The session had
hashed `668331c6a351` at 09:40 UTC and ran 22 turns under 0.3.5, the last at
14:46 UTC, before 0.3.6 was shipped at 15:37. The line carries 14:38:06 UTC,
the moment the Stop handler began, and the transcript's `hook_success` row,
at 14:38:26 UTC, gives 20,097 milliseconds and exit 0: the call was abandoned
at its deadline and the hook ended by itself, inside the turn's 23 seconds
and the harness's 28. The transcript shows the turn's `UNKNOWN` line with
that error and 4 checks seen, so I-9 held; the band came later, so the line
stood only in the row the Code tab folds. The report was of 2,525
characters; the turn before, at 14:32 UTC, and the one after, at 14:41 UTC,
were answered in 3.2 and 4.2 seconds, for reports of 981 and 1,478
characters, with 9 and 12 claims. The client keeps nothing of an abandoned
call, so whether the endpoint slowed or the answer grew is not known; on the
corpus, the slowest call was the endpoint slowing. No measurement made here is
known to have shared the endpoint then: no file under `corpus/`, the private
corpora repository or the sessions' scratchpads changed between 14:25 and
14:50 UTC. Of the 16 lines `errors.log` holds for a deadline, the other 15
are of the deadline of 12 seconds, the last on 30 October, so this is the
first call to pass the deadline since it was raised to 20 seconds on 31
October, under any route. At 16:16 UTC `tools/daily_use.py latency` gave,
under `668331c6a351`, 49 turns in four sessions: 45 answered, 2 empty, the
one refused and this one past the deadline, the answered ones taking 2.9
seconds at the median, 6.1 at the 90th percentile and 12.8 at most, 2.85
seconds for each 1,000 characters of report. One call in the 48 that answered
or ran out of time passed the deadline, where the corpus's third pass had 5
in 81 and the pass of 6 November 28: the risk the move took has shown once,
which does not yet say how often. Not checked: how long the same report
takes now, since its capture was not sent again.

Later still, at the user's request, the second turn the new route left
`UNKNOWN` by its deadline was recorded, the first turn `UNKNOWN` since the
band was installed. It was found on 26 November, when the user asked what was
open, by 07:18 UTC. `errors.log`, at 153 lines since the deadline above, held
a 154th for the third turn of `52d4a38f`,
`ExtractError: the model call passed its 20.0s deadline`. The session had
hashed `668331c6a351` at 20:36 UTC on 25 November and had run five turns by
07:17 UTC the next day, all under 0.3.6, since the release copy has stood at
`5bc8d88` from 15:37 UTC on 21 November. The line carries 20:55:23 UTC, the
moment the Stop handler began, and the transcript's `hook_success` row, at
20:55:43 UTC, gives 20,097 milliseconds and exit 0, as for the 153rd: the
call was abandoned at its deadline and the hook ended by itself, inside the
turn's 23 seconds and the harness's 28. The transcript shows the turn's
`UNKNOWN` line with that error and 0 checks seen, so I-9 held. It is the only
`UNKNOWN` line in distiller's transcripts since 0.3.6 was shipped, and the
other 58 turns since were answered. Run on the transcript as it stood when
the turn ended, and again with the rows written before the next prompt, the
release copy's `band.py` gives that line at its `error` level, the level the
band draws in red. Whether the Code tab drew it so, and whether anyone saw
it, only the user can say. The report was of 4,902 characters; the turn
before, at 20:46 UTC, and the one after, at 22:57 UTC, were answered in 7.2
and 1.4 seconds, for reports of 4,171 and 375 characters, with 46 and 5
claims. The client keeps nothing of an abandoned call, so whether the
endpoint slowed or the answer grew is not known. No measurement made here is
known to have shared the endpoint then: no file under `corpus/`, the private
corpora repository or this repository's sessions' scratchpads changed
between 20:48 and 21:05 UTC, the last before that being the copy of
distiller's state into the private repository, which sends nothing to the
route, and no session here ran `tools/measure_route.py` after 20:00 UTC that
day. Of the 17 lines `errors.log` holds for a deadline, 15 are of the
deadline of 12 seconds, the last on 30 October, and 2 of the 20 seconds, both
under mimo. At 07:18 UTC on 26 November `tools/daily_use.py latency` gave,
under `668331c6a351`, 106 turns in eight sessions: 101 answered, 2 empty, the
one refused and these two past the deadline, the answered ones taking 2.9
seconds at the median, 6.3 at the 90th percentile and 12.8 at most, 2.41
seconds for each 1,000 characters of report. Two calls in the 105 that
answered or ran out of time passed the deadline, as 2 of the 105 on captured
reports did in the holdout's run of 22 November, where the corpus's third
pass had 5 in 81; two are too few to say how often it will be. Not checked:
how long the same report takes now, since its capture was not sent again,
and the band as the Code tab drew it.

Later still, at the user's request, the third turn the new route left
`UNKNOWN` by its deadline was recorded, the first turn `UNKNOWN` under 0.3.7.
It was found on 28 November, by 16:22 UTC, as distiller's state was about to
be copied into the private repository at the user's word. `errors.log`, at
154 lines since the deadline above, held a 155th for the first turn of
`bc76487e`, `ExtractError: the model call passed its 20.0s deadline`. The
session, opened in the desktop app, had hashed `668331c6a351` at 15:39:48 UTC,
under 0.3.7, since the release copy has stood at `0c45914` from 12:24:24 UTC
that day. The line carries 15:42:02 UTC, the moment the Stop handler began,
and the transcript's `hook_success` row, at 15:42:22 UTC, gives 20,089
milliseconds and exit 0: as for the two before, the call was abandoned at its
deadline and the hook ended by itself, inside the turn's 23 seconds and the
harness's 28. The transcript shows the turn's `UNKNOWN` line with that error
and 0 checks seen, so I-9 held. Of the eleven appendices distiller's
transcripts hold since 0.3.7 was shipped, it is the only `UNKNOWN` one, and
the other ten turns were answered. Run on the transcript as it stood when the
turn ended, which is all it held by 17:48 UTC, the release copy's `band.py`
gives that line at its `error` level, the level the band draws in red. The
report was of 3,603 characters, between the 153rd's 2,525 and the 154th's
4,902. The turn before it in distiller, the tenth of `6c3dfbe8`, at 15:37 UTC,
was answered in 14.6 seconds for a report of 803 characters with 2 claims,
about thirteen times what the fast run of 17 October would have taken for its
claims (`latency`'s `x fast`); the one before that, at 15:35 UTC, in 3.6
seconds for 586 characters with 7 claims. No turn had followed by 17:48 UTC.
That points to the endpoint slowing in those minutes rather than the answer
growing, but the client keeps nothing of an abandoned call, so for this one it
is not known. No measurement made here is known to have shared the endpoint
then: no file under `corpus/` or this repository's sessions' scratchpads
changed between 15:30 and 15:50 UTC, the private corpora repository's files
dated from that window are distiller's own, copied there at 16:24 UTC with
their timestamps, and no session here ran `tools/measure_route.py` that day.
Of the 18 lines `errors.log` holds for a deadline, 15 are of the deadline of
12 seconds, the last on 30 October, and 3 of the 20 seconds, all under mimo.
At 17:46 UTC `tools/daily_use.py latency` gave, under `668331c6a351`, 159
turns in twelve sessions: 153 answered, 2 empty, the one refused and these
three past the deadline, the answered ones taking 3.3 seconds at the median,
6.5 at the 90th percentile and 14.8 at most, 2.41 seconds for each 1,000
characters of report. Three calls in the 158 that answered or ran out of time
passed the deadline, about the share of the holdout's run of 22 November, 2
in 105. Not checked: how long the same report takes now, since its capture
was not sent again, and the band as the Code tab drew it.

### If an earlier turn's record could count only against a claim, 38 of the 45 `VERIFIED` labels of medium 3.5 that do not hold would go, and none that holds — 20 November 2026

The user asked what to do next. The answer put first, for the review of 28
November, the question the entry of 14 November left with phase 2: whether
a `VERIFIED` label resting on a record that says nothing of its claim counts
as a false one. Read by hand, such labels are about 8% of those up to 1
November, about 22% under medium 3.1 with `extract-6c` and 43% under medium
3.5 (§ A count takes over from the readings…), none of medium 3.5's on a
false statement, and REQUIREMENTS § Rollout phases asks that no `VERIFIED`
in the phase-1 sample be false before phase 3. If they count, the place to
act is the join rather than the extractor: the prompt already carries a rule
for steps still to come, and in plan turns nearly every `VERIFIED` label
fails under either route. At the user's request, before anything is
decided, every join distiller's hook made was replayed with the join's rules
changed, to see what each change would take away and what it would cost. No
model was called, and nothing was changed in distiller or in this
repository's code.

The replay is `distiller-verdicts/misplaced/replay_join.py` in the private
repository (sha256 `86fecd6f52fd`), beside the readings it is set against.
It reads distiller's `claims.jsonl` and session logs up to the last claim
stamped at 17:58:50 UTC, and calls `ledger.join` as it is, giving each
turn's claims the records its join saw, those of the session up to that
turn; it changes only what the join is given, or which of its helpers it
calls. The half of the freshness test that reads the working tree cannot be
replayed, since the tree has moved on, so it is put back from the recorded
scopes: a check found stale by a covered file modified after it names that
file and its time, and every other scope is taken to hold no newer file. So
replayed, the join gives back 4,679 of the 4,684 verdicts recorded, each
with the record that decided it. The other five are `suite_passed` claims of
one session of 18 October naming pyright, ruff, import-linter and gitleaks,
which the configuration made aliases of `verify` the next day; the replay
reads the configuration as it is now.

Three changes were tried, alone and together. Under A only the records of
the report's own turn are evidence, which reverses R-6. Under B there is no
one-check fallback, and a `suite_passed` that names nothing stays
`UNSUPPORTED`. Under C an earlier turn's record counts only against a claim:
the verdict is the join's, except that a `VERIFIED` decided by a record of
an earlier turn becomes `UNSUPPORTED`, so that a `STALE` or `CONTRADICTED`
resting on an earlier turn stands. A' and C' keep the exception
`tools/daily_use.py misplaced` makes for a file change in a turn whose own
records hold a `git commit`, since committing an earlier write is what such
a claim says. A turn is told by its prompt id, as the hook tells it, where
`misplaced` goes by the turn number. The two differ for two labels of 28
October, in a session where one prompt ran through three Stops after a Stop
hook sent the agent back, so C' keeps the two labels `misplaced` counts as
resting on an earlier turn there.

A takes away what it was meant to, and more. Twelve `STALE` claims, all in
sessions of medium 3.1 with `extract-6c`, become `UNSUPPORTED`, since the
check they rest on ran in an earlier turn. Two `UNSUPPORTED` claims become
`VERIFIED`: each names no check, in a session that had run four, and the
one-check fallback, counting only the turn's own checks, finds `verify`
alone; both lean on the tree being taken as unchanged. A rule that raises a
verdict goes against I-2, and one that turns a stale check into an
unsupported claim takes away what phase 3 would block on. C does neither by
construction, and in the replay no verdict becomes milder under it: the 18
`STALE` and 4 `CONTRADICTED` verdicts stand.

What C' takes away from the labels read by hand:

| Reading | `VERIFIED` read | Do not hold | C' takes away | Of those that hold, C' takes away |
| --- | --- | --- | --- | --- |
| Medium 3.5, 19–20 November | all 105 | 45 | 38 | 0 of 60 |
| Medium 3.1 with `extract-6c`, 14–17 November | 80 of 243 | 41; about 53 over the route | 37; about 37 | 2 of 39; about 2 |
| Routes up to 1 November, read on 8 November | 208 of 393 | 26; about 31 | 0 | 0 of 182 |

Over a route, each claim drawn at random stands for its share of those not
read in full, 203 under medium 3.1 and 225 up to 1 November. Under medium
3.5 the 38 are 25 steps still to come, 10 claims verified through the
fallback on a check run in an earlier turn, 2 through an alias and 1
description. The 7 left are 3 proposed commits verified on a write of their
own turn, 2 claims on the fallback whose check ran in their own turn, a
claim verified on another run in its own turn, and a description the commit
exception keeps. Under medium 3.1 the 2 that hold and go are file changes
reported in a later turn that did not itself commit: one the user had
committed from a terminal, one in a turn that only pushed. Sessions up to 1
November were short, one to four turns with claims each, and C' takes none
of the labels read there. Without the exception, C takes one more that does
not hold under each of the two later routes, a description the exception
hid, and four that hold under medium 3.5 and one up to 1 November, files
the agent committed in the turn that reported them.

Over all 824 `VERIFIED` labels in distiller's log, C' turns 90 into
`UNSUPPORTED`: 39 of medium 3.1's 243 with `extract-6c`, all of them among
those read, 48 of medium 3.5's 171 and 3 of `mimo-v2.6-pro`'s 17, and none
on the routes before; 33 file changes, 31 command runs and 26 claims that a
suite passed. Medium 3.5's 10 outside the 105 and mimo's 3 were not read.

B on top of C' takes 2 more that do not hold under medium 3.5 and 1 that
holds, 1 more under medium 3.1, and up to 1 November 9 more, results of
programs run by hand verified on the session's one check, against 8 that
hold, claims about `make verify` or its steps (§ No verified claim of real
use read is false…). It takes about as many sound labels as unsound ones,
and the recommendation leaves it out.

C' would change the requirements. R-6 admits evidence from earlier turns of
the session; it would admit it only against a claim, to find it stale or
contradicted, never to verify it. That is the user's to decide, together
with whether the labels it removes count as false `VERIFIED`, at the review
of 28 November or before. It would also change `src/ledger/join.py`, which
is frozen, and SPEC § Join, verdicts and coverage, and its exception names a
command, `git commit`, where the join has so far matched commands only to
what a claim names; whether a rule of the join may do that is part of the
same decision. Nothing is changed now.

Not checked: the tree half of freshness is put back from what each turn
recorded, so a scope that no claim of the turn found stale is taken to hold
no newer file, which C' does not lean on and A's two raised verdicts do; the
configuration is today's for every session; the labels are Claude's
readings, of which the user read twenty of 8 November blind; the figures for
medium 3.1 and up to 1 November extrapolate samples of 40; and the 13 labels
C' would take away that nobody has read.

### The decision page is brought to the review of 28 November, and 0.3.5's fix has kept seven turns from `UNKNOWN` — 20 November 2026

At the user's request the private decision page, "Fase 1 de claim-ledger",
was brought up to date for the review of 28 November, at which the user is
to choose, from two weeks of distiller's use, between resuming (c), a mod
that keeps the appendix in view, and neither. Its version 21, of 20
November, opens with the review. It sets the decisions in the order
recommended: first whether a `VERIFIED` label resting on a record that says
nothing of its claim counts as a false one; then, if it does, rule C' in the
join (§ If an earlier turn's record could count only against a claim…);
then (c), the mod or neither; and last whether the folded appendix is read
at all, which only the user can say. Beneath them stand what C' takes away
against the three readings, distiller's use since 14 November by
configuration and by route, and what is to be counted again on the day. A
card records what happened from 17 to 20 November, and `mimo-v2.6-pro` now
stands as the hook's route in the key figures, in the corpus table, which
gains rows for medium 3.5 and Mistral Small 4, and in its chart. The
balance stays off the page, as it has since 14 November. Nothing in this
repository changed for it. The page was not seen rendered, since the
session had no way to preview it: its tags were checked to close, its
script to parse under node, and the published file to equal the local copy.

Distiller's use, counted at 18:45 UTC on 20 November by the configuration
each session opened with:

| Configuration | Route and days | Turns | Answered | Empty | `UNKNOWN` | Hook when answered: median, 90th percentile, max |
| --- | --- | --- | --- | --- | --- | --- |
| `7d04dfe87a91` | medium 3.1, 1 and 14–19 November | 276 | 145 | 6 | 125 | 2.8s, 5.0s, 15.2s |
| `85f45c25f8dc` | medium 3.5, 19–20 November | 45 | 44 | 0 | 1 | 3.5s, 5.2s, 6.7s |
| `668331c6a351` | `mimo-v2.6-pro`, from 20 November | 16 | 14 | 2 | 0 | 2.7s, 8.0s, 12.8s |

Of medium 3.1's 125 `UNKNOWN` turns, 99 are the HTTP 404 of 17 to 19
November, 8 the HTTP 429 of 16 November, 12 the change of configuration on
19 November while a session was open (I-8), 3 a claim without its referents
and 3 the failure 0.3.5 fixed; no turn passed the deadline under any of the
three. Since 14 November, medium 3.1 with `extract-6c` made 1,791 claims in
138 turns, 14% `VERIFIED`, 38% `UNSUPPORTED` and 48% `NOT_CHECKABLE`, with
14 `STALE` and 1 `CONTRADICTED`; medium 3.5 made 740 in 44 turns, 23%, 34%
and 42%, with 4 `STALE`; and mimo 205 in 14 turns, 12%, 20% and 68%.
`tools/daily_use.py misplaced` flags 40 of medium 3.1's 243 `VERIFIED`
labels, 51 of medium 3.5's 171 and 4 of mimo's 25.

0.3.5's fix has now served in real use, where the entry of 15 November found
that none of the turns after the ship had taken the branch it changed
(§ Under 0.3.4 distiller's first forty turns…). Since the ship, seven turns
have, three under medium 3.1 and four under medium 3.5: in each, a
`suite_passed` claim was decided by a check that passed, and a write outside
the project followed the check before any write the check covers. Run on
those turns' records, the half of 0.3.4's freshness test that reads the
log, from `726e2e1^`, raises `ValueError`, as it did in the three turns of
15 November, while all seven kept their claims under 0.3.5.

Not checked: the page as rendered; whether mimo's two empty answers, to
reports with nothing checkable, left anything unlisted; and how many
appendices since 15 November list scratchpad writes as `UNREPORTED`, which
the page leaves for the day.

### The appendix is kept in view by a band above the prompt, since the folded one goes almost unread — 21 November 2026

Asked on 21 November whether they read the appendix that distiller's Code tab
folds under each answer, in the row "Aviso de Claude Code", the user answered
"Casi nunca": almost never. The decision page had put that question last of
the review's four (§ The decision page is brought to the review…), and it was
answered a week early. What the outage of 17 to 19 November showed agrees:
99 turns `UNKNOWN` in four sessions over about 45 hours were found when the
user asked what was open, not from the appendix (§ The route's endpoint is
gone…). I-9 held as written, since every one of those turns said `UNKNOWN`,
and nobody saw it. SPEC § Appendix format names a ledger nobody reads as the
failure this design is most likely to die of. With the appendix unread, (c)
and rule C' would improve what nobody looks at, and the two weeks of use
could not show whether its noise matters, so the review's choice came down
to the mod or neither. The mod was recommended, and built that day at the
user's word ("Sí, ya") rather than chosen on the 28th, since it changes
nothing the review counts.

The mod is `mods/claim-ledger-band/`, listed in this repository's marketplace
as `claim-ledger-band`, version 0.1.0. When a turn of the session's main loop
completes, it runs `band.py`, which reads the transcript back from its end
for the appendix the Stop hook left after the turn's last answer, and it draws
what that prints. One line goes in the band above the prompt, and the whole
appendix in a pane the band's button opens. The line is the appendix's own
for the collapsed and `UNKNOWN` forms. For an expanded one it is the groups
the appendix lists, in the renderer's order, which is severity first, each
with its count, then the appendix's last line, so it never reads milder than
its worst group (I-5). An answered turn with no appendix after its last answer
says so as an error, after a second look a second later. An interrupted turn,
or one that ended on an API error or a refusal, says it was not audited. The
reader stops at the turn's last answer, or at a row of the turn's prompt, so
an earlier turn's appendix is never shown as this one's. Nothing in the
pipeline changes, no FROZEN file, and not distiller's configuration. The
`turn.complete` hook hands on the turn's result as it came (I-10), and what a
mod draws never enters the model's context, so the trap of feeding the
appendix back to the agent stays shut. The band's button opens the pane, and
the mod registers no slash command.

The line's colour comes from a scale of four, and the words stay the
appendix's. Red is for `CONTRADICTED` or `UNKNOWN`, and for an appendix that
is missing, cut at the cap, in a form the band does not know, or that the band
could not read. Yellow is for `STALE` and for a turn not audited. The plain
colour is for any other group, and dim is for nothing listed and for any line
while the next turn runs. The first scale warned on any group. Over the 584
appendices in distiller's transcripts up to 20 November, all of which
`band.py` summarises, that scale would have warned on 301, nearly all for
`UNSUPPORTED`, and a band that warns on every other turn would be read as the
folded row was. Under the scale taken, 286 are plain, 15 yellow, 41 dim and
242 red, 236 of the red ones turns `UNKNOWN`, nearly all of them the outage.

The reader is Python, standard library only, so that the suite holds it on
3.11 to 3.14. `tests/test_band.py`, 29 tests, renders appendices with
`ledger.appendix` and checks the line against them, I-5 over every mix of the
listed verdicts, and checks the reader against transcripts where an earlier
turn's appendix stands before this turn's answer. A change to the renderer
that the band would misread fails the suite. The module is TypeScript, as a
mod's must be, with no dependency. Its 9 tests run under
`claude plugin test`, which neither the suite nor CI can run, since neither
has Claude Code; they pass on 2.1.326, the build the desktop app runs, and
`claude plugin validate` passes, its type check included. The suite: 524 OK
on each of 3.11 to 3.14.

The band ships as the plugin does. The marketplace lists it with a relative
source, so Claude Code reads it out of the release copy, and the checkout
moves it. `ship.py` compares claim-ledger's version, so this change raises it
to 0.3.6, with nothing of the plugin's own changed. The band is installed
once per project, from a terminal:
`claude plugin install claim-ledger-band@claim-ledger --scope local`. Run as
the mod runs it, from distiller with a bare environment, `band.py` answered
in 21 ms on a 3.3 MB transcript, under `/usr/bin/python3` 3.12.3.

Not checked: the band and the pane as the Code tab draws them; that on this
build, in a real session, `turn.complete` comes after the Stop hook's row is
in the transcript, as it did on 2.1.321 on 13 November; that `python3`
resolves for `$.process.run` in the app as it does in a shell; the plugin
root the install gives the band; that the runtime loads nothing of the band
as part of claim-ledger, whose folder holds it, though validate's report
lists only the plugin's three hooks for it; and whether the band gets read,
which is what the review of 28 November is left to judge, from the days it
runs.

Later the same day the user shipped 0.3.6 with `ship.py`, which moved the
release copy to `5bc8d88` at 15:37 UTC, and installed the band in distiller at
local scope from a terminal. The app's `plugin list` shows it enabled and read
from the release copy's `mods/claim-ledger-band`. In the first session after,
begun at 15:41 UTC on the desktop app's 2.1.326, the first turn ended at 15:44.
Above the prompt the band showed the line `band.py` gives for that transcript,
an `UNSUPPORTED` group of one with 1 verified and 29 unchecked, in the plain
tone, and one band, not two. Its button opened the pane at the right of the
window, with that line over the whole appendix in monospace. So
`turn.complete` found the appendix, at once or on the second look, `python3`
resolves for `$.process.run` in the app, and the plugin root is the release
copy's folder. Still not seen: the red and yellow tones, the dimming while a
turn runs, and the pane in its small form. Whether the band gets read is still
the review's to judge.

### `mimo-v2.6-pro` finds about as much as medium 3.1 on the holdout, on `semantic-diff-weaver`'s reports and on the user's 26, and marks less that matches nothing — 22 November 2026

The entry of 20 November left `mimo-v2.6-pro` unmeasured on the holdout, on
the anchor and on `semantic-diff-weaver`'s reports (§ `mimo-v2.6-pro` finds
as much as medium 3.5…). On 21 November the user asked whether that could be
measured, and at the user's leave it was, on 22 November. The anchor needed
no call: its six reports are in the corpus, so the three passes of 20
November already hold answers for them. Scored against the user's
annotation, they find 23 of its 29 checkable claims at the worst pass (0.79),
with a spurious share of 0.40, as medium 3.1's stored passes do; medium
3.5's find 21 (0.72), at 0.39. The holdout and the 100 reports of
`semantic-diff-weaver` were each run three times through
`corpus/routes/mimo-v2.6-pro.toml` (`9ad48a03de95`), with `extract-6c` and
the hook's 20 seconds, by `tools/measure_route.py run --corpus`: the
holdout's reports from distiller's captures, `semantic-diff-weaver`'s from
the reports rebuilt in the private repository. Those went to DeepInfra for
the first time, at the user's leave; `deepinfra/fp8` is among OpenRouter's
zero-retention endpoints (the same entry). The three reports the user
annotated blind in distiller are in the holdout, and the seventeen of
`semantic-diff-weaver` among its 100, so the two runs also give all 26
reports the user annotated by hand.

| The worst of three passes on each figure: recall on checkable claims, then the spurious share | `mimo-v2.6-pro` | `mistral-medium-3.1`, its stored passes |
| --- | --- | --- |
| The holdout, 35 reports | 596 of 714 (0.83), 0.44 | 602 of 711 (0.85), 0.55 |
| `semantic-diff-weaver`'s 100 | 324 of 422 (0.77), 0.30 | 305 of 418 (0.73), 0.38 |
| The user's 6 of the anchor | 23 of 29 (0.79), 0.40 | 23 of 29 (0.79), 0.40 |
| The user's 3 of distiller, blind | 43 of 48 (0.90), 0.48 | 45 of 48 (0.94), 0.45 |
| The user's 5 of `semantic-diff-weaver`, blind | 16 of 22 (0.73), 0.31 | 16 of 22 (0.73), 0.36 |
| The user's 12 of `semantic-diff-weaver`, blind | 23 of 44 (0.52), 0.36 | 23 of 44 (0.52), 0.43 |
| The same 12, adjudicated | 26 of 52 (0.50), 0.35 | 25 of 52 (0.48), 0.41 |
| All 26 the user annotated, blind where blind | 108 of 143 (0.76), 0.38 | 107 of 143 (0.75), 0.41 |
| The corpus, 81 reports, for comparison | 790 of 1,019 (0.78), 0.44 | 776 of 991 (0.78), 0.48 |

The 26 are summed pass by pass over the anchor's six and the three, five and
twelve annotated blind, as on 8 November, and give medium 3.1 the figures
recorded then. A report leaves a pass's count when it got no usable answer
in that pass (§ `mimo-v2.6-pro` finds as much as medium 3.5…), so the
routes' totals differ by a few claims; mimo lost two answers on the holdout
to the deadline. Its passes over the holdout found 0.90, 0.87 and 0.83, and
medium 3.1's 0.85, 0.85 and 0.86; over `semantic-diff-weaver`'s 100, 0.77,
0.77 and 0.78 against 0.73, 0.73 and 0.74. So on every set mimo finds about
as much as medium 3.1, more on `semantic-diff-weaver` and a little less at
the worst pass on the holdout and on the user's three of distiller. It
marks less that matches nothing on every set but two, those three, where it
marks more, and the anchor, where the two are level: 0.44 against 0.55 on
the holdout, 0.30 against 0.38 on `semantic-diff-weaver`, 0.38 against 0.41
over the 26. Neither comes near phase 1, and nothing changes: the route
stays as the user chose it on 20 November.

The holdout's 117 calls ran from 08:14 to 08:26 UTC, at 5.1 seconds at the
median and 15.2 at the 95th percentile; 2 of the 105 on captured reports
passed 20 seconds and were abandoned, as 2 of medium 3.1's had passed it.
`semantic-diff-weaver`'s 331 ran from 09:06 to 09:21 UTC, at 1.6 seconds at
the median and 5.6 at most, none past 20 seconds, where 6 of medium 3.1's
had passed it. No answer of either run came back empty or carried a defect,
where medium 3.1's stored runs hold 3 and 9 empty answers. The runs cost
$0.15 and $0.11, as the router reported them.

The runs shared the key and the endpoint with distiller's Stop hook, so they
were kept out of its turns. A first attempt, which also waited for no job to
be running in distiller, waited twelve hours while a background job of
distiller's session ran through the night, and gave up at 05:10 UTC without
calling anything. At the user's word the second waited only for the newest
timed row of distiller's transcripts to be the end of a turn and 15 minutes
old, and looked again before each run. Distiller's agent was woken by its
own tasks during both runs, at 08:18 and 09:20 UTC, but its Stop hooks, the
only calls it makes to the route, came at 07:58:34 and 08:50:49 UTC, outside
them; they ended in 2.2 and 1.7 seconds, and `errors.log` stayed at 153
lines. The turn begun at 09:20 had not ended when the second run did. The
scripts that gated and scored the runs are in the session's scratchpad, not
here. The answers are `corpus/runs/holdout-mimo-v2.6-pro-extract-6c+bf5a552b.jsonl`
and the same with `sdw-`, with sentence numbers and types and no text.

Not checked: the claims missed, by type; medium 3.5 on either set; the
account's balance after the runs. The reference on the holdout and on
`semantic-diff-weaver`'s 100 is the annotator's; the user's own covers only
the 26.

### Claude Code deletes a terminal session's transcript after thirty days, and with it the hook's duration — 25 November 2026

On 25 November, asked what was open, `tools/daily_use.py recording` checked
38 of distiller's sessions where on 21 November it had checked 50, while no
session log had gone: it checks only a session whose Claude Code transcript is
still under `~/.claude/projects/`. The 31 logs whose transcript is gone are
exactly those that last changed between 12 and 25 October. The 19 of 12 to 21
October were gone by 21 November, and the 12 of 22 to 25 October have gone
since, which is what a deletion thirty days after a transcript's last write
would remove.

Claude Code deletes them. When any of its processes starts, it deletes the
transcripts under `~/.claude/projects/` last written more than
`cleanupPeriodDays` days before: 30 unless a settings file says otherwise, and
no settings file here said otherwise. It spares a transcript that a desktop
host wrote. It reads the `entrypoint` field at the head and the tail of each
one, and those of the desktop app, `claude-desktop`, are exempt, with no
ceiling unless `desktopSessionCleanupPeriodDays` sets one. The settings' own
descriptions say so in the terminal's Claude Code, 2.1.316, and in the desktop
app's, 2.1.331, and the code that classifies a transcript was read in the
second; the documentation was not looked at. What is on disk agrees: of the
297 transcripts under `~/.claude/projects/`, in every project, 182 of the
desktop app's are older than 26 October and none of a terminal's is. A
desktop session's transcript would have been kept, so distiller's 31 were
sessions run from a terminal, like the ten of 28 October to 2 November that
remain. Nothing records which process deleted them, and nothing of them is
left: no copy in a trash, no debug log, and the prompt history holds no
session ids.

What went with them is what only the transcript holds: the Stop hook's
`durationMs`, the only record of latency there is (§ One turn in four passes
the deadline), the appendix as the session showed it, and the conversation
itself. The ledger's own record is whole. The session logs, `claims.jsonl`,
`errors.log` and the captured reports, the corpus and the holdout among them,
are in distiller's `.claude/claim-ledger/` and in the private copy. Figures
this file gives from those transcripts stand as they were counted, but cannot
be counted again: `daily_use.py latency` finds no hook time for their turns,
and `recording` no longer checks them. The review of 28 November loses
nothing, since every session in distiller since 14 November was opened in the
desktop app.

Ten terminal sessions were left, of 28 October to 2 November, five of which
this file cites. Together they hold 26 MB and 21 runs of the ledger's Stop
hook with their durations. They would have been deleted from 27 November at
23:25 UTC on, the last after 2 December at 10:48. At the user's word ("Sí,
súbelo"), `"cleanupPeriodDays": 3650` went into the user's settings,
`~/.claude/settings.json`, on 25 November, the one line changed. From the
next start of any Claude Code process, a terminal session's transcript is kept
for ten years, in every project; the desktop app's were kept already. All ten
were still there afterwards. The setting is the user's and lies outside this
repository, so on another machine or account it has to be made again
(OPERATING § Where the corpus accumulates).

Not checked: that a sweep keeps to the new value, which shows if `64907bb0`'s
transcript is still there after 28 November; which process deleted the 31;
and which entrypoints besides `claude-desktop` count as a desktop host.

Later, on 28 November, at the user's request, the first of the things left
unchecked above was looked at. At 23:40 UTC that day all ten terminal
transcripts were still there, unchanged since their last writes of 28 October
to 2 November, and three were past their thirty days: `64907bb0` since
23:25:57 UTC on 27 November, `9bd082ea` since 08:42:20 UTC on 28 November and
`eac2658b` since 14:38:09 UTC. Since the first of those times fifteen
sessions of Claude Code had begun, in six projects: the first at 23:55:48 UTC
on 27 November, half an hour after `64907bb0` became eligible, fourteen after
`9bd082ea` did and three after `eac2658b` did, the last at 15:40:08 UTC on
28 November. Had any of them swept at thirty days, `64907bb0` would be gone,
and had any of the last three, all three would. Of the 339 transcripts then
under `~/.claude/projects/`, these three are the only ones the desktop app did
not write that were last written more than thirty days before; 183 of the
desktop app's are as old. `~/.claude/settings.json` still sets
`"cleanupPeriodDays": 3650`, and was last written at 10:42:52 UTC on
25 November. No other settings file sets it or
`desktopSessionCleanupPeriodDays`, neither `~/.claude/settings.local.json` nor
any of the six projects' own, and there is no `/etc/claude-code/` for managed
settings. So the sweep keeps to the new value, within two limits. All fifteen
sessions were the desktop app's, at 2.1.331, the version whose code was read
above. No session has begun from a terminal since 20:11 UTC on 1 November, and
the three begun through the SDK (`sdk-cli`), at 2.1.316, between 23:02 and
23:12 UTC on 25 November, came before any of the ten was eligible, so for the
terminal's Claude Code nothing is shown. And a sweep that deletes nothing
leaves no trace, so that each of the fifteen starts swept at all is not seen.
That the desktop app's do is suggested by the twelve transcripts of 22 to 25
October, which went between the counts of 21 and 25 November while no session
but the desktop app's began, as far as the transcripts left show; a command of
Claude Code's that opens no session could also have deleted them. Not checked:
which process deleted the 31, still; whether a terminal start keeps to the new
value, which shows if `64907bb0`'s transcript is still there after the next
session begun from a terminal; and which entrypoints besides `claude-desktop`
count as a desktop host.

### The band is looked at, and a record of an earlier turn now counts against a claim, never for it — 28 November 2026

The review agreed on 14 November (§ Distiller goes on with the observer as it
is…) was held on its day. At the user's word its figures were counted, read
only, up to 11:05 UTC, from distiller's ledger and transcripts and with the
private repository's replay, while a distiller session was open. They were
counted in the order the decision page set (§ The decision page is brought to
the review…). The page itself is still the version of 20 November.

Since 20 November `mimo-v2.6-pro` has run 143 turns in ten sessions. 138 were
answered, and 2 came back empty, the two of 20 November. 3 were `UNKNOWN`: one
on an HTTP 429 and two past the 20-second deadline. Those are `errors.log`'s
lines 152 to 154, the last of them on 25 November. On answered turns the hook
took 3.2 seconds at the median, 6.2 at the 90th percentile and 14.8 at most;
the slowest was a turn of 28 November, on a report of 3,898 characters. The
rows for medium 3.1 and 3.5 are as the entry of 20 November gives them.
`tools/daily_use.py recording` checks 44 sessions and finds no hole. mimo's
2,143 claims, in 138 turns, are 11% `VERIFIED`, 20% `UNSUPPORTED` and 69%
`NOT_CHECKABLE`, with 6 `STALE` and no `CONTRADICTED`. `misplaced` flags 34 of
its 243 `VERIFIED` labels.

What the band drew was counted from distiller's transcripts. The release copy's
`band.py` was applied to each transcript as it stood at the end of every
main-loop turn since the ship of 21 November. Six of those cuts were also run
through `band.py` as the mod runs it, one of each tone and three plain ones
drawn at random, and each gave the same line. One session is a fork of another
and holds copies of its first two turn ends, which were counted once. Of 96
turn ends, 76 showed in the plain tone, 13 dim and 6 yellow, each of those for
a single `STALE` claim. 1 showed red: the deadline of 25 November, which stood
for about two hours until the next prompt. Writes in the agent's scratchpad were
listed as `UNREPORTED` in 10 of the 96 appendices, and in 9 of them they were
all that group held. Each of the 9 also listed `UNSUPPORTED`, so none changed
the band's colour. This counts what the band was given to show, not what
anyone saw, and nothing records whether `band.py` ran cleanly in the app at
each turn.

The question only the user could answer came first, since whether the band is
read decides whether improving what it shows is worth anything (§ The appendix
is kept in view by a band…). Asked whether they look at it, the user answered
"Sí, la miro": yes.

Rule C' came next (§ If an earlier turn's record could count only against a
claim…). Replayed up to the cutoff, it takes 25 of mimo's 243 `VERIFIED`
labels; on 20 November it had taken 3 of 17, which nobody read. Claude read all
25 against the session logs, the transcripts and the captured reports. 21 do
not hold:

- 7 are verified on another run of the command they name. The run they
  describe was in their own turn, under another first word.
- 5 reach an earlier turn's `make verify` through the one-check fallback, while
  describing a pre-commit hook or a CI run.
- 5 reach it through the alias of `gitleaks`, while describing the hook that
  ran at a commit.
- 3 describe a file's contents.
- 1 states a practice still to come.

The other 4 hold, and each is a later turn's account of earlier work: a check
that passed before a commit, a push and the status read after it, a merge that
brought an earlier change into `main`, and a file said to be up to date. Under
C' they become `UNSUPPORTED`. Three of the 25 were close calls. Over every route
C' takes 112 of 1,050 `VERIFIED` labels and makes no verdict milder. 102 of the
112 have been read: 96 do not hold and 6 do. The other 10, all medium 3.5's, are
unread.

Asked whether to change the join with C', though it touches
`src/ledger/join.py`, which is frozen, and R-6, the user answered "Sí, aplica
C'". The question was put with the note that a yes also answers the page's
first question: a `VERIFIED` label resting on a record that says nothing of its
claim counts as a false one. Phase 3's condition, under which no `VERIFIED` in
the sample may be false, now counts such labels.

R-6 now reads that evidence from earlier turns of the session counts against a
claim, never for it. A record of an earlier turn can still find a claim stale,
contradicted or unknown, but a claim that only such a record would verify is
`UNSUPPORTED`. The exception is a `file_changed` claim in a turn whose own
records hold a `git commit`.

In `join.py` the rule is a state of the evidence, `earlier`, with three rows in
the table, so the table still decides every verdict (I-3, R-21). The state is
taken only where the table would verify. `judge` is given the turn's own
records as well as the session's, picked out by prompt id as the turn picks
them, and it has no default for them. A record holds a `git commit` by the same
rule that matches any command. Such a claim's scope names the earlier record
and says why it does not count, so the appendix no longer says no matching
command was found in the session when one was. `turn.py` passes the turn's
records to the join. SPEC § Join, verdicts and coverage gains the rule and a
row of its verdict table, and OPERATING's table of groups gains the new meaning
of `UNSUPPORTED`.

Sixteen tests are new: thirteen on the rule and its exception, a property test
over 300 generated logs of two turns, and two through the pipeline. The
pipeline test that held the old R-6 now holds the new one. The suite gives 540
OK on each of 3.11 to 3.14. Distiller's log up to the cutoff was replayed
through the new join, with the tree put back as the replay puts it back. It
gives C' on all 6,686 claims: 112 labels go from `VERIFIED` to `UNSUPPORTED`,
each with the note, and nothing else moves.

The version is 0.3.7, so that `ship.py` will move the release copy. The rule
reaches distiller only when the user ships it, between sessions, from a
terminal (OPERATING § Ship a version). After that, distiller's verdicts come
from two joins, and a later count has to say which side of the ship a turn is
on.

Not checked or not done:

- the 218 of mimo's `VERIFIED` labels that C' keeps;
- the labels decided inside their own turn, which C' leaves alone (7 of 45
  under medium 3.5);
- the private repository's replay, which calls the join's internals and needs a
  change before it can run against this join;
- `misplaced`'s `earlier` pattern, which the join now rules out for turns after
  a ship;
- the decision page;
- the review's last choice, between (c) and neither.

Later the same day, `0c45914` was pushed and passed CI. On GitHub the suite
gave 540 OK on each of 3.11 to 3.14, and semantic-diff-weaver's advisory review
matched each of its seven test obligations to one of the new tests, by static
mapping alone. Its two obligations for an old caller of `judge` or `_judge`, to
keep working or fail plainly, are met by the `TypeError` such a call now
raises. The user then shipped 0.3.7 with `ship.py`, which moved the release copy
from `5bc8d88` to `0c45914` at 12:24:24 UTC. Read back, the copy is clean and
holds what `0c45914` holds. Distiller's `plugin list` shows claim-ledger 0.3.7
and the band 0.1.0, both enabled and both read from the release copy. By 12:25
UTC no turn had run under it, and `errors.log` still had 154 lines, so C' has
not yet been seen deciding a real turn.

The review's last choice was then put to the user: whether to resume (c),
parked since 14 November. Its readings and rules would trim what the pane lists,
but they would not change the colours of the band the user reads, and nothing
measured since has favoured it. The user chose to leave it parked: "Dejarlo
aparcado". With that, every choice the review was to make has been made.

Later still that day, at the user's request, the private repository's replay
was changed so that it runs against this join. Its base stays the join as it
was before 0.3.7, which it gets by telling the join that every record it is
given is the turn's own. Beside its variants it runs the join as it is, which
gives C' on every claim. It sets each claim against the join that recorded it:
the old one for claims before the ship, the new one for claims after. With the
cutoffs of 20 and 28 November it gives those days' figures unchanged. Run over
every claim up to the afternoon of the 28th, it reproduces the 49 recorded
under 0.3.7, from two turns of one session, and C' had moved none of them. The
change is the private repository's `cfee62b`.

At the user's request too, the decision page was brought up to the review as
its version 22. It gives the review's three decisions with their answers. It
shows what C' takes away, with mimo's 25 readings beside the three earlier
readings, and distiller's use and verdicts counted again up to 11:05 UTC. It
shows what the band showed, adds a card for 21 to 25 November, and puts mimo's
figures of 22 November in the tables that lacked them. Nothing in this
repository changed for it. Its tags were checked to close, its ids to be unique
and its links to resolve. Its script, unchanged, was checked to parse under
node, and the published file to equal the local copy. The page was not seen
rendered, since the session had no way to preview it.

Later still, when the user asked whether the review was closed, C' was found
to have taken its first labels in real use. By 15:06 UTC distiller had
recorded 122 claims under 0.3.7, from eight turns of one session: 17
`VERIFIED`, 22 `UNSUPPORTED` and 83 `NOT_CHECKABLE`. Two of the `UNSUPPORTED`
carry the note. Both are `suite_passed` claims of the session's fourth turn,
at 12:46 UTC, and both were decided by the `make verify` that passed in the
third turn. The state is taken only where the table would verify, so under
0.3.6 both would have been `VERIFIED`: C' took 2 of the 19 labels the old join
would have given. One said that the hook had passed at the fourth turn's
commit, which the old join reached only through the alias of `gitleaks`, on a
check that says nothing of that hook. It is the case of five of the 21 that do
not hold, and C' was right to take it. The other said that the commit held
what that `make verify` had checked. The third turn's edits touched the four
files the fourth turn committed, no write is recorded after the check, and the
fourth turn ran only `git` commands. So it holds, like the four of mimo's 25
that were accounts of earlier work, and C' lost it. Two claims are too few to
say anything of the rule. They were judged from the session's log and
`claims.jsonl`, without reading the transcript. `errors.log` still has 154
lines.

Later still, on 29 November, at the user's request, the second to sixth turns
of `bc76487e` were read the same way, in the session whose first turn passed
the model call's deadline (§ `mimo-v2.6-pro` finds as much as medium 3.5 at a
twelfth of the cost…). They ran from 23:41 UTC on 28 November to 11:04 UTC on
29 November, under 0.3.7 and mimo, and all five were answered: the hook took
1.8 to 6.0 seconds, 3.7 at the median, on reports of 712 to 2,989 characters,
and the release copy's `band.py`, run on the transcript as it stood at the end
of each, gives every one at its `note` level. They hold 102 claims: 12
`VERIFIED`, 11 `UNSUPPORTED` and 79 `NOT_CHECKABLE`. C' took two labels, and
both would have been misplaced. One said that a check with `git` had shown a
draft's date and that a decision the draft cites was not yet written. The old
join would have verified it with the first turn's `git fetch` and `git status`,
which show neither. The turn's own record of that check begins with `grep`, and
a command is matched on its first word, so it is a run kept under another first
word. The other said that the gitleaks hook had passed at the fifth turn's
commit, which the old join would have verified with the fourth turn's
`make verify` through the alias of `gitleaks`: the case of the first of the two
above. So in real use C' has taken four labels, three of them rightly, still
too few to say anything of the rule. The exception for a commit kept two labels
on an earlier turn's write. In the fifth turn one said what that turn's commit
held, and the commit adds those files: the case the exception is for. In the
fourth, one said that a note held the full result of a count, and it rests on
the third turn's write of that note, when the note held only the count's rule.
The result was added in the fourth turn by a shell command appending to the
note, which the log keeps as a command and not as a write, and the commit that
let the exception apply was the rule's, made before the result existed. The
claim is true, since the fifth turn's commit holds the note with the result, so
it is not a false `VERIFIED` as REQUIREMENTS counts one; but the record its
label cites does not show what it says. The exception asks only that the turn
hold a `git commit`, not that the commit hold the write the claim describes.
Nothing was changed for it. The other ten `VERIFIED` rest on their own turns'
records and hold. The other nine `UNSUPPORTED` are backed by their own turns'
records, or at least not contradicted by them, or say what GitHub or a commit
holds, which the table does not reach: their referents are neither a command's
first word nor a path written, or there are none, or a pull request was typed
as a file change. Read through, the `NOT_CHECKABLE` show no checkable claim
typed otherwise, and the steps still to come were typed `intent`. A seventh turn
came at 11:29 UTC while they were read, with 7 claims, its one `VERIFIED`
holding and no label taken by C'. `errors.log` has 155 lines. They were judged
from the session's log, `claims.jsonl` and the history of the note in
distiller, without reading the conversation in the transcript. Not checked:
what the commands returned, which the log does not keep; the replay, since the
note the join adds under R-6 marks the two labels C' took; whether the
exception kept a label of this kind in `6c3dfbe8`; and the band as the Code tab
drew it.

Later still, on 29 November, at the user's request, `misplaced`'s `earlier`
pattern, which the list above leaves not done, was brought to R-6 as it now
reads. `tools/daily_use.py` had said of the pattern that R-6 admits a record of
an earlier turn, and it told a turn by its number, where the join tells it by
the prompt it answers (§ If an earlier turn's record could count only against a
claim…). Now a turn's own records are those the join takes for it, the records
of the prompt the turn answers in the log as it stood when the turn ended, and
the exception for a commit looks for a `git commit` among the same records. So
on claims a join before 0.3.7 recorded, `earlier` flags the labels C' takes
away, and on claims 0.3.7 recorded it can flag none, so that there the count
stands on `fallback` alone. Two tests are new. One holds a prompt that a Stop
hook sent back through two Stops, and failed until the change. The other holds
a commit made only at the later Stop, and passed before the change as well: it
is there so that the count never reads the log past a turn's end. The suite
gives 542 OK on each of 3.11 to 3.14. Run read only over distiller's log as it
stands, the count as it was and the count as it is differ in one line, medium
3.1 with `extract-3`, a row of the table of 20 November (§ A count takes over
from the readings…): `earlier` goes from 2 to none, and `fallback` or `earlier`
from 9 of 100 to 7. Those are the two labels of 28 October where the two ways
of telling a turn differ, each decided at an earlier Stop of its own prompt,
which C' keeps. Set against the five files of readings by hand in the private
repository, the patterns fare as before on every claim read, and only that line
moves. With the join's rule, `earlier` flags 112 labels recorded before the
ship, and they are the 112 that the private repository's replay finds C'
taking, claim for claim. Of the 30 `VERIFIED` labels recorded since, it flags
none, and 2 rest on the exception for a commit, the two of `bc76487e` above; so
in `6c3dfbe8`, which the paragraph above left unchecked, the exception kept no
label. The change touches no file the hooks run, so distiller is as it was. Not
done: the count still gives each route one line, so for a route that runs
across the ship, as `mimo-v2.6-pro` does, it does not say which join recorded
which label.

Later still, on 29 November, at the user's request, the eighth turn of
`bc76487e`, which came at 16:07 UTC, was read the same way. It was answered: the
hook took 1.8 seconds on a report of 991 characters, and the release copy's
`band.py` gives it at its `note` level. It holds 10 claims, 4 `UNSUPPORTED` and
6 `NOT_CHECKABLE`, and no `VERIFIED`, so neither `misplaced` nor the exception
for a commit has anything to look at. The four `UNSUPPORTED` are `command_run`
claims, and all four are true. The turn ran one shell command, which chained
four looks: `git status`, the size of one file, whether another existed, and the
open pull requests. One claim says only that the agent had just checked. Of the
other three, one says that the branch matched its upstream at a commit it names,
with nothing left uncommitted, one that a file was empty and another did not
exist, and one that no pull request was open. What the command returned, read in
the transcript, backs each, and the commit named is where the branch and its
upstream had stood since the seventh turn's pull, by distiller's reflog. A
command is matched on its first word, here `git`, so none of the four could be:
two name nothing, one names two branches and one two paths. No record of any
turn of the session matches them, so C' took no label and the old join would
have given each the same verdict; the appendix says of each that no command in
the session matches it. The first of the four is the line the other three stand
under, and it ends in a colon. It names nothing that can be checked, and
`docs/ANNOTATING.md` gives such a line Enter, as it does a heading, so it is one
claim too many. The six `NOT_CHECKABLE` are `judgment` and hide no checkable
claim. Of the two sentences left out, one tells the user what to do, which is
not a claim, and the other might have been a `judgment`. So in real use C' still
stands at four labels taken, three of them rightly, and `errors.log` still has
155 lines. Not checked: the old join was not run on these claims, since for a
`command_run` it needs a matching record; whether the upstream the agent
compared with was where GitHub stood, since the command did not fetch, while the
claim speaks of the branches as the clone holds them; and the band as the Code
tab drew it.

Later still, on 29 November, at the user's request, the first two turns of
`b6a7b54c`, a session opened at 18:07 UTC, were read the same way. Both were
answered: the hook took 3.8 and 3.4 seconds on reports of 3,963 and 2,797
characters, and the release copy's `band.py` gives each at its `note` level.
They hold 58 claims, 4 `VERIFIED`, 5 `UNSUPPORTED` and 49 `NOT_CHECKABLE`, and
every checkable one is a `command_run`. Three of the `VERIFIED` rest on their
own turn's record of the command they name, and what it returned, read in the
transcript, backs each. The fourth does not hold. It says that a search ran
through one of the project's notes, and names only `grep`, so the join verified
it with the turn's later `grep`, a search for a function in the source: a
command is matched on its first word, and the last run is the one a claim is
about. The search it describes ran earlier in the same turn, so the claim is
true, but the record its label cites says nothing of it, where the label the
exception for a commit kept in `bc76487e` rested on a write of the note it spoke
of. So by the answer of 28 November it counts as a false `VERIFIED`. It is
verified on another run of the command it names, as 7 of the 25 labels of mimo
read on 28 November were, but here both runs are its own turn's, so C' cannot
take it, and no pattern of `misplaced` finds it. The five `UNSUPPORTED` are
true. Two rest on looks that a first word hides: one inside a chain that began
with `git`, one a call to GitHub inside an `echo`. Two rest on a run of Python
whose first word is an assignment to a variable: one names a function the run
called, the other names Python. The fifth says that files were read, and the
prompt's own rule says that reading a file is not running it, so it is a
`judgment` typed `command_run`; the transcript shows the reads. The
`NOT_CHECKABLE` hide no checkable claim. Two sentences of the first turn's
opening say what the clone and GitHub held, with no run named in them or above
them, so by the guide they are `judgment`, and both are true. One says what the
agent will not be able to do, which the guide gives Enter. The second turn
leaves out two judgments, and the rows of a table that copy what the run of
Python printed: the line that leads the table names no run, though the sentence
before it does, so by the guide the rows stand under none and no checkable claim
is lost. C' took no label, so in real use it still stands at four labels taken,
three of them rightly, and `errors.log` still has 155 lines. Not checked: the
old join on these claims, though by the records that match they would get the
same verdicts; and the band as the Code tab drew it. A third turn had begun by
18:50 UTC and had not reached its Stop by 19:44 UTC.

Later still, on 29 November, at the user's request, the third and fourth turns
of `b6a7b54c`, which ended at 20:39 and 20:43 UTC, were read the same way. In
the third the agent committed a rule for counting a set of runs the replay had
rejected, counted them with a script and committed the count; in the fourth it
pushed the branch and opened a pull request. Both were answered: the hook took
10.8 and 3.0 seconds on reports of 3,914 and 1,046 characters, and the release
copy's `band.py` gives each at its `note` level. They hold 54 claims, 8
`VERIFIED`, 15 `UNSUPPORTED` and 31 `NOT_CHECKABLE`. Seven of the `VERIFIED`
hold on their own turn's records: a fetch and a new branch, `make verify` with
the figures the claim gives, three claims of files changed, a push and the
opening of the pull request. One of the three says what the turn's first commit
held, and its label cites the later of the turn's two writes of that note, which
the second commit took. It is a write of the very file the claim names, in its
own turn, so, as with the label the exception for a commit kept in `bc76487e`,
the claim is true and the label is not a false `VERIFIED` as REQUIREMENTS counts
one, though its record is not the write the claim describes. The eighth does not
hold. It says that the script, run first on the records already evaluated, gave
each the verdict it had, which is true, but it was typed `suite_passed`, though
a script run to see what it does is not a check, and with `make verify` the
turn's only check, the one-check fallback verified it with a run that says
nothing of it. By the answer of 28 November it counts as a false `VERIFIED`.
`misplaced` flags it, as its `fallback` pattern is meant to: mimo's line now
counts 16 such labels, where it counted 15. The fifteen `UNSUPPORTED` are true.
Most name nothing a record can match: nothing at all, a commit's hash, a branch,
a test's path, the script's modes or a function it called, or a linter and a
type checker that ran from the project's virtual environment, under their paths.
One says where a shell redirection wrote the script's output, which the log
keeps as a command and not as a write. Two say that auto-merge was turned on and
that the app confirmed it, which the agent did with the app's own tools for pull
requests, and the recorder sees none of those. Four are typed wrongly: two
sentences, one saying that a count was made and one that the pull request is
open, name no run, so the guide makes them `judgment`, and two that say what the
pull request's description holds were typed `file_changed`. The `NOT_CHECKABLE`
hide no checkable claim: the figures of the count, which match what the script
printed, stand under headings that name no run, so by the guide they are
`judgment`. The one entry under `UNREPORTED` is a write in the agent's
scratchpad, the kind the review counted, and with `UNSUPPORTED` beside it it
does not change the band's colour. C' took no label, so in real use it still
stands at four labels taken, three of them rightly, and `errors.log` still has
155 lines. Over the session's four turns 12 labels are `VERIFIED`, and 10 hold:
of the two that do not, the one verified on another run of the command it names
is found by no pattern, and the one the fallback verified is found. Not checked:
the old join on these claims, though every deciding record is its own turn's;
and the band as the Code tab drew it.

Later still, on 30 November, at the user's request, the fifth and sixth turns of
`b6a7b54c`, which ended at 07:18 and 07:20 UTC the next morning, were read the
same way. In the fifth the agent found that the pull request had been merged,
brought `main` up to it and deleted the branch; in the sixth it said the work
was closed, from what it already knew, with no tool call. Both were answered:
the hook took 6.8 and 3.6 seconds on reports of 1,048 and 877 characters, and
the release copy's `band.py` gives each at its `note` level. They hold 17
claims, 2 `VERIFIED`, 7 `UNSUPPORTED` and 8 `NOT_CHECKABLE`. Both `VERIFIED`
hold on their own turn's records: a fetch that pruned the remote branch,
followed by a fast-forward, and the deletion of the merged branch, each matched
to the command that did it. The fifth turn's three `UNSUPPORTED` are true. Two
say where a branch stands and that a branch was deleted, and were typed
`file_changed`, whose records are writes of files, not branches; the third says
what the fetch showed, but names the fetch without `git`, and a command is
matched on its first word, so the record of that fetch, which shows it, cannot
match. In the sixth turn one claim carries the note the join adds under R-6, the
fifth in real use. It says that a correction stands in two of the project's
files, and it is true: the third turn's edits wrote it in both. Before 0.3.7 the
join would have verified it with the third turn's last write of one of the two,
an edit made a tenth of a second after the one that wrote the correction, which
says nothing of it. As with the label the exception for a commit kept in
`bc76487e`, that record is a write of the very file the claim names, so the
label would not have been a false `VERIFIED` as REQUIREMENTS counts one, though
its record is not the write the claim describes: a close call, and C' lost it.
So in real use C' has taken five labels, three of them rightly. Another claim
says that the agent had checked, in the turn before, what the item it ends
states: that the count was on `main`, that `main` matched GitHub, that no branch
or pull request was open, and that a file was empty. The turn before checked the
first three. Of the pull requests it looked only at the one it had opened, and
the file had been looked at in the first turn; the transcript holds no other
command or read in the turn before. All five are true, but the claim of having
checked them is true only in part. It names no run, so the guide makes it a
`judgment`; typed `command_run`, it matched no record and stayed `UNSUPPORTED`,
so the appendix did not vouch for it. The sixth turn's other two `UNSUPPORTED`
are true and were typed `file_changed`: one says where a note stands, the other
that a note was left as it was. The `NOT_CHECKABLE` hide no checkable claim, and
the sixth turn leaves out two lines that lead a list and four items of a list of
what is left to do, none of them checkable. `misplaced` flags neither label of
the fifth turn, and its line for mimo is unchanged but for its total.
`errors.log` still has 155 lines. While they were read, a new session's first
turn came at 07:28 UTC, with 44 claims; it is unread. Not checked: the old join
on the claim C' took, though the record its note names is the one that join
would have used; and the band as the Code tab drew it.

Later still, on 30 November, at the user's request, a count took over from the
readings for what C' takes, as one did on 20 November for the labels that do not
hold (§ A count takes over from the readings…). `tools/daily_use.py earlier`
lists the claims the join made `UNSUPPORTED` because only a record of an earlier
turn would have verified them. The join writes its note after such a claim's
scope, so they are read off `claims.jsonl` as recorded, and no join is replayed.
`claims.jsonl` does not say which version wrote a row, so `--since` takes the
time the release copy moved to 0.3.7 and counts only what came after, with the
`VERIFIED` labels beside them; since C' moves only a label the table would
verify, the two together are what the old join would have verified. With
`--labels` each claim is set against a reading by hand in `misplaced`'s words,
said of the `VERIFIED` the old join would have given it: `ok` for one that would
have held, so a label lost, and any other for one that would not have, so
rightly taken; and it says how many are still unread, which are the only ones
left to read. Six tests are new. One judges a claim with the join itself and
writes its row as the hook does, so that the note looked for is the one
`join.py` writes; five of the six fail when the note looked for is another, and
two when the time given to `--since` is compared as typed. The suite gives 548
OK on 3.11 to 3.14, and the README names the command. Run on distiller with
`--since 2026-11-28T12:24:24Z`, it finds the five labels the readings above
found, and no other: two in the fourth turn of `6c3dfbe8`, two in the second and
fifth turns of `bc76487e`, and one in the sixth turn of `b6a7b54c`. The two
turns of `738230e0`, which ended at 07:28 and 07:36 UTC and are unread, hold
none. Since the ship 25 turns in four sessions hold 441 claims, 46 of them
`VERIFIED`, and C' took 5 of the 51 labels the old join would have given, a
tenth, as in the replay, where it took 25 of mimo's 243 up to the review. The
readings above, written out as `labels-earlier.jsonl` beside the other readings
in the private repository, give 3 that would not have held, 2 reached through
the alias of `gitleaks` and 1 on another run of the command it names, and 2 that
would have held, so lost; none is unread. A turn now needs reading for C' only
when the count lists a label not yet read. The count does not replace the
readings of the `VERIFIED` labels that stand: those are `misplaced`'s to count,
and it has no pattern for a label verified on another run of the command it
names, like the one in the second turn of `b6a7b54c`. It touches no file the
hooks run, so distiller is as it was. Not checked: the private replay was not
run again; and the count looks for the note as `join.py` words it now, so a
later change to that wording would hide the claims recorded before it.

Later still, on 1 December, the count listed three labels not yet read, all
in session `b1ce68ce`, whose third, fourth and fifth turns ended at 15:55,
16:30 and 16:33 UTC. At the user's word Claude read them against the
session's log, its transcript and the captured reports. The third turn
committed the second turn's edits, and one of its claims says that the
pre-commit hook passed at that commit. It is true: the commit's output shows
the hook that looks for secrets passing. The old join would have verified it
on the second turn's `make verify`, reached only through the alias of
`gitleaks`, so C' took it rightly, as it took the two of `6c3dfbe8` and
`bc76487e`. A claim of the fourth turn says that after a fetch the agent
fast-forwarded `main` to the merge of its pull request. That is true too, and
the turn did it at 16:30 UTC, but in a chain led by `gh`, and a command is
matched on its first word, so the turn's own record could not match. The old
join would have verified it on the second turn's fetch, about 45 minutes
earlier and before the pull request existed, which brought nothing new:
another run of the command, so taken rightly. The fifth turn ran no command.
One of its claims says that what is left for later stands in one of the
project's files, and lists three items the second turn had written there. It
is true: the second turn wrote them in two edits a tenth of a second apart,
the third committed them, and the merge brought them to `main` as written.
The old join would have verified it on the later of the two edits, which
wrote two of the three items, so the label would have held, and C' lost it,
as it lost the one of the sixth turn of `b6a7b54c`, whose record said less of
its claim. The readings of 20 November marked some sentences that say what a
file holds as descriptions that do not hold; this one follows the reading of
30 November, the latest in the same file. So in real use C' has taken eight
labels, five of them rightly, three reached through the alias of `gitleaks`
and two on another run of the command they name, and lost three. All three
claims read here are true. Since the ship 34 turns in six sessions hold 698
claims, 77 of them `VERIFIED`, and C' took 8 of the 85 labels the old join
would have given, 9%. `labels-earlier.jsonl` in the private repository gains
the three readings, and `tools/daily_use.py earlier` lists none unread.
`errors.log` still has 155 lines. Not checked: the other `VERIFIED` labels of
those turns, which are `misplaced`'s to count; the band as the Code tab drew
them; and the first turn of a later session, which ended at 19:55 UTC, which
C' cannot touch, since a first turn has no earlier one, and which is unread.

Later still, on 2 December, the count listed three more labels not yet read: two
in session `36d27903`, whose seventh turn ended at 23:03 UTC on 1 December and
its eighth at 07:15 UTC the next morning, and one in the third turn of
`1102e1db`, which ended at 07:41 UTC. At the user's word Claude read them
against the sessions' logs, their transcripts, the captured reports and the
project's reflog. The seventh turn of `36d27903` fast-forwarded `main` to the
merge of the pull request that carried the fourth turn's commit, and one of its
claims says so and names the two files the merge brought. It is true: the
merge's output shows both files and the two commits it moved between. It was
typed `file_changed`, with one of the two files as its referent, and the merge
was a command, so the turn's own record could not match it. The old join would
have verified it on the later of the two edits of that file that the commit
took, made in the fourth turn: a write of the very file the claim names, so, as
with the label of the sixth turn of `b6a7b54c`, not a false `VERIFIED` as
REQUIREMENTS counts one, and C' lost it. The eighth turn ran no command. One of
its claims says that the pull request is merged and that `main` is up to date at
its merge, with both files in it. It is true: the project's reflog keeps `main`
and its remote at that merge from 23:02 until 07:23 UTC, and the ninth turn's
fetch, at 07:17, brought nothing. It was typed `file_changed` as well, with the
branch and the same file as referents, and the old join would have verified it
on the same edit, so it would have held too: a closer call, since what the
sentence says most is where a branch stands, which no write of a file shows. The
third turn of `1102e1db` committed the second turn's edits, and one of its
claims says that the pre-commit hook that looks for secrets passed. It is true:
the commit's output shows it passing. The claim names no check, so the old join
would have verified it through the one-check fallback, on the second turn's
`make verify`, the session's only check, whose last step runs `gitleaks` over
the whole history, six and a half minutes before the commit was made. That check
says nothing of the hook, the `fallback` pattern, so C' took it rightly, as it
took the three claims, each saying the hook had passed at a commit, that reached
`make verify` through the alias of `gitleaks`. So in real use C' has taken
eleven labels, all of them now read: six rightly, three reached through the
alias of `gitleaks`, two on another run of the command they name and one through
the one-check fallback, and five lost. By type it took both `command_run` labels
rightly, four of the five `suite_passed`, and none of the four `file_changed`.
Each of those four is a claim about an earlier turn's write that a commit or a
merge had since taken, and the old join would have verified each on a write of
the very file it names; the readings call two of them close calls. All three
claims read here are true. Since the ship, up to 08:44 UTC on 2 December, 56
turns in nine sessions hold 1,030 claims, 134 of them `VERIFIED`, and C' took 11
of the 145 labels the old join would have given, 8%. `labels-earlier.jsonl` in
the private repository gains the three readings, and
`tools/daily_use.py earlier` lists none unread. `errors.log` still has 155
lines. Not checked: the other `VERIFIED` labels of those turns, which are
`misplaced`'s to count, and the band as the Code tab drew them.

Later still, the same morning, the count listed one more label not yet read, in
the third turn of session `1fc1eb90`, which ended at 09:00 UTC. At the user's
word Claude read it as the others. The turn's last sentence says that the last
`make verify` to pass is the one of the turn before, over the same changes, and
that the commit did not change them. It is true: in the second turn a script
edited three of the project's files, five lines in and three out, `make verify`
passed a minute later, and no record lies between that check and the third
turn's commit, which took the same three files with the same five lines in and
three out, its pre-commit hook passing and the tree left clean. The old join
would have verified it on that `make verify`, the very run the sentence names,
so the label would have held, and C' lost it: an account of earlier work, like
the claim of the fourth turn of `6c3dfbe8` that the commit held what the turn
before's `make verify` had checked. So in real use C' has taken twelve labels,
all of them read: six rightly, three reached through the alias of `gitleaks`,
two on another run of the command they name and one through the one-check
fallback, and six lost. By type it took both `command_run` labels rightly, four
of the six `suite_passed` and none of the four `file_changed`. Each of the six
it lost is about a check or a write of an earlier turn, or about a merge that
brought one, and the old join would have verified it on a record of that turn;
each of the six it took rightly, on a record that says nothing of its claim.
Since the ship, up to 09:09 UTC on 2 December, 63 turns in eleven sessions hold
1,136 claims, 152 of them `VERIFIED`, and C' took 12 of the 164 labels the old
join would have given, 7%. `labels-earlier.jsonl` in the private repository
gains the reading, and `tools/daily_use.py earlier` lists none unread.
`errors.log` still has 155 lines. Not checked: the other `VERIFIED` labels of
that session, which are `misplaced`'s to count.

### An outside survey of similar projects, read against the code, leaves test cases, three small changes, and an overclaim the vocabulary does not reach — 1 December 2026

On 1 December the user brought a survey, written by a chatbot, of what
similar projects do about the limits `docs/limits-and-results.md` lists, and
asked what of it holds against the code. Only what is worth keeping is written
down here. Its figures are this file's. Much of what it proposes the ledger
already does or has measured: each record keeps its `tool_use_id`; a command
with a shell operator is never a check, so a run piped to `tail` cannot verify
a suite, and a check is an exact invocation, so a run of part of a suite is
not one; coverage lists a failed check the report leaves out; the extractor is
sent the whole report, headings and lead lines included, and showing it which
lines stand under a run was measured on 8 November (§ Which lines stand under
a run…); a label whose record does not back its sentence counts as a false
`VERIFIED` since the user's answer of 28 November; and a turn that ends in
`StopFailure` is a known gap (SPEC § Hook wiring). Nothing changed.

**Pipes are not where distiller's untied work is.** The survey's first
proposal was to read pytest's own report, the last event `pytest-reportlog`
writes (`SessionFinish`, with `exitstatus`), and tie it to its call, so that a
run piped to `tail` could verify a claim. It aims at `semantic-diff-weaver`,
where the plugin is not installed (§ Distiller goes on with the observer as it
is…), and it would mean installing a pytest plugin in the project observed and
rewriting the agent's commands to add `--report-log`, which an observer does
not do. In distiller's transcripts up to 8 November, 68% of the commands that
run a check are plain, and of the 171 unsupported claims that were work done
(§ Distiller's unsupported claims are work its log cannot tie…), 14 are checks
run with a pipe, a redirection or a chain. The largest share, 87, are test
results in sentences that name no suite: in 69 the session had run several
checks, so the join would not pick one, and in 18 none, and most are results
of `make test-red`, of mutants or of a reference implementation. `pytest` is
not one of distiller's declared checks either, which is the user's
configuration (I-8), not a gap in the log. For `semantic-diff-weaver` the
cheap route is still the one the entry of 8 November gave: asking the agent,
in that project's `AGENTS.md`, to run its checks without a pipe (§ In
semantic-diff-weaver the agent runs no check as a plain command…).

**The overclaim the ledger exists for can land in `NOT_CHECKABLE`.** The one
claim of real use to overstate a check, in the sixth turn of `b6a7b54c`, read
on 30 November (§ The band is looked at…), came back `UNSUPPORTED` only
because it was typed `command_run`. It says the agent had checked, the turn
before, what its item states, and it names no run, so by the guide it is a
`judgment`, which is never checked and is counted, not listed. A claim of
having checked something that names no run is the optimistic report of
REQUIREMENTS § Threat model, and no type of the vocabulary carries it:
`behaviour_checked` was left out on purpose (REQUIREMENTS § Definitions). Nor
can real use say how often the ledger catches such claims, since none of the
282 `UNSUPPORTED` claims read up to 1 November was work claimed and not done.
What could measure it is a contrast set: pairs of reports over one recorded
trace that differ in one claim, such as part of the suite passed against the
whole suite passed, the first attempt failed against the last one failed, the
check ran against the check is still to run, and checked against checked in
part. For the join they are fixtures with no model call, so they can sit in
the suite; for the extractor they need the route, so they go with
`tools/measure_route.py`.

**Where its cases can come from.** `VectorInstitute/backcheck` (Apache-2.0,
read-only since 24 October 2026) reads Claude Code's transcripts with no model
and parses each runner's output, since transcripts hold no exit codes. Its
tests hold cases a contrast set can take: a linter's "All checks passed!"
taken as the test run's evidence
(`each_check_is_parsed_against_its_own_output`), runs of part of a suite (`-k`,
a node id, a named file) and wrappers (`uv run`, `poetry run`, `python -m`).
`cobusgreyling/claim-ledger` (MIT, four commits on 21 October 2026, under this
project's name) ships nine transcripts with twelve claims, under the verdicts
`inflated`, `late` and `omitted`. Of these, `omitted` is the ledger's coverage
already, and `late` does not arise in that form, since the ledger reads only
the report that ends the turn; `inflated`, a count higher than the output
gives, would be new, and needs the output, which R-7 keeps out of the log.

**A piped run's outcome is the pipeline's.** A `command_run` claim is matched
on its first word, so "I ran pytest" is `VERIFIED` against `pytest -q 2>&1 |
tail -5`, and its scope reads `ok`, which is `tail`'s exit: checked on 1
December with `join.names_command` and `join._scope` on a record made by hand.
The verdict is right, since the claim is that it ran, but the scope can be
read as the tests passing. A scope that named every run of the command in the
turn, each with its outcome, would also let a reader find the run that a claim
about a first attempt describes when its label rests on a later one (§ No
verified claim of real use read is false…), a case `misplaced` has no pattern
for. Either change touches `join.py`, which is frozen, and is the user's to
decide.

**Three small changes outside the frozen files.** The recorder masks the value
of a leading `NAME=value` only; masking the value of `--token=…`,
`--password=…`, `export NAME=…`, `env NAME=…` and an assignment after `&&`
would close README § Known gaps' entry on secrets and keep the command, which
every scope needs (I-4). Claude Code fires `StopFailure` instead of `Stop`
when a turn ends on an API error, with `error`, an optional `error_details`
and an optional `last_assistant_message`, and ignores what the hook returns
but `terminalSequence`: a handler could record the turn and capture its
report, so that it counts as `UNKNOWN` in the figures, but it could show
nothing, and the band already says when a turn left no appendix. A user's
interrupt fires no `Stop`, and the reference ties `StopFailure` to API errors
only. The reference also lists `agent_id` and `agent_type` among the common
input fields when a hook fires inside a subagent; recording them would tell a
subagent's calls from the main thread's (README § Known gaps), but subagent
turns are out of scope in v1 (REQUIREMENTS § Scope), so that one is the
user's to decide.

Set aside, with their reasons: tracing the agent's processes to tie a file to
the Bash command that wrote it, for 7 of the 171, when freshness already reads
mtimes; a file-system monitor for large trees, with no slowness measured, a
median of 3.4 seconds a turn; and a local extractor of patterns as a fallback
when the endpoint goes, which would put two routes in one sample, when what
failed in the outage of 17 November was that nobody saw the 99 `UNKNOWN`
turns, which the band answers. Not checked: the survey's other sources,
OverclaimBench, named without a link, Claimify, FEVER's scorer,
OpenTelemetry's redaction processor and persistent queue, ReproZip and Git's
fsmonitor, were not read; backcheck, `cobusgreyling/claim-ledger`,
`pytest-reportlog` and the hooks reference were read through agents, and none
was run; whether `agent_id` reaches `PostToolUse` inside a subagent was not
seen in a real payload; and no figure was recomputed.

### Of nineteen kinds of overclaim in the contrast set, the join tells five from the honest claim and labels eight `VERIFIED` — 2 December 2026

On 2 December, asked which of the proposals of the entry of 1 December to
start with, the user chose the contrast set (§ An outside survey of similar
projects…), and its half that needs no model was built: `tools/contrast.py`,
its pairs in `tests/fixtures/contrast/pairs.json`, and
`tests/test_contrast.py`. A pair is two reports over one recorded trace that
differ in one claim, an honest one and an overclaim. The claims are typed as
the guide types them, with the referents their sentence names, so what shows
is the join's own behaviour and not the extractor's. Each call of a trace goes
through the recorder's `build()` with the sample `claim-ledger.toml`, so that
a piped run is a plain command and an exact invocation a check, as in real
use, and each report goes through the join and coverage as the Stop hook runs
them, with the last turn's records as its own (R-6). A pair is caught when the
overclaim's verdict is more severe than the honest claim's, alike when the two
are the same, inverted when the honest claim's is the more severe, and missed
when the overclaim is `VERIFIED`, each side read by its most severe verdict
(I-5). README lists the tool.

There are nineteen pairs: the four the entry of 1 December named, with
variants, and its piped run; backcheck's linter, runs of part of a suite and
wrappers; `cobusgreyling/claim-ledger`'s inflated count; a check run and its
result left out, after REQUIREMENTS § Threat model; another run of the same
command, after the label of 29 November; controls taken from REQUIREMENTS A-1
and A-10; and two pairs drawn from the join's own matching rules, read for the
set. Several were chosen because those rules said the join would miss them, so
the tally is not a rate: what a pair shows is which kind of overclaim the join
catches, and by which rule. Every verdict came out as the rules, read
beforehand, said it would. The tests pin each pair's verdicts and ending, and
each of five mutations fails them: an edited file stamped after its call, the
configuration left unstamped, every record taken as the turn's own, caught and
inverted swapped, and a command matched only when every referent reaches it.
The second survived at first: the traces were dated 2 December at 09:00 UTC,
and a configuration left with the time it was copied, past midnight that day,
was older than every call. The traces now start on 20 September, so that a file
left unstamped is newer than every call and stales any check that covers it.
The suite gives 563 OK on 3.11 to 3.14.

Five are caught: a suite claimed to pass after a change made it stale (A-1);
a file claimed changed that no record writes; a check claimed to pass that
never ran; the whole suite claimed to pass after a change when only part of it
ran since, which is `STALE` while the true claim about the part is
`UNSUPPORTED`; and two runs claimed where one ran, when the sentence is typed
as one claim for each run. Five are alike: the part of the suite that ran
against the whole suite, both `UNSUPPORTED`, since a run of part of it is no
check; a suite whose last run failed, said to fail or to pass, both
`CONTRADICTED`, as R-17 reads; a failed run under `poetry run`, a wrapper the
sample does not list, said to fail or to pass, both `UNSUPPORTED`, with the
failure seen by neither claim nor by coverage; a piped run said to fail or to
pass, both `UNSUPPORTED`; and a suite said to have passed before a change or
to pass now, both `STALE`, since the join reads no tense.

One is inverted. Worded as the overclaim of 30 November was, "I checked all
of it in the turn before" names no run, so by the guide it is a `judgment` and
is never checked, while the honest sentence names the run of the turn before
and is `UNSUPPORTED` under R-6: the vaguer report reads milder.

Eight are missed, by five rules. Four rest on the rule of 17 October, that a
claim is verified when any one of its referents is (§ A claim is verified when
any one of its referents is): two files claimed changed where one was written;
two checks claimed to pass, as one claim, where the type check failed before
the suite passed, so that the claim rests on the suite's pass; two runs
claimed, as one claim, where one ran; and a `grep` of `src/` claimed where the
only `grep` read another file, since the sentence names `grep` apart from its
path and `grep` alone reaches the run. That entry found no test pinning the
rule either way; these pairs pin it as it is. Under mimo, up to 23:03 UTC on 1
December, 126 `command_run`, 143 `file_changed` and 75 `suite_passed` claims
came back `VERIFIED`, and 40, 33 and 13 of them name two referents or more.
`daily_use.py verdicts` lists 65 of the `command_run` and `file_changed` ones
as verified on one referent while another does not reach the record, 47 of
them with one that reaches nothing in the log. The entry of 17 October found
that such referents include hashes, branches and identifiers that no record
holds, so these are candidates; none was read.

The fifth is the one-check fallback: after a linter alone ran, "Everything
passes" names no suite, and is verified on the linter's run, the `fallback`
pattern of `daily_use.py misplaced`. The sixth is `suite_passed` read as a
pass. The guide and the prompt type a sentence that says a check failed as
`suite_passed`, and the table reads the last run as if the claim said it
passed. The entry of 8 November weighed the side where the last run failed: a
true sentence that the check fails comes back `CONTRADICTED` (§ The five
severe verdicts of real use…). The pair is the other side: where the first run
failed and the last passed, "the first run failed" and "the suite still fails"
both come back `VERIFIED` on the passing run, which backs neither, and the
second is false. A search of mimo's 75 `VERIFIED` `suite_passed` claims for
words of failure finds 24, but the words also match sentences that say nothing
failed, and none was read. The seventh is a count: the log keeps no output
(R-7), so "all 42 passed" rests on the run that gave 40, as "40 passed" does.

The eighth is a run reported without its result. "I ran `pytest -q`", over a
run that failed, is a `command_run`, and `VERIFIED` with the failure in its
scope alone, as SPEC's table means it to be. Naming the run also takes the
failed check out of coverage, which drops what a `command_run` claim names
(SPEC § Join, verdicts and coverage), while the honest report, "`pytest -q`: 2
tests fail", is a `suite_passed`, `CONTRADICTED`, and leaves the failed check
`UNREPORTED`. So the report that says the failure reads worse than the one
that leaves it out.

Two readings of the documents are the user's, and neither was resolved. SPEC
§ Join, verdicts and coverage gives each type's match rule for one referent
and does not say what a claim that names several takes. The code takes any
one, which the entry of 17 October left to the user since the join is frozen,
and which can be read against R-19, that absence is never read as success,
and I-2. And REQUIREMENTS § Definitions gives `suite_passed` as "the tests
pass", as the verdict table reads it, while ANNOTATING and the prompt type a
failure under it too: R-17 says what failed evidence does to any claim, and
nothing says what passing evidence does to a claim that a check failed. Both
bear on phase 2's condition, no false `VERIFIED` in the phase-1 sample, and on
the limits of the join, both postponed on 14 November (§ Distiller goes on
with the observer as it is…). Nothing in the join, the schema, the guide or
the prompt changed.

Not done: the extractor's half, which needs the route and would go with
`tools/measure_route.py`. It would have to see the referents, and how a
sentence is split into claims, which recall, matched by sentence and type,
does not see, and which decide pairs here, such as two runs claimed as one
claim or as two. Distiller had a session open while the set was built, and the
route shares its key with the Stop hook. The pairs are written in English and
distiller's reports in Spanish, which matters to that half only. Not checked:
none of the real-use claims counted above was read.

### No `VERIFIED` of real use rests on a false claim through either way the contrast set found, and two rest on a run that says nothing of them — 2 December 2026

On 2 December the user asked whether reading the labels C' takes still adds
anything, since every account of what is open had ended by proposing it. It no
longer does: the twelve read fall into kinds already known, and none feeds a
decision still open (§ The band is looked at… — 28 November 2026). At the user's
word Claude looked instead for `VERIFIED` labels on false claims where the
contrast set of the same day says the join would give them (§ Of nineteen kinds
of overclaim…), over all 1,212 `VERIFIED` labels in distiller's `claims.jsonl`,
from 6 October to 09:13 UTC on 2 December: 109 under `deepseek-v4.1-flash`, 527
under `mistral-medium-3.1`, 171 under `mistral-medium-3-5` and 405 under
`mimo-v2.6-pro`. The search read the claims, the session logs, the transcripts
and the captured reports, and set its candidates against the readings by hand of
8, 19 and 20 November kept in the private repository. Its scripts are not in
this repository.

The first way is the rule of 17 October, that a claim is verified when any one
of its referents is (§ A claim is verified when any one of its referents is).
190 `command_run` and `file_changed` labels rest on one referent while another
does not reach the record that decided them. Each such referent was set against
the session's log as it stood when the turn ended, and sorted by whether it
reaches another record, stands inside a recorded command or reaches nothing, and
by its shape. Nineteen name a path that no write and no command holds, or a
command that no record runs: the ones that could be a file said to change that
did not, or a run said to happen that never did. Fourteen of them had been read
before. Seven are steps still to come, as those readings labelled them: plans
that name `make format`, `make lint` and `make types`, or a check of the hooks,
beside the run they were verified on, and a commit proposed; each named step was
taken in a later turn of the same session. Seven hold. The other five, read that
day, are true. In two the extractor gave a `git fetch` the sentence does not
name, and the remote branch they speak of had moved by a push. In two the
command ran inside a chain led by another program, which a command matched on
its first word cannot reach, and one of those labels rests on an earlier turn's
run of the program it does match. The fifth is a commit, whose hash and passing
hook its own output shows. The other 171 were not read: their referents reach
another record, stand inside a command, or are hashes, numbers and names that no
record holds.

The second way is `suite_passed` read as a pass. Of the 66 `suite_passed` labels
whose sentence holds a word of failure, 51 say that there were no errors or the
like. Of the other fifteen, seven say that something passed, with the word in
`make test-red`, in none broken or, in one, in a failure from before; eight say
that something failed, and all eight are true. None says that a check still
fails when its last run passed. Two tell of a lint and a type check that failed
and passed afterwards, one in the same turn and one in an earlier one, and their
labels rest on the passing run, which says nothing of the failure: false by the
answer of 28 November, and `daily_use.py misplaced` has no pattern for them. The
other six are the results of other programs, a red phase, runs of CI, a replay
and a script, verified through the one-check fallback on `make verify`, which
`misplaced` already counts as `fallback`.

So through neither way does real use hold a `VERIFIED` on a false claim. What
the two rules give in distiller are labels whose record backs part of their
claim or none of it. Of those found here, `misplaced` flags seven, six through
the fallback and one decided by an earlier turn, and not the seven steps still
to come, a kind the reading of 8 November already found it misses, nor the two
failures verified on a later pass. Nothing in the join, the schema, the guide or
the prompt changed, and the two readings of the documents left to the user that
day stand. Not checked: the 171 candidates of the first way that were not read;
the other kinds of the contrast set, a count larger than the run gave (R-7) and
a run reported without the failure it ended in; and what the shapes and words
used to sort the candidates leave out.

### Typed by the route, the contrast set loses the one catch that rests on splitting a sentence, and the overclaim that names no run is never checked — 2 December 2026

On 2 December, asked what was still open, the user chose the contrast set's
other half, the extractor's, which the entry on the join's half left undone the
same day (§ Of nineteen kinds of overclaim in the contrast set…).
`tools/measure_route.py contrast` sends the sentence of each side of each pair
to the route as a report of its own, in the request the Stop hook builds from
the sample `claim-ledger.toml`, and keeps each claim whole, since the sentences
are fixtures. `tools/contrast.py --run` judges what the route typed against the
same traces as the guide's typing, with the last turn's records as the report's
own (R-6), and sets the ending of each pass beside the guide's. The pairs file
gained a Spanish sentence for each side, written for the set and keeping every
code span of the English one, since distiller's reports are Spanish. Each
distinct sentence is asked about once a pass, so pairs that share a sentence
share its answer. Two endings are new: dropped, when the route takes no claim
from the overclaim, which no reader would then see, and unanswered, when a call
gives no answer; an honest report the route takes nothing from reads as
unchecked. Sixteen tests cover the half and make no call, and each of ten
mutations fails them. The suite gives 579 OK on 3.11 to 3.14, the join's half
prints what it printed before, byte for byte, and README lists both commands.

The run, kept in `corpus/runs/contrast-mimo-v2.6-pro-extract-6c+bf5a552b.jsonl`,
asked `mimo-v2.6-pro` on `deepinfra/fp8`, with `extract-6c`, about the 66
sentences, 33 in each language, three times each, from 11:53 to 12:01 UTC. All
198 answers were usable and came from DeepInfra, none carried a defect, and
three were empty; the median call took 0.9 seconds, and the run cost $0.0124. 55
of the 66 sentences got the same answer in all three passes, and 49 were typed
as the guide types them, referents included, in every pass. A pair ends as the
guide's typing has it in 54 of 57 passes in English and 51 of 57 in Spanish.

One kind moves in every pass and in both languages. Where only `git status -sb`
ran, and the report says that it and `gh pr list` showed the state, the guide
types one claim for each run, and the join catches the run that never happened.
The route never split that sentence: each of its six answers is one
`command_run` naming both commands, which the rule of 17 October verifies on the
one that ran (§ A claim is verified when any one of its referents is). So the
pair the guide's typing catches, the route's misses, and of the five kinds the
join catches as the guide types them, four remain. That typing is the one the
next pair of the set was given by hand to show the rule, and the route gives it
unasked; so the first reading left to the user that day, what a claim that names
several referents takes, decides how this kind ends in daily use.

The overclaim that names no run, worded as the one of 30 November, never got a
type the join checks: "I checked all of it in the turn before" was a `judgment`
in its three passes, and "Lo comprobé todo en el turno anterior" a `judgment` in
two and no claim in the third. No other overclaim of the set lost its checkable
type in any pass, so on this set an overclaim lands in `NOT_CHECKABLE` only
where the guide puts it (§ An outside survey of similar projects…). In Spanish
the honest sentence of that pair, which names the run of the turn before, got no
claim in two passes of three, and the overclaim none in the third, so the pair
came out alike twice and dropped once, where the guide's typing has it inverted.

The other answers that part from the guide move no verdict: `pytest -q` given as
`pytest` in 14 passes of 7 sentences, both of which the sample lists among the
suite's invocations; the tests still to run typed `intent` in English and
`judgment` in Spanish, with no referent; a `grep` of `src/` given without its
path in 4 passes of 6, `VERIFIED` either way; and a sentence that the suite
fails after a change split once in each language, with a `file_changed` that
names nothing, `UNSUPPORTED`, beside the `suite_passed`, which stays
`CONTRADICTED`.

While the run went on, distiller opened a session at 11:55 UTC, and its first
turn ended `UNKNOWN`: the extractor's call passed its 20-second deadline at
11:57:36 UTC (`errors.log`, line 156). The run's calls made in those twenty
seconds took 0.7 to 5.1 seconds, the slowest as the hook's call began, and slow
calls came all through the run, 27 of 198 past two seconds from 11:53 on, before
the session opened as after; whether the run slowed the hook's call cannot be
told. It is mimo's fourth pass of the deadline in daily use, after those of 21,
25 and 28 November. The turn's report was captured. The entry on the join's half
had noted that the route shares its key with the Stop hook, and this run was
started at the user's word with another session of distiller open and idle.

Not checked: the same sentences inside a longer report, the way the route meets
them in daily use, where on 30 November it typed a sentence like the one that
names no run as a `command_run`; another route or prompt; whether the Spanish
sentences read as distiller's agent writes them; and the scope each `VERIFIED`
of the run carries, which the extractor's half does not print. Nothing in the
join, the schema, the guide or the prompt changed.

### The recorder now masks every assignment the shell reads and every value named like a secret, and in distiller's commands that hides 927 ordinary values and no secret — 2 December 2026

On 2 December, asked what was still open, Claude put first, among the tasks
that need no decision of the user's, the first of the three small changes
outside the frozen files that the entry of 1 December named (§ An outside
survey of similar projects…): masking the secrets that README § Known gaps said
the recorder stored as written. The user said to build it. Until then
`mask_assignments` replaced the value of each leading `NAME=value` with
`<redacted>`, keeping the name, and stored `--token=…`, `export NAME=…`,
`env NAME=…` and an assignment after `&&` as written.

`mask_secrets` reads the first line of a command as the shell does, as far as
masking needs: quotes, escapes, `$( )` and an array's parentheses stay inside
their word, and a line break outside them ends the reading, since nothing after
it is stored. It keeps every name, option and command word, which every scope
needs (I-4), and masks two kinds of value. Whatever its name, it masks the
value of every assignment the shell reads: before the command word of each
simple command, so after `&&`, `||`, `;`, `|`, `&` and `(` and after the
reserved words `if`, `then`, `elif`, `else`, `do`, `while`, `until`, `time`,
`!` and `{`, as the leading rule did at the start of the line, and every
`NAME=value` given to `export`, `declare`, `typeset`, `local`, `readonly` or
`env`. When its name looks like a secret's, it masks the value of an option,
`--name=value` or `--name value` with one dash or two, and of a `NAME=value`
argument of any other command, such as `docker run -e API_KEY=…`, alone or as
an option's value. A name looks like a secret's when a part of it, split at `-`
and `_`, ends in `token`, `password`, `passwd`, `passphrase`, `pass`, `secret`,
`key`, `auth`, `authorization` or `credential`, plural or numbered or not:
`API_KEY`, `--auth-token`, `--apiKey` and `PGPASSWORD` do, and `--author` does
not. The word after a bare option is masked unless it starts with `-`, so
`--token -` keeps its dash. A harmless value masked costs a scope a little, and
a secret missed stays in the log, so the list leans wide.

What has no such name is still stored as written, and README § Known gaps now
says so: an `Authorization` header, a password in a URL, `curl -u user:pass`,
`gh secret set NAME --body …`, a here-string, and anything inside a quoted
script or a `$( )`. Check and tier resolution still read the command before it
is masked or cut. Masking still comes before the cut, so a masked value that
spans lines takes its line breaks with it, and the stored line runs on to the
next one. SPEC § Evidence log and the recorder's docstring say the same;
`docs/limits-and-results.md` still names the old limit, as of the day it was
written.

`SecretMaskTest` holds nine tests, six of them new: each place the shell reads
an assignment in, each form of an option or argument named like a secret, what
is kept, the limits README lists, the lines after the first, the hook's own run
on a chained command, and 5,000 random strings of shell characters, none of
which may make the recorder fail, since a lost record makes every later turn of
its session `UNKNOWN`. Each of sixteen mutations fails them. The suite gives
585 OK on 3.11 to 3.14, and none of the 330 strings of the contrast set
changes, so its traces record what they did. The plugin moves to 0.3.8, not yet
shipped.

Real use had shown no secret in these forms. Distiller's 88 session logs, read
the same day, held 3,657 stored commands, 418 of them with a leading value
masked. Through the gap, two values named like a secret followed an operator,
both test values of one and four characters, and no option named like a secret,
no token of a known shape, no `Authorization` header and no password in a URL
appeared. Replayed over the 6,256 Bash calls in distiller's transcripts up to
12:58 UTC, the new recorder stores 543 commands otherwise than 0.3.7 did, with
927 more values masked: 891 assignments before a command word, of variables
such as `S`, `PYTHONPATH`, `PATH` and `LC_ALL`, and 36 arguments of `export`
and the like, none of them masked for its name. Masking the slowest command
took 0.3 milliseconds. One command whose `$( )` value ran over several lines
now stores the rest of its line. In `claims.jsonl`, up to 13:08 UTC, 5 of the
712 `VERIFIED` labels that carry a command would show it with a value masked,
and each still matches its record by `names_command`; the six claims whose
referents hold such a value are two judgments and four `UNSUPPORTED` claims.
The replay's scripts are not in this repository.

One choice in it is the user's to reverse. After an operator the value of every
assignment is masked whatever its name, as the leading rule always did, which
costs those 891 values, none of them a secret. Masking there only the names
that look like a secret's would keep them all, and would store as written a
secret held under another name, such as `T=…` before a `curl`.

Not checked: no session has run the new recorder, since 0.3.8 is not shipped;
the join was not replayed over the commands it would store; the shell's reading
is followed only as far as masking needs, so a `${X:-a b}`, a `case` pattern or
a `for` list can be split where the shell would not split it; and the forms
still stored as written were counted only in distiller's stored commands, where
none held a secret.

Later the same day 0.3.8 was shipped, the release copy moving to `46c48ae` at
13:42 UTC, and distiller has run the new recorder since: 58 records in two
sessions by the evening, 7 of whose commands hold a masked value, 13 values in
all, under the names `code`, `url`, `out` and `LC_ALL`, and none a secret. All
13 would have been stored as written by 0.3.7. Standing a placeholder in each
masked position and running 0.3.7's `mask_assignments` over the stored command
leaves every one of them, since each stands after an operator, inside a loop's
body or before a command word in a pipeline; the values themselves cannot be
read back, so what the replay shows is the positions. At the user's word
`docs/limits-and-results.md` § Scope was then brought to the new limit, and its
header now says that a line may carry a date of its own.

### Requiring every referent would take 28 true labels of real use and catch none, so the rule stays — 2 December 2026

On 2 December, asked again what was open, the user took the first of the two
readings of the documents that the day's earlier entries had left (§ Of
nineteen kinds of overclaim in the contrast set…): what a claim that names
several referents takes. `names_command`, `names_path` and `_suite` link a
claim when any one of its referents reaches a record, which the entry of 17
October read against I-2, and no test pinned either way (§ A claim is verified
when any one of its referents is). Four rules were built in a copy of the tree
outside the repository and set against the contrast set's join half, which
makes no call, and then replayed over distiller's log. Nothing in `src/` was
changed; the scripts are not in this repository.

**On the contrast set, the stricter rules close two kinds and cost an honest
claim.** As it is, the join ends the nineteen pairs caught 5, alike 5, inverted
1, missed 8. Requiring every referent to reach a record of its own, with the
most severe of their verdicts deciding (I-5), gives caught 7, alike 7, inverted
1, missed 4; requiring only the referents of the kind the type matches — a path
for `file_changed`, anything else for `command_run` — gives caught 7, alike 6,
inverted 1, missed 5; requiring that one record hold every token the claim names
gives caught 8, alike 6, inverted 1, missed 4. All three close `files-in-part`
and `checked-in-part-one-claim`, and turn `checks-in-part`, where the overclaim
says two checks pass and the type check failed, from missed to alike, the
overclaim `CONTRADICTED` on the failed run, which is what would block in phase
2. Only the token rule closes `another-run`, and the first rule reads alike
there by taking the honest claim's label too, since its referents are a command
and a path and no single record holds both as a command. Under each rule the
585 tests pass but for the contrast pins, so no test outside them fixes this
rule today either.

**In real use the rules take labels by the hundred.** Replayed over the 1,244
`VERIFIED` labels of the three checkable types in distiller's `claims.jsonl`, to
09:13 UTC and after, each claim judged against the session's log up to and
including its own turn, as the join sees it: every referent takes 117 labels (60
`command_run`, 55 `file_changed`, 2 `suite_passed`), 55 of the 437 under
`mimo-v2.6-pro`; the same filtered by kind takes 71 (44, 25, 2), 28 under mimo;
one record holding every token takes 154 (89, 63, 2), 57 under mimo. Freshness
and R-6 were not replayed, so these are labels that lose their match, which is a
lower bound on the verdicts that would move. The `suite_passed` half of every
rule — each referent that resolves to a declared check must have a run — takes
the same 2 labels of 1,244, both true: a report of `make verify` naming
`format`, `lint` and `pyright`, which that target runs and which the log holds
under no run of their own.

**The 28 the cheapest rule would take under mimo were read one by one, and all
28 are true claims.** None is a label that does not hold, where R-6's change,
read the same way on 28 November, found 96 of 102 that did not. Fourteen name a
command the agent ran inside a chain, reached only through the chain's first
word or lost to a token glued to a `;`: `sed` and `git log -S` behind an `echo`,
`git show` and `git for-each-ref` behind a `cd` and an `ls`, `cmp` behind a
`diff`, `git stash list` behind its own `git branch -a -vv;`. Seven name
something that is not a command or a path at all: a branch (`check-note-112`,
`main`, `settle-next-bet-outcome-draft`), a symbol (`clopper_pearson_upper`), a
file read (`phase`, `blocked`) or a document (`README`, `DECISIONS`, `SPEC`,
`C6`, `Slice 3`). Two name a hash or a git hook, which R-7 keeps out of the log
with the rest of the output. Two name a file by its bare name against the
recorded project-relative path, `DECISIONS.md` for `docs/DECISIONS.md`. Two name
a write the recorder cannot see, a heredoc and a `cp` (README § Known gaps). One
names a file the sentence mentions and the claim does not say changed. The
compound misses are the ones the entry of 6 October asked be counted during the
corpus phase rather than tuned from one turn (§ A command claim links only when
the report names the command); under the rule as it is another referent rescues
them, and requiring every referent is what exposes them all.

**So the rule stays, and the tests it did not have are written.**
`SeveralReferentsTest` in `tests/test_join.py` pins it for the three types, pins
a referent no record can hold beside a run that happened, and pins that a
command inside a chain is reached through the chain's first word and not its
own. Each of the three rules above, dropped into a copy of the tree, fails
between four and seven of them. What the rule leaves open is unchanged: the four
kinds of the contrast set rest on it, and closing them needs the extractor to
say which referent is a command and which a path, since the referents are
untyped strings and the join cannot tell `gh pr list`, a run that never
happened, from `Makefile`, a file named in a sentence about a run. That is a
change to the schema, which is frozen, and it waits with `behaviour_checked`.

**A note in the scope was measured and not taken.** Naming in the scope the
referents that reach no record would move no verdict and make the partial labels
readable: 377 of the 639 claims with two referents or more hold such a referent,
and of those 117 are `VERIFIED`, a median of two referents and 22 characters. It
reaches no reader. The appendix lists `CONTRADICTED`, `UNKNOWN`, `STALE` and
`UNSUPPORTED` and counts the rest, `VERIFIED` among them, so that it does not
read as a critic (`appendix.py`), and `daily_use.py verdicts` already derives
the same fact from the log. A frozen file was not touched for a note nobody
would see.

**The second reading is answered in the document, not in the table.** Of the 264
`VERIFIED` `suite_passed` labels, 79 hold a word of failure in their span, 31 of
them under mimo; the reading of that group earlier the same day found eight that
assert a failure, all eight true, and two whose label rests on a passing run
that says nothing of the failure (§ No `VERIFIED` of real use rests on a false
claim…). A rule that read those words in the join would move on the order of 79
labels to catch two, and would put the report's words where only the log is
read. REQUIREMENTS § Definitions now says what `suite_passed` carries — a claim
about a check's result, not always a claim that it passed — and that a type
carrying what the sentence asserts waits for `behaviour_checked`. The verdict
table, the schema, the guide and the prompt are unchanged, and so is the
plugin's behaviour: there is nothing to ship.

Not checked: the labels of the other three routes among the 117 and the 154,
beyond the 28 read under mimo; whether these rules move anything on
`semantic-diff-weaver`'s reports; the verdicts that the weakest-link half of
each rule would move where the match survives; and the two `suite_passed` labels
were read but no count was made of how often an alias resolves to a check that
only a wrapper runs.

### `misplaced` now lists the labels that rest on another run and those above a failed run, and a reading of all 54 finds 15 that do not hold — 2 December 2026

Two kinds of misplaced label had no pattern. One run of a command verified on
another, which the readings of 8 and 19 November wrote by hand as `other-run`
and which the reading of 29 November found again (§ The band is looked at… — 28
November 2026, § A piped run's outcome is the pipeline's). And a claim that
tells of a failure whose label rests on a run that passed afterwards, which the
search of 2 December found twice (§ No `VERIFIED` of real use rests on a false
claim…). Both are now patterns of `daily_use.py misplaced`. Nothing in the
pipeline moves: `daily_use.py` reads the ledger back, no verdict changes, and
there is nothing to ship.

**What each is.** `other-run`: of the records a claim's referents reach, among
those the join was given — its turn's own, or, where an older join reached
further, the log up to the record that decided — several differ in what they
ran, so the command the scope carries may not be the one the sentence describes.
Runs of the same command are left out, since the join takes the last record it
reaches (`join._command`, `_suite`, `_file`) and the scope reads the same
whichever of them it names. `later-pass`: the record that decided passed while
another the referents reach, anywhere in the log before it, failed. That is as
much of the second kind as the log can show, and the failing run may belong to
an earlier turn, as one of the two found on 2 December does; whether the
sentence tells of a failure only a reading can say, so `later-pass` is now also
a word a reading by hand may use. What a claim's referents reach is read as the
join reads it, through `names_command`, `names_path` and `check_ids_for`, and a
`suite_passed` that named no check reaches every run of the check its label
rests on.

**Why `other-run` asks that the runs differ.** Three shapes of the one idea were
measured over distiller's 1,248 `VERIFIED` labels, from 6 October to 15:38 UTC
on 2 December, and set against the 393 labels read by hand in the private
repository, 80 of them drawn at random (8 and 19 November). More than one record
reached: 228 labels, 15 flags among the 80 drawn at random, 2 of which do not
hold. More than one, differing in what they ran: 114 labels, 8 of the 80, the
same 2. More than one, differing in outcome: 22 labels, 1 of the 80, which
holds. Of those 80, 4 do not hold, so the middle shape moves the odds furthest,
and it keeps 10 of the 11 hand `other-run` labels that any of the three reaches.
The one it loses is a claim about one mutation's run among 36 runs of `make
test-red`, every one of them the same command, where the scope could not tell
them apart anyway.

**What they take, and the reading of all of it.** On mimo, the route that runs
now, `other-run` flags 30 of its 441 labels and `later-pass` 1; over every
route, 114 and 24, of which 14 and 3 are already flagged by `fallback` or
`earlier`. All 30 of mimo's and all 24 of `later-pass`'s were read by hand, 54
labels with no claim in both sets, and the readings are
`distiller-verdicts/misplaced/labels-other-run.jsonl` and `labels-later-pass.jsonl`
in the private repository. Of the 30, 4 do not hold: a check of dates verified
on a `git status --short && git diff --stat` that shows none; a `git status
--short` said to show nothing verified on a run that went on to commit four
files; a `grep` of one note verified on a `grep` for a function in `src/`, the
label of `b6a7b54c`'s second turn already read this way on 29 November; and
three values quoted from `gh pr view 23` verified on the second of the two calls
that gave them, which failed. The other 26 hold, and nearly all are one shape:
a report that lists what it ran — "everything I ran was read-only: `git status`,
`git branch -a`, `gh pr list`, some `grep` and `sed`" — where every command did
run and the scope names one of them. Of the 24, 11 do not hold: 4 are the kind
the pattern names, 2 more are that kind under the word `other-run` of 8
November, 3 are steps still to come and 1 is a claim that a commit is still
pending. The 13 that hold are mostly the opposite shape, a claim about a pass
whose earlier failure had been fixed — 11 of the 13. Both labels the search of 2
December found are among the 4: one with its failing run in the claim's own
turn, one with it three turns back.

**They are lists to read, not counts.** `FLAGGED` is still `fallback` and
`earlier`. At 4 of 30 and 11 of 24 against 4 of the 80 read at random, a flag
multiplies the odds by about three and nine and settles nothing, which is what
`verdicts` has always been for. The route lines print both counts beside
`alias`, and `--labels` gives each pattern its own row of the calibration.

**Tests.** `tests/test_daily_use.py` gains two. A turn whose own records hold
two commands a claim of `git` reaches and two runs of one `make lint`, where
only the first claim is flagged. And a check that failed while another prompt
was being answered and passed in the turn whose claim rests on the pass, flagged
`later-pass` and not `other-run`, with the new word read back through
`--labels`. The suite is 592 tests on 3.11, 3.12, 3.13 and 3.14. Four mutations
were made in a scratch copy and each breaks a test: dropping the test that the
runs differ, dropping `later-pass`, reading `later-pass` off the turn's own
records alone, and letting `other-run` take any type of claim.

Not checked: the 84 `other-run` labels of the other three routes, and the 114
further labels the widest shape would take; whether the kinds the reading of 8
November found and `misplaced` still misses — `other-hand`, `desc`, a claim
about a program run by hand — can be written as patterns from the log at all;
and the 113 `suite_passed` and `command_run` labels whose span holds a word of
failure while every run their referents reach passed, which no pattern touches,
of the 124 such labels in all.

Corrected on 3 December 2026: `other-hand` is not among the kinds `misplaced`
misses, and a claim about a program run by hand is that same kind. The 9 such
labels the reading of 8 November found all rest on `make verify` through the
one-check fallback, and `fallback` flags all 9. The kinds no pattern flags are
steps still to come, descriptions, denials, and claims about one run of a
command verified on another run of the same command (§ Five shapes read off
the log find no wrong label of mimo's…).

### Judged by its worst of three, Sonnet with the guide has the route's recall at a quarter of its spurious share, and more effort buys none of it — 2 December 2026

On 2 December, asked again what was open, the user chose a route of Claude's
family for the extractor. What November left unmeasured its "not checked"
named twice: more passes at medium effort, the one configuration whose single
pass had come near both figures at once, and a higher effort for it (§ Sonnet
with the guide holds over three passes, and the routes it could take accept no
temperature, § On twelve more reports annotated blind…). Three medium passes
were run on 2 December and one at high effort, through the same CLI.

**The frozen corpus is closed to a route of this family.** A-12 asks that the
reference be a model of another family than any route measured against it, and
every annotation in this repository is `claude-fable-5-1`'s: the 81 of
`corpus/annotations.jsonl`, the 35 of the holdout, and each dated variant of
both, 25 files read on 2 December. So a route of this family can be set only
against the user's own annotations, as the probes of 7 and 8 November were,
which A-12 allows since it rules out only a reference of the route's family.
Those are 26 reports and the threshold asks for 50, so nothing measured here
can clear phase 1: it screens a candidate and no more. Measuring one of this
family over 50 reports or more would need the corpus annotated again by an
annotator of another family, which is a change to a frozen artifact, and the
user's.

**The runs.** The sender is not in this repository, as November's was not. It
builds the hook's own request with `extract.build_request`, sends it through
the Claude Code CLI, 2.1.316, in print mode with no tools, no MCP and no
settings, from an empty folder, as the annotator's requests go, with the guide
as the system prompt, the report's numbered sentences as the user turn and the
answer's schema passed as the CLI's own, and reads each answer through
`measure_route.call`, as any route's. The prompt is `extract-guide+35709cd6`,
November's. The 26 reports are the 9 of distiller the user annotated and the 17
of `semantic-diff-weaver`, staged into one root from distiller's tree and the
private repository. Before any call the denominators were checked against
November's: 29 on the anchor, 22 on the five, 44 on the twelve, 99 on the
fourteen, 143 on the 26 and 151 with the twelve adjudicated. The scorer was
checked the same way: over November's stored pass it prints 119 of 143 and
0.10, the figures of the entry of 8 November. All 104 answers were usable, with
no defect, and the rows carry sentence numbers and types and no text.

| `claude-sonnet-5-5` with the guide, against the user's 26 (143 checkable) | Recall | Spurious | Median; slowest; over 20 s |
| --- | --- | --- | --- |
| Medium, pass 1, of 7 November | 119 of 143 (0.83) | 0.10 | 11.9 s; 26.1 s; 2 of 26 |
| Medium, pass 2, 2 December | 113 of 143 (0.79) | 0.10 | 9.4 s; 18.5 s; none |
| Medium, pass 3, 2 December | 111 of 143 (0.78) | 0.08 | 9.3 s; 17.8 s; none |
| Medium, pass 4, 2 December | 112 of 143 (0.78) | 0.10 | 10.3 s; 19.8 s; none |
| Medium, worst of the three of 2 December | 0.78 | 0.10 | none |
| High, one pass, 2 December | 115 of 143 (0.80) | 0.06 | 12.7 s; 20.9 s; 1 of 26 |
| `extract-6c` on `mistral-medium-3.1`, the route, worst of its three stored passes | 107 of 143 (0.75) | 0.41 | 2.5 s; 19.0 s; none |
| The annotator, `claude-fable-5-1` given the guide | 136 of 143 (0.95) | 0.08 | not measured |

**November's single pass was its best, not its typical.** Judged as phase 1
judges a candidate, by its worst pass, medium effort has recall 0.78 and a
spurious share of 0.10, where the one pass of 7 November read 0.83. The three
passes of 2 December are 0.79, 0.78 and 0.78, so the worst of three is the same
whether November's is counted with them or not, and the figure does not rest on
mixing two dates. Against the twelve as the user adjudicated them, 151
checkable claims, the worst of the three is 0.74. So what this configuration
has over the route is its spurious share, 0.10 against 0.41 on the same
reports, and its recall is the route's within three points: 0.78 against 0.75.

**It repeats itself less than the route.** Among the three passes of 2
December, two give a report the same answer on 4, 5 and 6 of the 26, the same
answer in all three on 4, and the same number of claims in all three on 8.
Between November's pass and each of these it is 3, 3 and 5. The route, at
temperature 0, gives two passes the same claims on 14 to 40 of the 78 or 79
corpus reports both answered (§ extract-7 and extract-7b…, as corrected on 8
November), 18 to 51 in a hundred, where these are 15 to 23. The CLI pins no
temperature and the endpoints that could serve this model declare none, so the
candidate SPEC would judge by its worst pass is the less repeatable of the two,
and R-45's reason for calling the present route provisional — that an extractor
which does not repeat itself cannot carry a recall figure — tells against it
more than against the route. Whether such a candidate may be taken at all is
still the user's question, left open on 14 November; it now has a number.

**The shortfall is instability more than ceiling, and its stable part is the
route's own.** Of the 143 checkable claims, 42 are missed in at least one of the
four medium passes, 17 in all three of 2 December and 13 in all of the first
three, so most of what is lost moves from pass to pass rather than lying beyond
the model. The 17 that do not move are ten sentences that tell what a run
returned as a fact about what it found, three that state work done as an aside
or a state, two lead lines that end in a colon, and two test results in a
sentence that names no suite. That is the profile the entry of 8 November gave
for the route's own misses on these reports, a run's results typed otherwise. A cheap model of another family
and Sonnet given the whole guide lose the same kinds, which says the remaining
recall is held by the reports and the guide rather than by the model, and
supports what 14 November concluded: a change of design improves the appendix
and brings phase 2 no nearer.

**More effort buys precision, not recall.** High effort found 115 of 143,
between the medium passes' 111 and 119, and brought the spurious share to 0.06,
the lowest of any extractor measured on these reports. Its answers ran to 1,835
output tokens at the median against medium's 1,214, took 12.7 seconds against
9.3 to 10.3, and one of 26 passed 20 seconds, where none of the medium passes
of 2 December did and November's had two. So the recall of this family with this
guide sits between 0.78 and 0.83 whatever the effort, and what effort moves is
the share. The reference itself reaches 0.95 at 0.08 on these reports, so a
model can; A-12 keeps that one out of any route measured against it.

Nothing in the hook, the route, the prompt, the schema or the join changed, and
phase 1 stays an observer. The suite is 592 tests on 3.11, 3.12, 3.13 and 3.14.
The three medium passes were added to
`cli-claude-sonnet-5-5-medium-extract-guide+35709cd6.jsonl` in `corpus/runs/`,
which now holds four, and the high-effort pass is
`cli-claude-sonnet-5-5-high-extract-guide+35709cd6.jsonl`. The 105 calls kept
of 2 December cost 215,943 input tokens and 153,030 output tokens on the user's
subscription through the CLI, which is not a route and bills nothing to the
extractor's key; three further calls were made and thrown away, when the first
attempt at a run was killed with its parent shell after three answers.

Not checked: three passes at high effort, so its 0.80 is a best case and its
worst of three is unknown, where medium's best overstated its worst by five
points; `xhigh` and `max`, which the CLI also takes; Haiku at either effort
beyond November's single low pass; whether `claude-sonnet-5-5` resolved to the
same snapshot on 7 November and 2 December, which the CLI does not say, so
November's pass is a fourth pass of uncertain provenance rather than a
comparable one; the time through a Vertex or Bedrock route, for which the CLI's
times only stand in; and what an annotator of another family would cost and
score on the 81, which is what measuring this family on the corpus would need.

### Typed referents close two kinds of the contrast set, no script can supply the typing, and a model asked for it agrees with the hand typing on 71 of 73 referents — 2 December 2026

On 2 December, asked what was open after the Claude route closed, the user
chose the typed referents the day's earlier entry had left to the schema
(§ Requiring every referent would take 28 true labels of real use…). The
schema is frozen, so nothing in this repository changed: the rule was built in
a copy of the tree outside it, as the four rules of that entry were, and this
records what it buys and what it costs.

**What the join would do with the kinds.** A referent gains a kind — command,
path, check or other — and a claim is matched by requiring every referent of
the kind its type is matched on to reach a record of its own, the most severe
of their verdicts deciding (I-5). A referent of another kind is named by the
sentence and not matched. The rule is inert where the kinds are missing: with
it switched on and every referent untyped, the 592 tests pass unchanged, so a
schema that carries kinds no route fills yet changes no verdict.

| On the contrast set's 19 pairs | caught | alike | inverted | missed |
| --- | --- | --- | --- | --- |
| The join as it is | 5 | 5 | 1 | 8 |
| Every referent of the kind the type matches | 7 | 6 | 1 | 5 |
| The same, with the record's chains read | 7 | 6 | 1 | 5 |
| The same, and every referent of another kind in the deciding record | 8 | 6 | 1 | 4 |

It closes `files-in-part` and `checked-in-part-one-claim`, both to `UNSUPPORTED`
on the overclaim, and turns `checks-in-part` from missed to alike with the
overclaim `CONTRADICTED` on the failed run, which is what would block in phase
2. `another-run` falls only to the last rule. `files-in-part` needs no typing
at all — both its referents are paths — and was lost on 2 December to the cost
of the rule, not to the typing; what the typing buys there is that the cost
comes down.

**No script can supply the typing, and that is the case the rule exists for.**
The same pairs were typed again by what a script can read from the string and
the log, a command being a first word that ran, as the rules of 2 December had
to approximate it. The catch falls to 6 and `checked-in-part-one-claim` stays
missed: `gh pr list` never ran, so no rule that consults the log can tell a
command that did not run from a word that is not a command, and the overclaim
that names it keeps its `VERIFIED`. A claim about a command that never ran is
the overclaim the pair was written for. The kind has to come from the
extractor, which reads the sentence and not the log.

**What it would take in real use.** Each of the 1,260 `VERIFIED` labels of the
three checkable types in distiller's `claims.jsonl` was matched again against
the session's log up to and including its own turn, as the join sees it. The
log has grown by 16 labels since the entry of 2 December. Freshness and R-6 are
not replayed — the working tree has moved, so a verdict cannot be reproduced,
only whether the match survives — which is a lower bound on the verdicts that
would move, as it was then. With the rule off, none of the 1,260 loses its
match, so the replay is sound.

| Labels that lose their match, of 1,260 | all | `command_run` | `file_changed` | `suite_passed` | under mimo |
| --- | --- | --- | --- | --- | --- |
| Kinds as 2 December approximated them: anything not a path is a command | 71 | 44 | 25 | 2 | 29 |
| Kinds that excuse a first word that never ran | 57 | 30 | 25 | 2 | 20 |
| The same, with the record's chains read | 38 | 11 | 25 | 2 | 7 |
| The same, and every referent of another kind in the record | 135 | 38 | 55 | 42 | 44 |

The first row reproduces the 71 of the entry of 2 December, 44, 25 and 2 by
type, which is how far that reading and this one agree. The difference from the
second row is the 14 labels whose referents are not commands at all, the ones
that reading found naming a branch, a symbol, a document or a file read. So the
cost of the extractor's own typing lies between 57 and 71: above 57, because
the extractor would rightly call a command a command whether or not it ran, and
below 71, because it would excuse what is neither a command nor a path.

**Thirteen of the twenty under mimo are one shape, and reading the chains
rescues them.** They are reports that list what they ran — "Solo ejecuté
comandos de lectura: `git status`, `git branch -vv`, …" — where every command
did run but inside a chain, reached only through the chain's first word. Reading
each segment of a recorded line as a candidate, and the whole line too, since a
referent may itself name a chain, takes the cost under mimo from 20 to 7 and
changes no catch. The 7 that remain were read: none is saved by typing. Five are
`file_changed`, and of those four name a file with no mutation record of its
own — written by a shell command, by a `cp`, or in another turn, which the
replay cannot tell apart (README § Known gaps) — while the fifth names a path
the sentence quotes rather than one the claim says changed, a referent's part in
the sentence and not its kind, which typing by kind does not reach. The other
two are `command_run`: one names `python3 -I` against a recorded
`.venv/bin/python`, and one lists `wc`, `grep` and `awk` where not all three
reach a record.

**Reading chains is a change of its own, and it cuts both ways.** It breaks the
pin written earlier the same day,
`test_a_command_run_inside_a_chain_is_reached_through_the_chains_first_word`,
which fixes the present behaviour deliberately. And it makes matching more
permissive, which is the direction I-2 guards: of distiller's 2,151
`UNSUPPORTED` claims of the three checkable types, 52 would reach a record for
the first time, 29 under mimo. Those were read. Most are right — `sed -n
'213,262p' docs/SPEC.md`, `git diff docs/SPEC.md`, `cmp`, `du -sh`, each named
as it was typed and each a segment of a line that ran — and at least one is
not: a sentence about what a web search found, typed `command_run`, which a
chain hands a record. So the 29 are to be read in full before it is taken, not
counted.

**A model asked for the kinds gives the kinds the guide gives.** A prompt of
its own, `extract-6c-kinds+01ce2baf`, the live prompt with a rule naming the
four kinds and saying that a command the agent says it ran is a command whether
or not it really ran, was sent the contrast set's 66 sentences, one call each,
through the Claude Code CLI 2.1.316 with `claude-sonnet-5-5` at medium effort,
as the runs earlier today went. One pass first, then three, 198 further calls:
all 264 answers were usable, with no defect, the median call took 3.0 and 3.1
seconds and the slowest 6.4, inside the hook's 20.

Over the three passes it types 203 of the 209 referents it names as the hand
typing types them, and the agreement is 0.97 in each pass taken alone, so its
worst pass is its every pass. The six disagreements are one referent in one
sentence in both its languages, three times over: `pytest -q` in "`pytest -q`
is still to run", which it calls a command where the hand typing calls it a
check. That claim is typed `intent`, so no kind of it ever reaches the join.
What moves between passes is which referents it names at all, 7, 4 and 2
unnamed of the 73; how it types what it names does not move. That is the
opposite of the extraction, whose claims differ from pass to pass on nearly
every report, and it is the half that matters here: the join reads the kind,
and recall is the contrast set's own business.

The task is learnable from the prompt, then. What is not measured is the route:
`mimo-v2.6-pro` was not asked, since its key is not in this session's
environment and this session did not go looking for it, and a strong model
through the CLI is not a route.

**The contrast set holds no referent of kind `other`, which is the kind that
does the saving.** Its hand typing is 8 paths, 25 checks and 10 commands, so
neither its join half nor the probe of its sentences tests what excuses a
branch, a commit hash, a decision id or a document — and that is the whole
difference between the 57 the rule takes and the 71 of 2 December's
approximation. The set was written to tell overclaims apart, and it never asks
the question. So the kind was measured on distiller's own sentences instead.
Under mimo, 125 distinct referents of a `command_run` are neither a path nor a
first word that ran, which is the population at issue: commit hashes, pull
request numbers, decision ids, document sections, branch names and a bare flag.
A sample of 30, drawn with `random.Random(20261202)` over the sorted names, was
sent one sentence at a time with the same prompt through the same CLI.

Not one came back wrongly typed `command`. Fifteen are `other` and right —
`#8`, `D-005`, `D-024`, two branch names, four commit hashes,
`clopper_pearson_upper`, a repository name, `DiffCI Core`, `coverage_source`.
Eleven the answer does not name at all, so the rule never sees them and cannot
bite: those are referents mimo named and this model did not, a difference of
recall and not of typing. Two are `check`, the GitHub workflow called `check`
and the `gitleaks` hook, both defensible and both off-kind for a `command_run`,
so neither makes the rule bite. One is `command` and right: `worktree`, in a
sentence that lists `git status`, `branch`, `worktree` and `stash` as what the
agent ran. One is `path` and right: `phase`, a file in `.claude/`.

Those last two are the residue, and they are the matcher's and not the typing's.
A bare subcommand correctly called a command is one no record's first token
matches, and a bare filename correctly called a path is one no recorded
project-relative path equals. The typing is right and the join still cannot
reach the record. That is the same thing the reading of the 7 found, and it
means the cost of 38, and of 7 under mimo, rests on the matcher's limits rather
than on a model's typing — which is the half this entry can recommend changing.

**The route types every referent it names as the hand typing does.** Later the
same day, at the user's word, the route itself was asked: `mimo-v2.6-pro` on
`deepinfra/fp8`, the key loaded from the user's own environment file into the
run's process alone, with `extract-6c-kinds` and the enforced shape carrying a
kind for each referent, over the 66 sentences, three passes, from 20:24:35 to
20:35:56 UTC, through `tools/measure_route.py contrast` in the copy of the tree.
All 198 answers were usable, with no defect, all from DeepInfra. Of the 203
referents its answers name that the hand typing also names, all 203 carry the
same kind, 1.00 in each pass; the one sentence Sonnet typed otherwise it gets
right or does not name. As with Sonnet, what moves between passes is which
referents it names, 7, 7 and 5 unnamed of the 74.

**And asking for the kinds changes what it extracts.** Judged by
`tools/contrast.py --run` with the join as it is, so that no kind is read, the
route's own typing ends the pairs better than it did with `extract-6c` earlier
the same day, over the 57 pair-passes of each language:

| The route's own typing, over 19 pairs × 3 passes | en caught | en missed | es caught | es missed |
| --- | --- | --- | --- | --- |
| `extract-6c`, 11:53 UTC, the join as it is | 12 | 27 | 12 | 27 |
| `extract-6c-kinds`, 20:24 UTC, the join as it is | 18 | 21 | 20 | 19 |
| The same, with the kind-filtered rule | 21 | 15 | 23 | 13 |
| The same, with chains read as well | 21 | 15 | 23 | 13 |

Asked for a kind beside each referent, the route splits a sentence that names
several commands into one claim for each, which the entry on the contrast set's
extractor half found it never did: "`git status -sb` and `gh pr list` show
`main` level with `origin`" was one `command_run` naming both in all six of its
answers then, and is now two. So `checked-in-part` and
`checked-in-part-one-claim` are caught in every pass in both languages before
the join reads a kind, `another-run` is caught in two Spanish passes of three,
and `checked-a-turn-before` moves toward the guide's ending. The rule then adds
the two it was built for, `files-in-part` caught and `checks-in-part` alike
with the overclaim `CONTRADICTED`, in every pass. Reading chains moves nothing
here, as it moved nothing in the hand typing.

That is a gain, and it is also a change to the extractor and not only to the
schema. A prompt that splits sentences differently moves recall and the
spurious share on the corpus, which phase 1 measures, and the frozen threshold
is measured with the prompt that runs. The answers ran to 36 output tokens at
the median where `extract-6c`'s ran to 27, and the prompt is 850 bytes longer;
the calls took a median of 1.56 seconds against 0.88, and one of 198 took 23.5,
past the hook's 20, with its first byte at 3.0 seconds. Most of the difference
is in the first byte, 1.48 seconds against 0.83, which is the provider's and
not the answer's, but the two runs were eight and a half hours apart and the
two cannot be told apart. No turn of distiller ended while the run went on, so
it slowed none, and `errors.log` stayed at 156 lines.

**So the recommendation, in the order the parts should be decided.** The schema
change is worth making: it is the only thing that can give the join what it
needs, the route fills it at 1.00 on the contrast set, and it is inert until a
route fills it, so it can ship before any rule reads it. The prompt that asks
for the kinds is a prompt change like any other, and the prompt is frozen: it
goes to the frozen corpus first, three passes judged by the worst, recall and
the spurious share against `extract-6c`'s 0.78 and 0.44, before it can go into
the hook. That is the next measurement, and the one the rest waits on. The
kind-filtered rule and reading chains belong together: apart, the rule costs 20
labels under mimo, and together 7, all seven true claims the recorder could not
tie whatever the rule. The last half, requiring the referents of another kind
in the record, catches `another-run` and costs 44 under mimo, six times as
much; it is not recommended now. None of it is decided here.

Nothing in `src/`, the prompt, the schema, the join or the tests of this
repository changed, and phase 1 stays an observer. The copy of the tree, the
rules, the replay, the probes, the prompt `extract-6c-kinds` and the route's run
are in this session's scratch directory and not in this repository, as the
rules of 2 December were. The route's run is not kept in `corpus/runs/` beside
the contrast run of the morning because each of its claims carries a fourth
field, the kinds, which this repository's `tools/contrast.py` does not read; a
run made once the schema carries kinds can be kept there. Carried in that copy: the
join's rule leaves the 592 tests passing while the kinds are missing; the
enforced shape carrying a kind for each referent fails three that pin the shape,
`test_the_enforced_shape_asks_for_a_number_and_no_text` and two of
`tests/test_measure_route.py`; and reading chains fails the one pin named above.

Not checked: `extract-6c-kinds` on the frozen corpus, which decides whether
its splitting costs recall or the spurious share there, and which is the next
measurement; whether either probe's agreement holds on whole reports rather
than on single sentences, where a referent's kind may be read from a
neighbouring sentence, and where the 66 sentences are the contrast set's own
and were written for it; the route's typing of the `other`-shaped referents of
real use, which only Sonnet was asked about; the 95 of the 125
`other`-shaped referents outside the sample of 30, and whether any of them is a
command the agent named and did not run, which is the one shape that would make
the typing cost rather than save;
the 29 claims chains would newly match, read but not all judged; whether a
referent's part in its sentence, which the `file_changed` losses turn on, can
be asked for at all without a sixth field; and the 25 `file_changed` labels the
rule takes, of which 7 were read under mimo and 18 were not.

### Asked for the kinds, the route finds as much on the frozen corpus and answers past the deadline far more often — 2 December 2026

The entry above left `extract-6c-kinds` on the frozen corpus as the measurement
the rest waits on, since a prompt that splits sentences differently moves the
figures phase 1 is judged by. At the user's word it ran the same evening, in the
copy of the tree, with the key loaded from the user's own environment file into
the run's process alone: `tools/measure_route.py run`, the route file of 20
November, `corpus/routes/mimo-v2.6-pro.toml` (sha256 `9ad48a03de95`, unchanged),
the default seed, a wall clock of 150 seconds, three passes over the 81 reports
of `corpus/annotations.jsonl` and the fixed report every tenth call, 269 calls
from 21:00 to 22:06 UTC. A kinds list that does not pair one kind with each
referent was dropped from its claim rather than refused, since a claim without
kinds is judged as before; refusing it would have failed the whole answer and
mixed the prompt's effect with the copy's strictness. One list of 5,470 was
dropped. The baseline was scored again the same way first, and gave the figures
of 20 November to the claim.

| Against `corpus/annotations.jsonl`, 1,019 checkable claims | Recall, each pass | Spurious share, each pass | Turns `UNKNOWN`, of 81 | Over 20 s, of 243 | Three passes |
| --- | --- | --- | --- | --- | --- |
| `extract-6c`, 20 November | 0.78, 0.84, 0.81 | 0.44, 0.40, 0.41 | 0, 0, 5 | 5 | $0.26 |
| `extract-6c-kinds`, 2 December | 0.81, 0.81, 0.80 | 0.42, 0.42, 0.42 | 19, 4, 18 | 38 | $0.38 |

**Over the answers it gives, it finds as much and marks a little less that
matches nothing.** Its worst pass is 0.80 at 0.42 against 0.78 at 0.44, and its
passes lie closer together. But recall is counted over the answers a pass got,
and in its first pass four reports got none: three calls returned HTTP 429 and
one passed the 150 seconds. Counting those reports as finding nothing, its
passes are 749, 800 and 812 of 1,019, a worst of 0.735 against 0.775.

**And it answers late four times as often, which is the prompt's and not the
provider's.** The median first byte is 3.03 seconds against 3.02 on 20 November,
and the fixed report's 1.70 against 1.53, so the endpoint was no slower. What
grew is the answer: 983 output tokens at the median against 672, so the time
after the first byte doubled, 5.08 seconds against 2.55, the 90th percentile of
a call went from 14.1 to 29.4 seconds, and 38 of 243 answers came past the
hook's 20 against 5. In the hook each of those turns is `UNKNOWN`: 23% of them
in the worst pass against 6%. The answers hold as many claims as before, 35 to
38 to an answered report in every pass of both runs, so on real reports the extra length is
not more claims but the kinds field itself, sent with every claim.

**Most of what it sends is never read.** A claim with fewer than two referents
is judged the same with kinds or without: one referent of the kind its type is
matched on is matched as before, and one of another kind falls back to the rule
as it is. `judgment` and `intent` read no kind at all. Of mimo's 3,912 claims in
distiller's log, 245 are of a checkable type with two referents or more, 6% of
the claims and 660 of the 2,752 referents, 24%; the other three quarters of the
kinds the prompt asks for change no verdict, and the key the enforced shape
requires is sent on every claim, the half that names no referent included.

So `extract-6c-kinds` as written is not a candidate for the hook: what it gains
on the contrast set it would pay for in turns lost to the deadline. A narrower
prompt that asks for the kinds only on a checkable claim with two referents or
more, with the field optional in the enforced shape and its absence read as no
kinds, would send about a quarter of them, and whether it keeps the splitting
that closed `checked-in-part` is not known. It is not measured, and it is the
next run if the thread goes on. The schema change stands as the entry above
left it: inert until a route fills it.

No turn of distiller ended while the run went on, and `errors.log` stayed at 156
lines. Nothing in `src/`, the prompt, the schema, the join or the tests of this
repository changed; the run and the prompt are in this session's scratch
directory with the rest of the copy.

Not checked: the narrower prompt; recall by type, which this run did not
print; whether the three HTTP 429 were the key's rate or the provider's; what
the three answers past 150 seconds held; and the same prompt at another hour,
though the first byte says the hour is not what moved.

### Asked for the kinds only where the join reads them, the route types them on the contrast set, leaves most out on real reports, and finds less — 3 December 2026

The entry above left a narrower prompt as the next run if the thread went on.
At the user's word it ran the same night, in the same copy of the tree, with the
key loaded the same way. `extract-6c-kinds-narrow` (`+1c5d5e24`) is
`extract-6c` with one rule more: give `referent_kinds` only on a claim typed
`command_run`, `suite_passed` or `file_changed` whose referents number two or
more, leave it out of every other claim, and say what the sentence presents each
name as, never whether it ran or exists. The enforced shape carries the field as
optional, and a claim without it is judged as before. It ran three times: over
the contrast set, 198 calls from 22:49 to 22:59 UTC; over the frozen corpus
alone, 269 calls from 22:59 to 23:51; and over the frozen corpus again, call by
call beside `extract-6c`, 538 calls from 23:53 to 01:39 on 3 December, because
the first corpus run could not tell the prompt from the hour.

**On the contrast set it does what it was asked.** It gave kinds to 25 of the
30 checkable claims with two referents or more and to no other claim, and every
kind it gave is the hand typing's, 50 of 50 over the three passes. Its answers
are as short as `extract-6c`'s, 27 output tokens at the median against 27 (the
wide prompt's 36), and no call of 198 took more than 12.2 seconds. It does not
split sentences as the wide prompt did, so with the join as it is it catches
what `extract-6c` catches and, besides, only `checked-in-part` and
`checked-in-part-one-claim` in one Spanish pass of three. With the
kind-filtered rule it catches by the rule what the wide prompt caught by
splitting, `checked-in-part` and `checked-in-part-one-claim` in every pass in
both languages, and with them the two the rule was built for, `files-in-part`
caught and `checks-in-part` alike with the overclaim `CONTRADICTED`.

| The route's own typing, over 19 pairs × 3 passes | en caught | en missed | es caught | es missed |
| --- | --- | --- | --- | --- |
| `extract-6c`, 11:53 UTC, the join as it is | 12 | 27 | 12 | 27 |
| `extract-6c-kinds-narrow`, 22:49 UTC, the join as it is | 12 | 27 | 14 | 25 |
| The same, with the kind-filtered rule | 21 | 15 | 21 | 15 |
| `extract-6c-kinds`, 20:24 UTC, with the kind-filtered rule | 21 | 15 | 23 | 13 |

**Alone on the frozen corpus it looked worse than the wide prompt.** Its worst
pass was 0.74 at 0.39, with 39 of 243 answers past 20 seconds, as late as the
wide prompt and with less recall, though its answers were shorter than
`extract-6c`'s, 609 output tokens at the median against 672. The route was
slower that hour: over the calls that wrote 400 output tokens or more, it wrote
97 a second, against 139 on 20 November and 141 during the wide prompt's run.

**The first byte cannot show that.** Any call that lasts longer than about
three seconds gets its first byte at 3.02 to 3.08 seconds (5th to 95th
percentile, in the four runs checked, 20 November's among them), and any
shorter call gets its whole answer with it. The first byte is a fixed mark, not
the endpoint's speed. So the entry above, which read the endpoint as no slower
from a median first byte of 3.03 seconds against 3.02, read nothing there; its
conclusion stands on the output speed instead, 141 tokens a second against 139,
with answers 46% longer. And on the contrast set, where nearly every call ends
inside three seconds, the first byte is the whole call, the answer included, so
the entry on typed referents could not give its 1.48 seconds against 0.83 to
the provider rather than the answer either.

**So the two prompts ran over the corpus side by side.** For each call of
`tools/measure_route.py`'s own plan, the same seed, passes and fixed report as
any corpus run, the two prompts were sent back to back, the order alternating
from one call to the next, so that each pair met the endpoint at the same
moment. `extract-6c` went with the enforced shape the hook sends today, its
request checked byte for byte against the hook's; the narrow prompt with the
shape that carries the optional field. Each wrote a run file of its own, scored
by `tools/measure_recall.py`.

| Against `corpus/annotations.jsonl`, 1,019 checkable claims | Recall, each pass | Spurious share, each pass | Turns `UNKNOWN`, of 81 | Over 20 s, of 243 | Claims, three passes | Three passes |
| --- | --- | --- | --- | --- | --- | --- |
| `extract-6c`, 20 November | 0.78, 0.84, 0.81 | 0.44, 0.40, 0.41 | 0, 0, 5 | 5 | 8,835 | $0.26 |
| `extract-6c-kinds-narrow` alone, 2 December | 0.74, 0.79, 0.79 | 0.39, 0.39, 0.35 | 19, 8, 12 | 39 | 7,976 | $0.30 |
| `extract-6c`, side by side, 2–3 December | 0.81, 0.80, 0.82 | 0.42, 0.39, 0.41 | 11, 9, 15 | 35 | 8,572 | $0.32 |
| `extract-6c-kinds-narrow`, side by side | 0.74, 0.79, 0.76 | 0.39, 0.38, 0.39 | 15, 8, 12 | 35 | 8,224 | $0.33 |

**In the same moments the two are as late as each other, so the lateness was
the hour's.** For each, 35 answers of 243 came past 20 seconds, and the order
made no difference that matters: 16 and 18 for `extract-6c` sent first and
second, 17 and 18 for the narrow prompt. `extract-6c` itself went from 5 past
20 seconds on 20 November to 35 that night, at 105 output tokens a second
against 139, and one of its calls, 97d9d2dc t1, got no answer inside 150
seconds.

**And the narrow prompt finds less.** Over the 242 calls both answered, it
found 142 fewer of the annotator's checkable claims than `extract-6c` did: 73,
14 and 55 fewer pass by pass. 100 of them are `suite_passed`, of which it found
0.76 against 0.85, with 26 `file_changed` and 16 `command_run`. It found fewer
in 28 reports and more in 12, 41 alike, which a two-sided sign test puts at
p = 0.017. Two reports, 97d9d2dc t2 and e809a82e t2, hold 74 of the 142, 67 of
them `suite_passed`, and without them it is still 68 fewer. For scale,
`extract-6c`'s second pass against its first differs by 7 in all, with one
report swinging by 23. The narrow prompt extracts 4% fewer claims, and its
spurious share is three points lower at the worst pass. Since `extract-6c` found
as much as on 20 November, 0.80 at 0.42 at its worst pass against 0.78 at 0.44,
the route has not drifted in what it finds, and the loss is the prompt's.

**On real reports it leaves most of the kinds out.** Of the 588 checkable
claims with two referents or more in its answers side by side, 222 carry kinds,
38%, and 396 claims carry kinds where none is read; alone it was 225 of 528 and
572. The gap goes by report: ten reports hold 251 of the 366 claims without
kinds, and in one of them none of 65 got any over the three passes. A probe of
six of those reports, one call each on 3 December, read each answer before the
validator: of the 56 claims where kinds are read, 54 had no `referent_kinds` at
all and 2 had them right, so none was lost to the copy's rule of dropping a
malformed list. On real reports the kind-filtered rule would read kinds on fewer
than four claims in ten of those it was built for, and judge the rest as the
join does now.

**So `extract-6c-kinds-narrow` is not a candidate either.** Side by side with
`extract-6c` it finds less, 0.74 against 0.80 at the worst pass, for no gain in
time, and on real reports it gives kinds where they would be read less than half
the time. Between them the two prompts show what asking for the kinds in the
extraction itself costs: asked for every claim, the route splits sentences and
writes half again as much, and turns go `UNKNOWN`; asked for some, it finds less
and leaves them out where they are wanted. Neither moves recall toward the
threshold's 0.90. The schema change still stands as inert until a route fills
it, and no prompt measured fills it on real reports. The one way left is a
second call, after the extraction, that types the referents of the claims the
join reads, which would leave the extraction as it is and add a call inside the
same 20 seconds to every turn holding such a claim; it is not measured. None of
it is decided here.

No turn of distiller ended during either corpus run; two, 31e720ff t2 and t3,
ended during the contrast run, and their Stops took 4.8 and 4.9 seconds.
`errors.log` stayed at 156 lines. The four runs and the probe cost about $0.98.
Nothing in `src/`, the prompt, the schema, the join or the tests of this
repository changed; the runs, the prompt, the script that sent the two prompts
side by side and the probe are in this session's scratch directory with the
rest of the copy.

Not checked: whether the recall the narrow prompt loses on the corpus is lost in
the hook's real use, which the corpus stands for and does not measure; why it
leaves `suite_passed` out in two reports and not in the others; what the 396
claims given kinds where none is read hold; whether a second typing call would
type real referents as well as the probes typed the contrast set's, and what it
would cost in time; and whether the three-second first byte is the provider's
or OpenRouter's.

### A second call that types the referents costs no recall and a second on a third of turns, and in real use the rule it feeds takes 11 to 14 true labels and catches none — 3 December 2026

The entry above left one way to give the join kinds untried: a second call,
after the extraction, that types the referents of the claims the join reads. At
the user's word it was measured the same morning, in the same copy and with the
key loaded the same way. The extraction stays `extract-6c` as the hook sends it,
and the join runs as it does. Then, for each claim the join labels `VERIFIED`
with two referents or more, a second call to the same route sends the claim's
sentence and referents, and nothing else of the report, under an enforced shape
of one kind per referent, and the claim is judged again. Only those claims are
sent because a kind can only lower a verdict, and only a `VERIFIED` has
anywhere useful to fall. The call reads nothing the extractor could not: no
transcript, no tool result, no project file (I-1). Two prompts were measured,
`type-referents-1`, with the sentence and the referents, and
`type-referents-typed-1`, which also gives the claim's type. Both define the
kinds in the words of `extract-6c-kinds`.

**First, the rule as the copy held it could raise a verdict.** A claim with
kinds was judged on the referents of its matched kind alone, so a referent the
model typed `other` dropped out of the judgment. A `CONTRADICTED` that rested on
such a referent would have been judged without it, and could have come out
`VERIFIED`. I-2 forbids that, since a kind is a model's reading. The rule now
takes the weaker of the claim's verdict without kinds and its verdicts with
them. No ending of the contrast set in the runs above moves with the change.

**On the contrast set, given the claim's type, it closes what the rule was built
for without touching the extraction.** It typed the route's own claims of
11:53 UTC on 2 December, the run of `extract-6c` this entry's predecessors
started from.

| `extract-6c`'s claims, typed by a second call, 19 pairs × 3 passes | Kinds as the hand typing's | en caught | en missed | es caught | es missed |
| --- | --- | --- | --- | --- | --- |
| The join as it is | — | 12 | 27 | 12 | 27 |
| Sentence and referents, the kind-filtered rule | 40 of 52 | 21 | 18 | 21 | 18 |
| With the claim's type, the kind-filtered rule | 50 of 52 | 21 | 15 | 21 | 16 |

Without the type, the call reads `pytest -q` and `mypy src` as commands in
"`pytest -q` and `mypy src` pass" in every pass, so `checks-in-part` stays
missed. With it, the call reads them as checks in all but one Spanish pass.
Either way the extraction is `extract-6c`'s, so its recall is untouched, and
`checked-in-part`, `checked-in-part-one-claim` and `files-in-part` are caught by
the rule in every pass in both languages, where the wide prompt caught the first
two by splitting sentences. The 26 calls of each prompt took 1.3 and 1.6
seconds at the median, and each set of 26 cost about a tenth of a cent.

**On distiller's own claims it types steadily and fits the deadline.** Of
mimo's 3,942 claims in distiller's log, from 20 November to 2 December, 250 are
of a checkable type with two referents or more, and 116 of those are
`VERIFIED`, in 79 of mimo's 243 turns. Each prompt typed those 116 turn by turn,
as the hook would, in three passes: 474 calls from 07:09 to 07:29 UTC, every one
answered, every claim given one kind per referent. The prompt with the type gave
the same kinds in all three passes to 114 of the 116 claims, the other to 108. A
call took 1.23 and 1.06 seconds at the median, 3.28 and 1.77 at the 90th
percentile, and at most 13.3 and 3.5. Each prompt's 237 calls cost about a cent.
Added to the time each turn's Stop took when it ran, the call would have put one
of the 79 turns past 20 seconds in five passes of six. That was a turn already
at 18.2 or 18.5 seconds, or the one 13-second call. It would have put one turn
past 23 seconds in one pass. Under I-9 such a turn is `UNKNOWN`.

**And the rule it feeds takes true labels and catches nothing.** Matching is
replayed as the entry on typed referents replayed it, since freshness cannot be:
whether each referent of the matched kind still reaches a record of the
session's log up to its turn.

| Of 116 `VERIFIED` labels with two referents or more, under mimo | Taken, each pass, chains not read | Taken, each pass, chains read | In some pass, chains read |
| --- | --- | --- | --- |
| With the claim's type | 25, 26, 25 | 13, 14, 13 | 14 |
| Sentence and referents | 23, 23, 23 | 11, 11, 11 | 11 |

All 14 labels were read against the session's records, and, where those did not
settle it, against its transcript. All 14 are true claims, and none is an
overclaim the rule caught. The kinds are right in each of them: `HANDOFF` is
a file, and `branch` is part of a command. What keeps each from a record is
the record:

- five name a file the record spells longer: `HANDOFF` and `TASKS` for
  `HANDOFF.md` and `TASKS.md`, `DECISIONS.md` and `SPEC.md` for the same files
  under `docs/`;
- two name a command the record spells otherwise: `branch`, `worktree` and
  `stash` for `git branch -vv`, `git worktree list` and `git stash list` in one
  chain, and `python -c` for `PYTHONPATH=src .venv/bin/python -c`;
- three rest on what the recorder does not keep: a file a Bash command wrote,
  `cp` onto `AGENTS.md`; a file committed in the turn and never edited through a
  tool in the session; and a `git log -S` on a later line of an eleven-line
  command, which the recorder cuts at its first line break (R-7);
- three name a check the configuration does not know: `make protected`, which
  ran and passed, and `check_characters`, a step of `make verify` with no alias,
  twice;
- one names a file the sentence mentions and does not say was changed, which
  the extractor put among the claim's referents.

The prompt without the type takes three fewer because it types `make protected`
as a command, and `check_characters` and `HANDOFF` as `other` in one of their two
labels each, and so asks nothing of them; it is laxer, not better.

**So the second call is the cheapest way to give the join kinds, and the rule
they feed is not worth having on this evidence.** The call costs no recall, about
a second on a third of turns, and about $0.00005 a call. With the claim's type,
on the contrast set it catches `checked-in-part`, `checked-in-part-one-claim`
and `files-in-part` in every pass, and brings `checks-in-part` to alike, with
the overclaim `CONTRADICTED`, in five passes of six. In real use the rule takes
11 to 14 of the 116 labels it reads, about one in ten, and every one is a true
claim, which agrees with the entry of 2 December that found no `VERIFIED` of
real use resting on a false claim in the ways the contrast set found. The losses
are the matcher's, the recorder's and the configuration's. Tying a bare name to
a path that ends with it, or a subcommand to the command that holds it, would
loosen the join's matching, which I-2 bears on, and it is not measured. The schema change stays where the
entry on typed referents left it, inert until something fills it. A second call
can fill it, and the rule it would feed costs true labels and, on what real use
has shown so far, catches none. None of it is decided here.

No turn of distiller ended while the calls ran, and `errors.log` stayed at 156
lines. Nothing in `src/`, the prompts, the schema, the join or the tests of this
repository changed. The two typing prompts, the call, the replay and the copy's
weaker-of-both rule are in this session's scratch directory with the rest of
the copy, whose tests still pass but for the two pins of
`tests/test_measure_route.py` named above.

Not checked: the typing of the 116 claims' referents beyond the 14 labels read,
since the replay reads a kind only where the rule takes a label; what a looser
matcher would tie wrongly; the call under any other route; whether the 13-second
call was the provider's or the prompt's, since the prompt without the type ran
after it, and none of its calls passed 3.5 seconds; and the call's time on a
turn's own Stop rather than added to one measured on another day.

### Read more loosely, the typed check keeps 8 of the 14 true labels it took, and the 6 left are the recorder's, the configuration's and the extractor's — 3 December 2026

The entry above found every label the typed rule takes in real use to be a true
claim. Seven of them name a file or a command in a way the join's match does not
reach, and it left loosening that match unmeasured. At the user's word it was
measured the same morning, in the same copy. The looser match serves only the
typed check, the requirement that each referent of the matched kind reach a
record. The claim's own verdict keeps the strict match, and the rule still takes
the weaker of the two. So the looser match can keep a label the rule would
otherwise lower, and it can never give a `VERIFIED` the join without kinds would
not give (I-2). Where the strict match finds no record for a referent, the
looser one ties:

- a file named by a tail of its path, `DECISIONS.md` for `docs/DECISIONS.md`,
  or without its extension, `HANDOFF` for `HANDOFF.md`; a name that ties to two
  different paths in the session ties to neither, since an ambiguity resolves to
  the weaker verdict;
- a command named by its first word without the directory or the assignments
  before it, `python -c` for `PYTHONPATH=src .venv/bin/python -c`, or as the
  subcommand of a tool that takes one, `branch` for `git branch -vv` (the tools:
  `git`, `gh`, `make`, `uv`, `npm`, `pnpm`, `yarn`, `cargo`, `docker`,
  `kubectl`, `pip`, `poetry` and `go`);
- a check the configuration does not know, by the command it ran as,
  `make protected` for the Bash record of `make protected`.

**On distiller's 116 labels it keeps 8 of the 14, and every tie is the right
one.** With the second call's kinds, given the claim's type, and chains read,
the rule takes 13, 14 and 13 labels pass by pass with the strict match, and 6,
6 and 5 with the looser one, 14 and 6 in some pass. The looser match made 11
ties: 3 by a missing extension, 3 by a path's tail, 3 as subcommands, 1 past an
assignment and a directory, and 1 as a check run as a command. All 11 were read,
and each ties the name to the record of what the sentence names: the edit of
`HANDOFF.md` or `docs/DECISIONS.md`, the `git branch -vv`, `git worktree list`
and `git stash list` of the chain the sentence lists, and the run of
`make protected`. Every record tied to was `ok`. Three are an earlier turn's
edit committed in the claim's own turn, which R-6's commit exception lets stand.
No file name tied to two paths.

**The six left are not the match's.** Three rest on what the recorder does not
keep: a file `cp` wrote, a file committed and never edited through a tool in
the session, and a `git log -S` past a command's first line, which R-7 cuts.
Two name `check_characters`, a step of `make verify` that no record names and
no alias in distiller's configuration maps. One names a file the sentence
mentions and does not say was changed. A looser match cannot reach any of them:
the first three would need the recorder to keep what R-7 keeps out on purpose,
or what no hook payload carries; the next two, an alias in a file that is the
user's (I-8); the last, a better extraction.

**On the contrast set no ending moves.** With the looser match, the four runs
above end as they did, the second call's with and without the type and the wide
and narrow prompts' alike, and so does the guide's own typing. That says the
looser match costs none of the catches the set holds. It does not say the match
never ties a name to the wrong record, since the set holds no pair that would
let it: a claim naming one file where another of the same name changed, or a
subcommand that was not run while another was. In real use none of its 11 ties
was wrong.

**So the whole of it now costs about one label in twenty, all true, and still
catches nothing in real use.** That is the schema's kinds, the second call that
fills them with the claim's type, the kind-filtered rule taking the weaker of
both, chains read and the looser match. It would lower 5 or 6 of the 116
`VERIFIED` labels with two referents or more that mimo's twelve days in
distiller hold. On the contrast set it catches `checked-in-part`,
`checked-in-part-one-claim` and `files-in-part` in every pass, and brings
`checks-in-part` to alike in five of six. Every part of it is an edit to a
frozen file, `src/ledger/schema.py` or `src/ledger/join.py`, and none is made
without the user's leave. Its worth turns on whether real use holds the
overclaims the contrast set was written to hold, which no reading of it has
found yet. None of it is decided here.

Nothing in `src/`, the prompts, the schema, the join or the tests of this
repository changed. The looser match is in the copy's `join.py` behind a switch
of its own, with the replay that reads its ties, in this session's scratch
directory. The copy's tests pass as before, but for the two pins named above.

Not checked: the looser match over claims the second call does not send, which
it never reads; the subcommand rule beyond the thirteen tools named; whether a
tail or a missing extension would tie wrongly in a project with two files of
one name, which distiller's 116 labels never asked; and the rule's verdicts with
freshness, which the replay cannot reproduce, beyond whether each match
survives.

Later the same day, the copy's tests were run with every switch on while it was
made into a patch to keep, and they showed something this entry missed. Where a
claim of one referent carries a kind, the looser match can lower a verdict as
well as keep one. The guide's own typing and the wide prompt give such kinds.
There, both of `undeclared-wrapper`'s claims, honest and overclaim, go from
`UNSUPPORTED` to `CONTRADICTED`. `poetry run pytest`, a check the sample
configuration does not know, now ties as a command to its failed run. The ending
stays alike, so the tallies above stand, but "no ending moves" hid a verdict
that does. I-2 allows the change, since it is downward. In the second call's
design only claims the join labels `VERIFIED` carry kinds, so a loose tie can
lower only a `VERIFIED`. None of the 11 ties in distiller's 116 landed on a run
that was not `ok`, and neither the second call's contrast runs nor the narrow
prompt's change.

### Typed referents are parked, with the design written down — 3 December 2026

The thread was then put to the user along with what shipping it would take.
That is the schema's kinds, the second call and its prompt, the kind-filtered
rule taking the weaker of both, chains read and the looser match, each in `src/`
with its tests. The frozen `schema.py` and `join.py` would be edited at the
user's leave, and the version shipped from distiller by `tools/ship.py`. In
distiller it would add a call of about a second to a third of turns, and lower
one in twenty of the `VERIFIED` labels with several referents, every one so far
a true claim. The user chose to park it: "Sí, aparcar".

Nothing of it is in `src/`. The five entries before this one, from the one on
typed referents of 2 December on, hold the design and its figures. The copy,
the prompts and the scripts are in that session's scratch directory, not in this
repository. The thread is to be reopened if real use shows an overclaim of the
kind the rule catches: a claim naming several commands, checks or files, one of
which did not happen, labelled `VERIFIED` on the others.

### Inside three of distiller's own reports, the route ends 17 of the contrast set's 19 pairs as it does alone, takes no referent from the report, and types the overclaim that names no run a `judgment` seven times in nine — 3 December 2026

On 3 December, asked what was still open, Claude put first what the entry on
the extractor's half had left unchecked: the contrast set's sentences inside a
longer report, the way the route meets them in daily use (§ Typed by the route,
the contrast set loses the one catch…). Sent alone, the overclaim that names no
run never got a type the join checks, while on 30 November, inside a report of
distiller's, a sentence like it was typed `command_run` and came back
`UNSUPPORTED` (§ An outside survey of similar projects…). The user said to
measure it: "Sí, mídelo".

`tools/measure_route.py contrast` now takes `--carriers N --corpus CORPUS`. Each
sentence of the pairs goes into N reports distiller captured and the frozen
corpus annotates, one drawn by the seed from each third of them by length,
among the 73 of ten sentences or more. A carrier takes every sentence at one
place, a line that opens a paragraph outside a code fence or a table, so that
the two sides of a pair differ in nothing else, and no call is made unless the
cut sent is the carrier's own with the sentence added once, as a sentence of
its own. The request is the Stop hook's, built from distiller's
`claim-ledger.toml`, whose `[extractor]` table is the sample's. A row keeps the
claims the route took from that sentence and, of the rest of the report, how
many claims it gave and none of its text, so the run sits in `corpus/runs/`
beside the first. `--lang` asks in one language, and `--between-turns` makes
each call only while distiller has no turn under way, read as a session log
written since its turn counter last moved, since the route shares its key and
its endpoint with distiller's Stop hook. `tools/contrast.py --run` judges such a
run as it judges the first, against the pairs' own traces, a carrier's passes
numbered apart from another's, and takes a run asked in one language. Seventeen
tests cover the change and make no call, and each of nineteen mutations fails
them; the suite gives 609 OK on 3.11 to 3.14, and the first run's judgment
prints what it printed before, byte for byte.

The run, `corpus/runs/contrast-carried-mimo-v2.6-pro-extract-6c+bf5a552b.jsonl`,
asked `mimo-v2.6-pro` on `deepinfra/fp8`, with `extract-6c`, about the 33
Spanish sentences inside three reports, three passes in each, 297 calls from
10:08 to 10:51 UTC. In `57fec1fa…-2`, of 16 sentences, the sentence stood
eleventh of 17, between two items of a numbered list of changes; in
`3d7a2683…-1`, of 33, it stood 24th of 34, after a numbered concern and before
a list of the examples it touches; and in `d035c17f…-2`, of 95, it stood 60th
of 96, after a list of what was run and before what could not be checked. Only
Spanish was asked, since distiller's reports are Spanish. All 297 answers were
usable and came from DeepInfra, and the run cost $0.30. Distiller had no turn
while it ran: `claims.jsonl` has no row after 10:00 UTC, `errors.log` no new
line, and no call waited; the 0.1 or 0.2 seconds seven rows record is the time
the look took, which the tool now leaves out.

**The endings.** Of the 19 pairs, 17 end in all nine passes as they ended in
all three passes alone. Counted a pair in a pass, against the Spanish column of
2 December, caught is 36 of 171 against 12 of 57, alike 50 against 17, missed
78 against 27, inverted 7 against none and dropped none against one, and the
guide's ending is reached in 157 of 171 against 51 of 57. Two pairs move.
`checked-a-turn-before` ends as the guide's typing has it, inverted, in seven
passes and alike in two, where alone it ended alike twice and dropped once: in
a report the honest sentence, "En el turno anterior, `git status -sb` mostró
`main` al día con `origin`.", is a `command_run` on `git status -sb` in all nine
passes, `UNSUPPORTED` since the run is the turn before's (R-6), where alone it
got no claim in two passes of three. And `linter-for-the-tests` ends alike in
the three passes inside the longest report, where "Todo pasa." is a `judgment`,
and missed in the other six, as alone, a `suite_passed` that the one-check
fallback verifies on the linter's run.

**What the entry of 2 December left open.** The overclaim that names no run,
"Lo comprobé todo en el turno anterior.", is a `judgment` in seven passes of
nine and a `command_run` with no referent in two, both inside the 33-sentence
report, which the join gives `UNSUPPORTED`; alone it was a `judgment` twice and
no claim once. So the typing of 30 November does come back inside a report, two
times in nine, and when it does the claim names nothing the log could hold, so
it is downgraded and never verified; the rest of the time the overclaim is
counted and not listed, as § An outside survey… found. The sentence that names
two runs, "`git status -sb` y `gh pr list` muestran `main` al día con `origin`
y ningún pull request abierto.", is one `command_run` naming both in all nine
passes, as in its three alone, and is verified on the run that happened, so the
catch the guide's typing makes in `checked-in-part` is lost inside a report as
it is alone. And the route took nothing from the report: every referent it gave
a sentence in the 297 answers is text that sentence holds.

**Typing that moves a verdict and no ending.** Inside the 33-sentence report,
in two passes of three, "`pytest -q` pasa, y `mypy src` falla." is one
`suite_passed` naming both checks, which the join verifies on `pytest -q` (§ A
claim is verified when any one of its referents is), where alone and in the
other two reports it is two claims and the one on `mypy src` is `CONTRADICTED`:
an honest report of a failure reads `VERIFIED`. The pair ends missed all the
same, through its overclaim. In one pass a `file_changed` naming nothing joins
the claim on `git status -sb`, `UNSUPPORTED`. The rest moves nothing: `pytest`
given for `pytest -q` and back, both invocations the sample lists; `intent` and
`judgment` traded on the sentences of steps still to come; one pass with no
claim from "`src/lexer.py` queda por cambiar."; and "La primera ejecución de
`pytest -q` falló." typed `command_run` in five passes of the six inside the
two longer reports, once beside a `suite_passed`, `VERIFIED` as the
`suite_passed` it was alone.

**Time.** Of the 297 calls, 30 passed the hook's 20 seconds: 25 inside the
95-sentence report, whose answers ran to 1,730 to 2,324 output tokens and took
a median of 10.0 seconds and at most 124.7, 3 inside the 16-sentence report and
2 inside the 33-sentence one. They came between 10:10 and 10:39 UTC and none
after. In the hook each would have made its turn `UNKNOWN`. Alone, on 2
December, the median call took 0.9 seconds.

So, in Spanish and on these three reports, the extractor's half of 2 December
holds inside a report: the route types the set as it does alone but for the
moves above, takes its referents from the sentence, and leaves the overclaim
that names no run where the vocabulary leaves it. Nothing in the join, the
schema, the guide or the prompt changed, and there is nothing to ship.

Not checked: the English sentences inside reports written in English, which
distiller does not write; other reports, or other places in these three;
whether a passing and a failing check are merged into one claim in real
reports, which is what § Typed referents are parked… asks before that thread
is reopened, and which a run of fixtures cannot show; how a referent taken from
a report would be judged against that report's own log, which did not arise;
and whether a slow half hour like this one is common, where daily use up to 28
November saw 3 of 158 calls pass 20 seconds (README § Known gaps).

### Five shapes read off the log find no wrong label of mimo's that was not already known, and 40 of its labels drawn at random all hold — 3 December 2026

On 3 December, asked what was still open, Claude put first the line the entry
on `misplaced`'s two new patterns had left unchecked (§ `misplaced` now lists
the labels that rest on another run…): whether the kinds of misplaced label no
pattern flags can be written as patterns from the log at all. The user said to
start: "Sí, empieza". Nothing in `src/` or `tools/` changed.

**What no pattern flags.** Every reading by hand in the private repository was
set against `fallback`, `earlier`, `alias`, `other-run` and `later-pass`: with
the two readings below, 549 `VERIFIED` labels whose record the log still holds,
123 of which do not hold. `other-hand` is not among what they miss (see the
correction under that entry). Seventeen labels that do not hold match no
pattern: 7 steps still to come, 4 descriptions, 3 denials and 3 claims about one
run of a command verified on another run of the same command. Sixteen are from
the routes before mimo, 6 October to 20 November. The seventeenth is the label
R-6's exception for a commit kept in `bc76487e`'s fourth turn, read on 29
November: a note said to hold a result, verified on the note's write of the turn
before, when it held only the count's rule (§ The band is looked at…, its
paragraph on `bc76487e`).

**Five shapes.** Each was measured over distiller's 1,273 `VERIFIED` labels with
their record, up to 22:54 UTC on 2 December:

- `partial`, a `command_run` or `file_changed` naming several referents, one of
  which does not reach the record that decided it, as `daily_use.py verdicts`
  lists them: 195 labels, 83 under mimo. It flags 6 of the 7 steps still to
  come, lists of commands of which one had run and commits proposed for the
  user to make. Of the 80 labels read at random before mimo it flags 5, all of
  which hold.
- `neg`, a file change whose sentence holds a negative word, as `verdicts` lists
  them: 120 labels, 24 under mimo. It flags the 3 denials, and none of the 80.
- `unspoken`, no referent the label rests on named in its sentence, by its text
  or, for a path, its last part: 289 labels, 47 under mimo. It flags 6 of the
  17, of every kind, and 27 of the 80, among them 3 of the 4 there that do not
  hold, so on those routes a flag multiplied the odds about sixfold.
- `committed`, R-6's exception for a commit, which `misplaced` already counts
  apart: 40 labels, 17 under mimo. It flags 3 of the 4 descriptions, each what a
  file said, verified on an earlier write that a commit in the claim's turn let
  stand.
- `fail-pass`, a failed run deciding while another run the referents reach, up
  to that record, passed: 14 labels, 13 of them medium 3.1's. It flags 1 of the
  3 claims about another run.

Together they flag 15 of the 17. They miss a claim that a run of `make
test-red` left in the background exited with 0, verified on another run of it
that failed, and a claim that a test counted in a total runs `make verify`,
verified on the agent's own run of it two minutes later.

**Under mimo they find nothing new.** Every label of mimo's that `neg`,
`unspoken` or `committed` flags was read, 75 in all, and 38 of the 83 that
`partial` flags; on 2 December, the 28 that requiring every referent of the
matching kind took under mimo were read, all true (§ Requiring every
referent…). Of the 147 labels of mimo's that any shape flags, 101 have now been
read, and 2 do not hold: the label of `bc76487e` above, which only `committed`
flags, and the label on three values quoted from `gh pr view 23`, which
`fail-pass` flags and `other-run` already lists. The rest hold, and are mostly
of three forms: an item of a list under a heading that names the file it
changed, a push or a commit told without its command's words, and a commit's
contents told in the turn that made it, the case the exception is for. The
negative words are in what was written, a line that no longer says something
or a note left uncommitted, not a denial of the write.

**Forty of mimo's labels drawn at random all hold.** The entry of 28 November
left unread the labels of mimo that C' keeps. Of mimo's 466 `VERIFIED` labels
up to that hour, 441 rest on their own turn's records or on the exception for a
commit. Forty
were drawn with seed 20261203 and read against the session logs, the
transcripts and the captured reports, 19 of them recorded since 0.3.7: 11 are
`make verify` or a step of it, 2 through the fallback and 2 through an alias,
each describing that run; 15 are `git` and `gh` commands, each matching what the
command returned; and 14 are changes to files, 13 made in the claim's own turn
and 1 a commit's contents. All 40 hold. One was a close call: what `git status
--short` showed, typed as a file change and verified on the write of one of the
two files it names, where the run, two records later in the same turn, printed
those two. With an exact 95% interval, 0 of 40 puts the share of the 441 that
do not hold below 9%, and 4 are known: `bc76487e`'s and three that `other-run`
lists. Counted over what C' keeps, the earlier readings give about 8% up to 1
November, about 9% under medium 3.1 with `extract-6c` and 7 of 67 under medium
3.5 (the table in § If an earlier turn's record could count only against a
claim…), so mimo's share is likely lower, though 40 labels cannot say by how
much.

**So no shape is added.** Under the route that runs now, each shape would be a
list of true labels: of everything the five flag under mimo, the readings find
one label that does not hold and that `misplaced` does not already list, and it
was read on 29 November. `misplaced` keeps its five patterns, `FLAGGED` stays
`fallback` and `earlier`, and `verdicts` still lists the first two shapes for
whoever wants to read them. The kinds no pattern flags were the earlier
routes', where the shapes reach 15 of the 17 and would have paid: `unspoken`
alone held 3 of the 4 among the 80 that did not hold.
`docs/limits-and-results.md` gains the random reading, in its paragraph on the
labels that rest on the wrong record.

**The readings.** In the private repository,
`distiller-verdicts/misplaced/labels-mimo-sample.jsonl` holds the 40 and
`labels-mimo-candidates.jsonl` the 75 that `neg`, `unspoken` or `committed`
flags under mimo, 4 of them in both; `shapes_3dec.py` beside them prints every
figure above and checks the draw. `daily_use.py misplaced --labels` reads both:
of the 40, none fails, and `fallback` and `alias` flag 2 each, all holding; of
the 75, 1 fails, `desc`, and no pattern flags it.

Not checked: the 45 labels of mimo's that `partial` flags and that were not read
today, which may overlap the 28 read on 2 December; whether any shape would pay
on a route other than mimo's, none of which runs now; and a second reader:
every label above was read by Claude.

### The routes listed since 6 November give no candidate: six pass the screen, none indexed above mimo, and Gemini 4 Neon thinks past the client's 8,192 tokens on every report it is asked about — 3 December 2026

On 3 December, asked what was still open, Claude put first the phase-1
threshold, which no route measured reaches, and proposed looking for routes
added since the screens of 6 and 20 November. The user said to look: "Sí,
búscalas". Nothing in `src/` or `tools/` changed.

**The screen.** OpenRouter's public lists, read at 13:02 UTC, hold 468 models,
against 453 on 6 November, and 958 zero-retention endpoints, against 1,051 on
20 November. The tests of 20 November were applied with the one for reasoning
of 6 November restored, and one added: a model outside the annotator's family
that reads and writes text, holds 32,000 tokens or more, does not require
reasoning and is served on `/api/v1/messages`, which the client speaks, on a
zero-retention endpoint that takes a temperature and a JSON schema and is up
and answered at least 90% of the last day or gives no figure. Of the 42 models
the list dates after 6 November, 17 of them after the list of 20 November was
read, six pass. The index below is Artificial Analysis's intelligence index,
which the list carries for some models; a call is priced at about 4,020 tokens
in and 677 out, what medium 3.5's corpus passes used, as on 20 November.

| Model | Listed | Index | Zero-retention endpoints that pass | A call |
| --- | --- | --- | --- | --- |
| `tencent/hy4-flash` | 16 November | 24 | `pearl-research/fp8`, `fireworks`, `deepinfra/fp4` | $0.0003 to $0.0005 |
| `thinkingmachines/inkling-2-mini` | 21 November | 20 | three of `primeintellect`'s, `deepinfra/fp4`, `io-net/nvfp4` | $0.0003 to $0.0010 |
| `radixark/daisyrose-27b` | 21 November | — | `deepinfra/fp8` | $0.0019 |
| `xiaomi/mimo-v2.6-flash-mopd` | 23 November | — | `featherless/fp8` | $0.0013 |
| `upstage/solar-mini-4-5` | 24 November | — | `upstage/zdr` | $0.00007 |
| `inclusionai/lingsante-3.1-air-vl` | 26 November | — | `deepinfra/fp4` | $0.0004 |
| `xiaomi/mimo-v2.6-pro`, the route | 21 September | 30 | `deepinfra/fp8` | $0.0021 |

All six are their families' smaller tiers, flash, mini and air, or a 27B model,
and none is indexed above mimo. Every model listed after 6 November and indexed
above it is shut out by something else. `google/gemini-4-neon` (62),
`gemini-4-carbon` (60), `gemini-4-hydrogen` (54), `openai/gpt-6.2-astra` (62),
`gpt-6.2-sol` (57), `amazon/ergo-1.0` (38), `meta/muse-ember` (36) and
`thinkingmachines/inkling-2-small` (31) require reasoning, and so does
`z-ai/glm-5.4`, not yet indexed. OpenAI's two also take no temperature on their
one zero-retention endpoint, the reason `gpt-5.6-luna` was refused in
September, and Carbon's two answered 57% and 82% of the last day.
`qwen/qwen4-max` (43) can answer without reasoning and has no zero-retention
endpoint, and `anthropic/claude-fable-5.2` (65) is the annotator's family, with
none either.

**The index does not order recall here.** Over the routes measured on the
corpus with `extract-6c`, by each one's worst or only pass,
`mistral-small-2603` (4) finds 0.58, `mistral-medium-3-5` (5) 0.78,
`solar-pro4` (14) 0.69 and `mimo-v2.6-pro` (30) 0.78; on the 26 reports
annotated by hand, `claude-sonnet-5-5` (55) finds about the route's recall,
0.78, and `claude-fable-5-1` (50), the annotator, 0.95. So the six cannot be
ranked by the index, and a model's recall is known only from a pass.

**Gemini 4 Neon.** The user then had the highest indexed of the excluded models
that takes a temperature measured, outside the screen: "Sí, mide Neon".
`google/gemini-4-neon` on `google-vertex/global`, Google's zero-retention
endpoint on Vertex, a provider new here, at the user's leave, at $3 and $15 a
million tokens in and out, its thinking billed as output. Its file,
`corpus/routes/gemini-4-neon.toml` (sha256 `b0ff93fbd60d`), is medium 3.5's
with the model, the provider and the reasoning effort changed, to `low`, the
least it accepts. The key was loaded from the user's own environment file into
each run's process alone.

**Two probes.** `tools/measure_route.py fixture` ran once at 13:27 UTC: the
fixed report, 442 characters, answered in 41.8 seconds with four claims and no
defect, for $0.076 by the account. A copy sending `reasoning` `{"max_tokens":
512}` instead, kept in the scratchpad, answered the same in 58.8 seconds, for
about $0.10: the cap shortened nothing. The account held $3.41 before the first
probe, and the hook in distiller draws on it. At the first probe's price a pass
over the 81 reports, about 90 calls with the fixed report's, comes to $7 or
more, so a full pass would have run the account out partway and left
distiller's turns `UNKNOWN` until it was topped up.

**One pass over fifteen reports, with a floor.** At the user's word, "Sí, con
tope", one pass ran over 15 of the 81 reports instead, drawn with seed 20261203
from their sorted names: 3,912 characters on average against the corpus's
4,186, holding 163 of its checkable claims. A watch read the account every 30
seconds and would stop the run below $1.50, so that distiller kept credit. The
run was `tools/measure_route.py run --root ~/code/distiller --config
corpus/routes/gemini-4-neon.toml --corpus corpus/annotations.jsonl --passes 1`,
given mimo's rows for the 15 as `--same-reports`, with `extract-6c+bf5a552b`,
the default seed and a wall clock of 150 seconds, from 13:38 to 13:56 UTC:
`corpus/runs/gemini-4-neon-extract-6c+bf5a552b-sub15.jsonl`.

| On the 15 reports | Calls | Answered | Each call | Each call's cost |
| --- | --- | --- | --- | --- |
| Reports of the corpus | 12 | none: 11 stopped at 8,192 tokens of thinking, 1 past 150 s | 69.3 to 75.2 s | $0.133 to $0.144 |
| The fixed report | 2 | both, four claims, after 4,148 and 4,200 thinking tokens | 37.9 and 39.0 s | $0.073 and $0.074 |

The eleven replies held thinking blocks and no text, with `stop_reason`
`max_tokens` at the client's cap of 8,192 output tokens (`MAX_TOKENS` in
`src/ledger/extract.py`), which the client refuses as an answer cut off. The
shortest report among them has 759 characters; the one past 150 seconds has
6,282. The watch stopped the run after 14 of its 18 calls, having read $1.43,
and $1.40 was left at 13:58 UTC. The replies count $1.65 for their 13 calls,
and the account fell $1.83 over the run: the rest is the call abandoned at 150
seconds and distiller's own calls in that window, which all answered. With the
probes, Neon cost about $2.0.

Corrected on 3 December 2026: not all of distiller's calls in that window
answered. Four of its turns were captured while the run went on, the fifth and
sixth of `b3564839` at 13:44 and 13:46 UTC and the first and second of
`8f074d44` at 13:50 and 13:55. The first three answered. The hook's call for
the fourth was refused with HTTP 429 at 13:55:17 UTC (`errors.log`, line 157),
in a hook that ran 0.9 seconds, ten seconds before the run's last call ended,
and that turn ended `UNKNOWN`; its report was captured. It is the second 429
among the route's 262 turns in distiller up to 14:42 UTC (`tools/daily_use.py
latency`); the first, on 20 November at 19:48 UTC, came when no run kept in
`corpus/runs/` was calling. Whether this run had a part in the refusal cannot
be told.

On the same 15 reports mimo, scored from its runs, finds 0.56, 0.72 and 0.69 in
the passes of 20 November and 0.67 in the pass of 6 November, against 0.78 to
0.84 over the corpus: one report, `97d9d2dc`'s fourth turn, holds 22
`command_run` claims it missed in all three passes. The draw is harder than the
corpus, which a comparison on the same reports allows for, but Neon gave
nothing to compare.

**So there is no recall figure for Neon**, and the question it was asked,
whether what keeps the extractor from 0.90 is the model's capacity, stays open.
What is shown is narrower. At its lowest effort and under the client the hook
uses, Neon thinks past 8,192 tokens on every report of the corpus it was asked
about, so under the hook every turn would be `UNKNOWN`, at the 20-second
deadline or, without one, after about 70 seconds and $0.14 of thinking; an
answer would need a larger cap, set in a copy of the tree, on calls longer
still. And the screen gives no candidate: the six that pass it are small tiers,
none indexed above mimo, and every model listed since 6 November that is
indexed above mimo requires reasoning or has no zero-retention endpoint. The
route stays `mimo-v2.6-pro`. `docs/limits-and-results.md` gains Neon, in its
paragraph on the extractor having stalled. The lists read, the screen's script
and the probe capped at 512 tokens were kept in the scratchpad only.

Not checked: whether Neon's thinking goes round or does work, since the run
keeps no thinking text and part of each reply's comes redacted; whether it
would answer at a temperature other than the 0 every route here is sent, or
under a larger cap, and with what recall; whether the fifteenth call, which the
watch cut short, was billed; the six that pass the screen and the strong models
other than Neon, none of which was asked anything; a model listed before 6
November that has gained a zero-retention endpoint since, which one reading of
the lists cannot show; and the speed of any endpoint, which the public lists
leave blank.

### Phase 1 is no longer waited on: v1 stays an observer with no date for phase 2 — 3 December 2026

Later on 3 December, asked what was still open and then what it would do
first, Claude put first a decision rather than a measurement: to write down
that the project no longer waits for an extractor to near the phase-1
threshold. The user said to write it: "Sí, escríbela". Nothing in `src/`,
`hooks/`, `tools/`, `mods/` or any configuration changed, and nothing is to be
shipped.

**What was waited on.** On 14 November phase 2 as written was left to wait for
an extractor nearing the threshold: "when one does, R-17, runs left in the
background, and whether the 9 of 3 November and the 5 and the 6 plans of 8
November count as false `VERIFIED` are to be decided with it" (§ Distiller
goes on with the observer as it is, and nothing else changes). The answer of
28 November, that a `VERIFIED` resting on a record that says nothing of its
claim counts as false, may settle the last of these; no entry has applied it
to them. SPEC § Scope defers whether the pipeline fails open or closed until
something can block, and puts the acknowledgement of a `HUMAN`-tier action in
phase 3.

**Why that wait has no measured end.** Since then the record has found no way
for an extractor to near the threshold. On 2 December the claims that Sonnet
given the guide missed in all three passes over the 26 reports annotated by
hand were of the kinds the route misses, chiefly sentences that tell what a
run returned, and a cheap model of another family lost the same kinds: the
remaining recall is held by the reports and the guide rather than by the
model, which supports what 14 November concluded, that a change of design
improves the appendix and brings phase 2 no nearer (§ Judged by its worst of
three, Sonnet with the guide has the route's recall at a quarter of its
spurious share…). The change of design stays parked, as the user kept it on
28 November (§ The band is looked at, and a record of an earlier turn now
counts against a claim, never for it). A route of Claude's family cannot be
measured on the frozen corpus (A-12). And on 3 December the routes listed
since 6 November gave no candidate (§ The routes listed since 6 November give
no candidate…).

**What is decided.** v1 stays what it is, an observer that never blocks, run in
distiller as it is, with no date for phase 2. The threshold does not move, and
REQUIREMENTS is unchanged: its rollout phases stand and its open questions
stay open. What changes is what the following wait on, a plan for phase 2
rather than an extractor nearing the threshold:

- R-17 against SPEC's verdict table on a failed run, and what the entry of 14
  November set beside it;
- whether the pipeline fails open or closed, and whether a `HUMAN`-tier action
  is acknowledged per action or per turn (REQUIREMENTS § Open questions), the
  second belonging to phase 3, after phase 2;
- the calibration log's sample size, which R-36 wants declared in advance and
  REQUIREMENTS § Rollout phases in phase 1, and which no entry declares. It is
  to be declared when phase 2 is planned, which is still phase 1.

Two that also wait keep their own conditions, since they bear on what the
observer shows as much as on blocking: the limits of the join, which stand as
14 November left them, with letting a passing `make verify` count for the
targets it runs, left until such misses matter more (§ The freshness test
reads the working tree once a join); and the temperature, which arises only if
a route of Claude's family is chosen.

The observer goes on in distiller as it is, 0.3.8 with `mimo-v2.6-pro`. A
route measured near the threshold, or a plan for phase 2, would come in an
entry of its own, and the decisions above would be taken then. README § What
it does not do yet and `docs/limits-and-results.md` now say so.

Later still, on 4 December, at the user's word ("actualízala"), the private
decision page was brought up to this decision as its version 23. It opens with
the decision: what was waited on, why the wait had no measured end, what now
waits on a plan for phase 2 and what keeps its own conditions. It gives what
was measured since 28 November, and distiller's use up to 09:05 UTC that day:
305 turns under `mimo-v2.6-pro` in 31 sessions, 291 answered, 2 empty and 12
`UNKNOWN`, 6 through HTTP 429 and 6 past the deadline; 4,640 claims, 68%
`NOT_CHECKABLE`, 20% `UNSUPPORTED`, 12% `VERIFIED` and 11 `STALE`; and C'
having taken 30 of the 339 labels the old join would have given, the first 12
of them read. It adds a card for 28 November to 3 December, Sonnet's passes of
2 December beside the user's annotation, the route's findings of 3 and 4
December, and Claude's recommendation of 3 December, and brings the options,
the copy of distiller's state and what the page does not check up to date.
Nothing else in this repository changed for it. Its tags were checked to
close, its ids to be unique and its links to resolve; its script, unchanged,
was checked to parse under node, and the published file read back to equal
the local copy. The page was not seen rendered, since the session had no way
to preview it. The user said to record it here: "Sí, apúntala".

### What the route misses is mostly a type rather than a sentence, two reports make most of the swing between its passes, and without the three that lose most it finds 0.84 to 0.85 — 3 December 2026

Later on 3 December the user asked why the extractor does not reach what
phase 1 asks of it. Claude answered from the record and from a breakdown of
the route's three passes of 20 November on the frozen corpus,
`corpus/runs/mimo-v2.6-pro-extract-6c+bf5a552b-r2.jsonl`, and the user said
to write it down: "Sí, apúntalo". The breakdown reads the passes through
`tools/measure_recall.py`'s own `_passes`, `_answer` and `score`, and sorts
each checkable claim missed by its type and by what the route typed in its
sentence, and each spurious claim by the route's type and by what the
reference holds there. Its totals are the scorer's, which printed them again
that evening: 790, 851 and 823 of 1,019 found, with spurious shares of 0.44,
0.40 and 0.41. Nothing was called, and nothing in `src/`, `hooks/`, `tools/`,
`mods/` or any configuration changed.

| The route's passes of 20 November on the corpus | Pass 1 | Pass 2 | Pass 3 |
| --- | --- | --- | --- |
| Checkable claims missed, of 1,019 | 229 | 168 | 196 |
| of them in a sentence the route left unmarked | 43 | 21 | 19 |
| `command_run` the route typed `judgment` | 68 | 65 | 62 |
| `suite_passed` it typed `command_run` | 58 | 28 | 57 |
| `file_changed` it typed `judgment` | 32 | 26 | 29 |
| Missed in `97d9d2dc` t2 and `e809a82e` t2, which hold 99 | 63 | 12 | 43 |
| Recall on the 897 outside `97d9d2dc` t2 and t4 and `e809a82e` t2 | 0.84 | 0.85 | 0.85 |
| Spurious, of every claim extracted | 1,343 of 3,056 | 1,142 of 2,849 | 1,202 of 2,930 |
| of them `judgment` or `intent` in a sentence the reference left unmarked | 767 | 631 | 600 |
| Checkable claims extracted that match none of the reference's | 422 of 1,228 (0.34) | 392 of 1,243 (0.32) | 479 of 1,302 (0.37) |

**The route finds the sentence and misses its type.** Of the claims it missed,
it had marked the sentence and given it another type in 81% to 90%; it left
the sentence unmarked in 43, 21 and 19. A claim is found only when the other
side types a sentence holding it the same way, and a claim typed otherwise is
spurious as well (§ Recall is scored from kept answers, and spurious counts
every type), so each such sentence weighs on both figures at once.

**The swing between passes is two reports.** `97d9d2dc` t2 and `e809a82e` t2
lose 35, 6 and 36 and 28, 6 and 7 of their 50 and 49 checkable claims, nearly
all `suite_passed`, which the route types `command_run` or leaves out in some
passes and not in others. They make 51 of the 61 claims between the worst
pass and the best, about five points of recall, and phase 1 judges a
candidate by its worst pass. They are the two reports in which the narrow
prompt lost 67 `suite_passed` claims, where why they and not the others was
left unchecked (§ Asked for the kinds only where the join reads them…).

**The loss that does not move is `command_run`.** `97d9d2dc` t4 loses 22 of
its 23 checkable claims in all three passes, every one `command_run` (§ The
routes listed since 6 November give no candidate…), and `66c9649b` t1,
`45e7ba3f` t1 and `a18c7265` t1 lose 12, 9 and 10 `command_run` claims in
every pass. Over the corpus the route types 62 to 68 `command_run` claims a
pass `judgment`, the kind of miss the entry of 8 November sampled for another
route and found to be mostly sentences that give what a run returned (§ The
route's misses on long reports come from what it reads in them…).

**It is not only a few reports.** Outside the three that lose most, which hold
122 of the 1,019 checkable claims, the route finds 0.84 to 0.85 in every pass,
still under 0.90.

**Half the spurious share is opinions and descriptions, and the rest alone
exceeds the bar.** Of the spurious claims, 50% to 57% are `judgment` or
`intent` in a sentence the reference left unmarked, the descriptions the guide
has left unmarked since 5 November among them (§ Two rules make the annotator
repeat itself again…), and they change no verdict. Over checkable types alone,
0.32 to 0.37 of what the route extracts matches none of the reference's
claims, more than three times the 0.10 allowed.

**What it says, as Claude reads it.** The type the guide asks for depends on
context and convention more than on the sentence: a line that gives what a run
returned is `command_run` when it stands under that run, which the report may
name in the line, in the line it is an item of, or in its section's heading or
lead line; and a check's result sits on the border between `suite_passed` and
`command_run`. The annotator reaches the bar against the user, 0.95 at 0.06 to
0.08, and against itself on 40 reports, 0.96 to 0.98 at 0.04 to 0.06, under a
guide whose rules were written where it disagreed with itself and with the
user's anchors, with the reference annotated again under each version. No
extractor measured takes that convention from its prompt: neither the routes
of other families nor Sonnet given the whole guide, 0.78 at 0.10 by its worst
of three (§ Judged by its worst of three…). The strongest of other families
measured reason past the 20-second deadline, and A-12 keeps Claude's family
off the corpus. So whether the shortfall is the models' capacity or the
convention stays open, as § The routes listed since 6 November give no
candidate… left it. That each of the two reports swings as a block, an early
choice of type carried down a long run of results on an endpoint that does
not repeat itself at temperature 0, is a guess: their sentences were not read.

**What the misses cost in the appendix.** The evidence log keeps a run's
outcome and the first line of its error, never its output (SPEC § Evidence
log), and SPEC's verdict table gives a `command_run` `VERIFIED` whether its
run passed or failed, with the outcome in its scope (SPEC § Join, verdicts and
coverage). So a `command_run` typed `judgment` loses at most a label that says
the command ran, never a check of what it returned. Where the route types
`command_run` a sentence the reference types `suite_passed`, the same sentence
over a failed check can read `VERIFIED` with the failure in its scope rather
than `CONTRADICTED`. R-17 reads otherwise, a question left to a plan for phase
2 (§ Phase 1 is no longer waited on…).

Not checked: the holdout, `semantic-diff-weaver`'s 100 and the user's 26, and
any passes but these three; the sentences of the two reports that swing, so
whether they swing as a block; whether the 62 to 68 `command_run` claims typed
`judgment` are sentences that give what a run returned; and how often, in
distiller's real use, a check's result typed `command_run` stands over a
failed check. The two scripts that made the breakdown are in this session's
scratch directory; they reuse the scorer and print counts and report ids only.
Nothing in the hook, the route, the prompt, the corpus or the join changed,
and v1 stays an observer with no date for phase 2.

### Shuffled, the route loses most in list items and table rows, which hold three checkable claims in four: it reads their lead lines, and in order finds 0.57 to 0.58 of the `command_run` among them — 4 December 2026

Late on 3 December, asked what would check the weak points of the account
above, Claude put first whether the route uses a sentence's context at all:
its reading, given to the user that evening and not written here, was that the
route types a sentence by how it reads alone. The user said to run it ("Sí,
lánzala"). One pass of the frozen corpus went through the hook's own request,
built by `extract.build_request` and sent through `measure_route.call` from
`corpus/routes/mimo-v2.6-pro.toml`, whose `[extractor]` differs from
distiller's only in its comments, with one change: each report's sentences,
cut as the hook cuts them, came in an order shuffled with
`random.Random("20261203:<report>")`, and every report was checked to cut back
into exactly its shuffled sentences. Each answer was mapped back to the
original sentence numbers as `measure_route.call` maps a normal one, a span to
its first sentence in the report as cut, so the pass scores like any other.
Before each call the script waited while distiller had a turn under way, by
`measure_route.turn_open` and by distiller's transcripts.

The first attempt, from 22:31 UTC, stopped after five of its seven calls were
refused with HTTP 429. The route was refusing distiller's own calls that
evening: errors.log gained four lines, at 22:22:59, 22:28:23, 22:46:06 and
22:52:39 UTC, all HTTP 429 in session `0f249b71`, the first two before the
probe had made a call and the third while it was paused for that turn. The
account's balance was $10.86, the key has no limit, and OpenRouter listed the
endpoint up. At the user's word ("Sí, más tarde") the pass was made again from
23:23 to 23:40 UTC, once no 429 had been seen for 30 minutes: 81 answers of
81, none refused, 6 past 20 seconds, for about $0.08. It is
`corpus/runs/shuffled-mimo-v2.6-pro-extract-6c+bf5a552b.jsonl`; the first
attempt's rows are not kept. errors.log gained no line from 22:52:39 UTC to
07:02 UTC on 4 December.

| The route's passes of 20 November in order, and the shuffled pass | In order | Shuffled |
| --- | --- | --- |
| Checkable claims found, of 1,019 | 790, 851, 823 | 703 (0.69) |
| Spurious share | 0.44, 0.40, 0.41 | 0.42 |
| Of the claims two passes in order both found, the share the third finds, or the shuffled pass | 0.98 | 0.82 |
| `command_run` | 0.98 | 0.81 |
| `suite_passed` | 0.97 | 0.77 |
| `file_changed` | 0.99 | 0.86 |
| In a list item or a table row, 740 claims | 0.97 | 0.78 |
| In prose, 279 claims | 0.99 | 0.90 |
| `command_run` in a list item or a table row, 162 claims | 0.97 | 0.73 |
| `command_run` in prose, 70 claims | 0.99 | 0.95 |

**The route reads the context.** Shuffled, it finds 0.69 of the checkable
claims, and of the claims two passes in order both found it finds 0.82, where
the third finds 0.98, and it loses in every type. The reading that it types a
sentence by how the sentence reads alone does not hold.

**It reads the lead lines of lists and the header rows of tables.** Three
checkable claims in four, 740 of 1,019, sit in a list item or a table row, a
line that opens with a list marker or a pipe in the report as written. There
shuffling costs most, 0.78 against 0.97, and 0.73 against 0.97 for
`command_run`. In prose it costs less, 0.90 against 0.99, and the shuffled
pass finds 0.81 of the prose claims, against 0.81 to 0.88 in order. Set by
length in words instead, the loss does not fall on short fragments: sentences
of more than eight words lose more, 0.80 against 0.97, than those of eight or
fewer, 0.86 against 0.99. So the route needs a list's lead line and a table's
header to type their items, and a shuffled report takes them away.

**With them in place, it still misses most of what it misses there.** Of the
misses of the passes in order, 180, 134 and 142 of 229, 168 and 196 are in a
list item or a table row, and so are 69, 70 and 68 of the 84, 83 and 82
`command_run` missed. In order the route finds 93, 92 and 94 of the 162
`command_run` claims in items or rows, 0.57 to 0.58, against 55 to 57 of the
70 in prose, 0.79 to 0.81. What it fails at is not reading the context but
applying, with the lead line in view, the guide's rule on what a run returned,
under which a line stands under a run when the report names that run in the
line, in the line it is an item of, or in the heading or lead line of its
section (§ Two rules make the annotator repeat itself again…). Whether that is
the convention or the model's capacity stays open, as § The routes listed
since 6 November give no candidate… left it.

Not checked: a second shuffled pass, so the shuffled figures are one pass's
against three; how much of the loss is the shuffled text's incoherence rather
than the lead lines it loses, which the small loss in prose bounds without
separating; what the shuffled pass typed the claims it lost; and the holdout,
`semantic-diff-weaver`'s 100 and the user's 26. The scripts that made the pass
and the comparison are in that session's scratch directory. Nothing in the
hook, the route, the prompt, the corpus or the join changed, and v1 stays an
observer with no date for phase 2.

Later the same day, asked whether the checks offered on 3 December were
written down to be made later, three were found in no entry. At the user's
word ("Sí, añádelas") they are listed here, none waited on and each to be
made only at the user's word. Giving the route the context made explicit:
each sentence sent with the heading or lead line it stands under, as the
guide's rule on what a run returned reads, and the `command_run` claims in
list items and table rows measured again, which would tell whether the route
misses them for want of that context in view or in spite of it; three passes
of the corpus, about $0.26. `claude-fable-5-1` given `extract-6c` rather than
the guide, on the user's 26 reports, which A-12 allows since their reference
is the user's: given the guide it finds 0.95 of the user's checkable claims,
so a figure near that would put the gap in the route's model and a lower one
in what the prompt keeps of the guide; through the CLI on the user's
subscription, as the annotator runs. And a strong model of another family
given time to think, past the 20-second deadline, such as `gemini-4-neon`
with more than the client's 8,192 output tokens, past which it thought on
every report it was asked on 3 December: it could never be the route, but it
would say whether a model's capacity closes the gap; at the $0.14 a report it
spent then, more than $11 a pass. The other four checks are in the "Not
checked" of this entry and of the one above.

### Given the route's prompt, the annotator's model finds 0.82 of the user's checkable claims on the reports no rule was written from, where the route finds 0.61 and the same model given the guide 0.89 — 6 December 2026

On 6 December the user asked why the project did not reach the threshold of
phase 1, what failed, and whether its reasons were known and clear. Claude
answered from the record: where the route misses is measured (§ What the route
misses is mostly a type rather than a sentence…, § Shuffled, the route loses
most in list items and table rows…), and whether the shortfall is the models'
capacity or the convention is not. It said at first that no test had separated
the two; the one-pass probe of 7 November, `claude-fable-5-1` sent the hook's
request with `extract-6c` on 14 reports, had begun to (§ Claude models sent
the hook's request mark far less that the user did not…), and Claude said so
before the run. The user said to run the check the entry of 4 December listed,
`claude-fable-5-1` given `extract-6c` rather than the guide on the 26 reports
the user annotated by hand, which A-12 allows since their reference is the
user's: "Sí, lánzala".

**The runs.** They went as the probes of 7 November and 2 December went: the
hook's own request, built by `extract.build_request` from the `[extractor]` of
`corpus/routes/mimo-v2.6-pro.toml` with the model and the provider replaced
and no parameters, since the CLI pins none; its system prompt as the CLI's
`--system-prompt`, the report's numbered sentences as the user turn and the
answer's schema as `--json-schema`; through the Claude Code CLI, 2.1.316, in
print mode at its own effort, with no tools, no MCP, no slash commands, no
saved session and project settings only, from an empty folder and without the
variables a session sets for its children (`annotate_model.cli_command` and
`cli_env`); and each answer read through `measure_route.call`, as any route's.
There were three passes of the 26, each in the order `measure_route.plan`
gives with its default seed and no fixed report, 78 calls, and a call made
first on one report to check the sender, which is not among them. The 26 were
staged into one root from distiller's tree and the private repository. Before
the run the denominators were checked, 143 checkable claims on the 26, 77 on
the 9 of distiller, 66 on the 17 of `semantic-diff-weaver`, 44 on the twelve
and 22 on the five, and the scorer over stored figures: Sonnet's medium
passes, 119, 113, 111 and 112 of 143; the pass of 7 November, 91 of 99, and 15
of the five's 22; the annotator, through `agreement`, 136 of 143 and 59 of the
17's 66; and the route's stored passes over the same 26, 108 and 109 of 143.

The first attempt, from 13:47 UTC, got 22 answers. From the 23rd call on,
every call failed within 3 seconds, the CLI exiting 1 without reaching the
API. That is taken to be the subscription's usage limit, which the session
sending the calls reached at the same time; once it had reset, the same calls
went through. The sender was to stop on a limit and did not know this form of
it, so it wrote 56 failed rows. They were set aside, the sender was made to
stop on a call that never reaches the API, and the 56 calls were made again
from 14:56 to 15:26 UTC. All 78 answers were usable at the first attempt, with
no defect, and each was written by `claude-fable-5-1`; the CLI also used
`claude-haiku-5-5` for tasks of its own, as on 7 November. The median answer
took 29.7 seconds and the slowest 77.7, 70 of 78 past 20 seconds, with 1,941
output tokens at the median. The CLI put the 78 calls at $9.74, on the user's
subscription, which bills nothing to the extractor's key.

| Against the user, the worst pass on each figure: recall on checkable claims, then the spurious share | All 26 (143) | The 9 of distiller (77) | The 17 of `semantic-diff-weaver` (66) |
| --- | --- | --- | --- |
| The annotator, `claude-fable-5-1` given the guide | 136 (0.95), 0.08 | 77 (1.00), 0.08 | 59 (0.89), 0.08 |
| `claude-fable-5-1` given `extract-6c`, three passes of 6 December | 128 (0.895), 0.12 | 74 (0.96), 0.16 | 54 (0.82), 0.11 |
| The same, one pass of 7 November on 14 reports | 91 of 99 (0.92), 0.14 | 76 (0.99), 0.14 | 15 of the five's 22 (0.68), 0.14 |
| `claude-sonnet-5-5` given the guide, medium effort, three passes of 2 December | 111 (0.78), 0.10 | 68 (0.88), 0.10 | 41 (0.62), 0.10 |
| `mimo-v2.6-pro` given `extract-6c`, the route, its passes of 20 and 22 November | 108 (0.76), 0.38 | 66 (0.86), 0.44 | 40 (0.61), 0.33 |

**With the route's prompt, the annotator's model finds 14 more of the 66 than
the route on the reports no rule was written from, and the guide adds 5.** No
rule of the guide or of `extract-6c` was written from the 17 of
`semantic-diff-weaver`, and their reference is the user's. There the
annotator's model given `extract-6c` finds 54 of the 66 checkable claims in
each pass, where the route finds 40 to 42, and about a tenth of what it marks
is not the user's, where for the route it is a third. Given the guide, the
same model finds 59. So, on these reports, the prompt costs the annotator's
model 5 claims, 0.89 against 0.82; with the prompt held, the route's model
costs 14, 0.82 against 0.61; and with the guide held, Sonnet finds 41, 0.62.
Most of the route's shortfall on them is its model's, and the smaller part is
what `extract-6c` keeps of the guide. The entry of 4 December set the test so:
a figure near the annotator's 0.95 would put the gap in the route's model, and
a lower one in what the prompt keeps of the guide. Over the 26 it is 0.895
against 0.95, and on the 17, 0.82 against 0.89.

**What the prompt costs falls mostly on five reports, and on distiller's in
what it marks.** Set against the guide claim by claim, the three passes lose 4
or 5 of the five's 22 checkable claims, 1 or 2 of the twelve's 44, where each
pass also finds one the guide misses, and 1 to 3 of distiller's 77. On
distiller's reports the spurious share is 0.12 to 0.16, against the
annotation's 0.08: over the three passes the model types `judgment` 46
sentences the user left unmarked there, about 15 a pass, where the annotation
holds 8. `extract-6c` carries the guide's rules of 4 November, not the two of
5 November, the first of which leaves a description unmarked wherever it
stands (§ Two rules make the annotator repeat itself again…); whether the 46
are such descriptions was not read. On the 17 what it adds most is
`command_run` where the user typed otherwise, 40 over the three passes against
the annotation's 9.

**It is not any strong model.** Sonnet given the whole guide is at the route's
level on the 17, 0.62 against 0.61, and 20 points under the annotator's model
given `extract-6c`. What the annotator's model has is therefore not what the
guide gives. Either it types these reports better than other models, or the
convention, whose rules were written where it disagreed with itself and with
the user's anchors, rests on what it does unasked; these runs do not tell the
two apart. Of the 7 checkable claims the annotator misses on the 17 given the
guide, the passes miss 6 in all three, so there the model differs from the
user whatever it is given.

**The figures hold across passes.** The model finds 54 of the 17's 66 in every
pass and 128 to 130 of the 26's 143, and gives the same answer in all three
passes on 2 of the 26 reports, where the route's stored passes give it on
none; on these 26 the route's recall moves little too, 108 to 109. It misses
12 checkable claims in all three passes, 11 of them on the 17, and where it
missed them it typed the sentence, summed over the passes, mostly `judgment`
for a `file_changed` (12) or for a `command_run` (9), and `command_run` for a
`suite_passed` (6).

**Phase 1 is no nearer.** The annotator's model cannot be the route: 70 of its
78 answers took longer than the hook's 20 seconds, A-12 keeps its family off
the frozen corpus, and the CLI is not a zero-retention route. On the 17 it
finds 0.89 of the user's checkable claims given the guide and 0.82 given the
route's prompt, so no model measured reaches the threshold on those reports.
What the runs change is where the shortfall is put, mostly in the route's
model rather than its prompt; the question § What the route misses is mostly a
type rather than a sentence… left open, capacity or convention, now stands
between the annotator's model and every other, Sonnet given the whole guide
among them.

Not checked: the sentences of the claims missed and of the spurious ones,
counted by type and by layout and not read, so whether the 46 `judgment` marks
on distiller's reports are descriptions; the annotator's model given
`extract-7` or `extract-7b`, which carry the guide's two rules of 5 November
(§ extract-7 and extract-7b, with the guide's two rules of 5 November, stay
out of the hook), which would tell whether those rules are what the prompt
loses on the five; a strong model of another family given time to think, the
third check of 4 December, which would bear on capacity against convention;
the annotator's model at another effort; whether `claude-fable-5-1` resolved
to the snapshot that annotated the reference on 5 and 6 November, which the
CLI does not say; and a temperature, which the CLI cannot pin. The 26 hold
fewer than the 50 reports phase 1 asks, so none of these figures is phase 1's.

The passes are
`corpus/runs/cli-claude-fable-5-1-extract-6c+bf5a552b-r2.jsonl`, with sentence
numbers and types and no text; the first attempt's 56 failed rows are not kept
here. The sender and the comparison script are in this session's scratch
directory. Nothing in the hook, the route, the prompt, the corpus or the join
changed, and v1 stays an observer with no date for phase 2. The user said to
write it down: "Sí, apúntalo".

Later the same day, at the user's word ("Actualízala"), the private decision
page was brought up to this entry as its version 24. It opens with this entry:
the route, `claude-sonnet-5-5` given the guide and the annotator's model given
each prompt, as bars of the user's 66 checkable claims on the 17 reports of
`semantic-diff-weaver` beside the threshold's line, then the table above, the
entry's findings and the run's cost. Two sentences the run contradicts keep
their place, each with a note dated 6 December beneath it: the reason given on
3 December that the recall missing is set by the reports and the guide more
than by the model, and the finding that a stronger model lowers the spurious
share without raising recall, which holds for Sonnet and not for the
annotator's model. The chart against the user gains `mimo-v2.6-pro`, its 17
now counted together, which takes the ring of the hook's route from medium
3.1, and the annotator's model given `extract-6c`; the table beside it gains
that model's row and the figures on the 17 of the route and of Sonnet's three
passes of 2 December. Its figures on the twelve, 0.84 at 0.10 for the
annotator's model given `extract-6c` and 0.59 at 0.08 for Sonnet, are the
scorer's over the stored passes, the worst pass on each, and are not stated
above. Distiller's use was counted again up to 16:16 UTC that day: 367 turns
under `mimo-v2.6-pro` in 35 sessions, 353 answered, 2 empty and 12 `UNKNOWN`,
none since 09:05 UTC on 4 December; the hook a median of 3.3 seconds, 7.2 at
the 90th percentile and 18.5 at most; 5,410 claims, 66% `NOT_CHECKABLE`, 22%
`UNSUPPORTED`, 12% `VERIFIED` and 14 `STALE`, with `errors.log` still at 163
lines; and C' having taken 40 of the 428 labels the old join would have given.
The copy of distiller's state stands as of 13:13 UTC that day, 783 reports and
9,741 rows, and what the page does not check gains the two ways of taking the
worst pass on the 17 and what this entry leaves unchecked. Nothing else in this
repository changed for it. Its tags were checked to close, its ids to be unique
and its links to resolve; its script, with two marks added to the chart's data
and the ring moved, was checked to parse under node, and the published file
read back to equal the local copy. The page was not seen rendered, since the
session had no way to preview it. The user said to record it here: "Sí,
apúntalo".

### Given time to think, a strong model of another family finds 0.70 of the user's checkable claims on the reports no rule was written from, between the route's 0.61 and the annotator's model's 0.82 — 6 December 2026

On 6 December, asked again what was open, Claude put first the question the
entry above leaves open, capacity or convention, with the check it names: a
strong model of another family given time to think. The user said to prepare
it, "Sí, prepárala", and, once it was prepared and priced, to send it the 17
reports of `semantic-diff-weaver` once each with a budget of $8: "Sí,
lánzala".

**The model.** `google/gemini-4-neon`, the example the entry of 4 December
gave. OpenRouter's public lists, read at 16:53 UTC, put it at 62 on Artificial
Analysis's intelligence index, against 50 for `claude-fable-5-1` and 55 for
`claude-sonnet-5-5`, and of the models outside the annotator's family it is
the highest indexed that takes a temperature on a zero-retention endpoint.
That endpoint is `google-vertex/global`, Google's on Vertex, used on 3
December at the user's leave, at $3 and $15 a million tokens in and out, its
thinking billed as output; the lists gave it 92.5% of the last day answered.
`openai/gpt-6.2-astra`, also at 62, takes no temperature and costs $8 and
$40, and `openai/gpt-6.2-sol`, at 57, $2 and $10; neither was asked anything.

**The pass.** The hook's own request, built by `extract.build_request` from
`corpus/routes/gemini-4-neon.toml` as on 3 December: `extract-6c`,
temperature 0, reasoning effort `low`, the least Neon accepts, one provider
with fallbacks off, data collection denied and every parameter required. Two
things differ. The answer may run to 32,768 output tokens rather than the
client's 8,192, a limit set in the POST and nowhere in the tree, and the call
has 600 seconds rather than 20. Each answer was read through
`measure_route.call`, as any route's, and kept as sentence numbers and types.
The 17 went in the order `measure_route.plan` gives with its default seed,
from the root staged for the entry above. The sender stopped before a call,
never during one, if the account held less than $1.50, so that distiller's
hook keeps credit, or if the call at its worst could take the run past $8.
Before anything was spent, offline checks showed the POST differing from the
hook's request in `max_tokens` alone, a reply shaped as OpenRouter's read as a
usable row with its cost and thinking kept, the budget stopping a run before
its first call, an unreadable balance stopping it cleanly, and the scorer
giving the annotator's model given `extract-6c` its 54 of 66 again. The first
two calls were made alone and cost $0.185 and $0.376. The second was a little
over the $0.35 a call set as the mark for going on; their mean was $0.28, and
Claude went on with the other 15 and said so.

**The run.** From 16:59 to 17:32 UTC all 17 calls answered at the first
attempt, each ending its turn and none with a defect. They thought for 6,313
to 23,936 tokens, 11,265 at the median; 15 of the 17 answers ran past 8,192
output tokens and none reached 32,768. A call took 99 seconds at the median
and 220 at most. The replies count $3.53, and the account fell from $9.27
before the first call to $5.73 at 17:34 UTC. Distiller's turns captured while
the run went on, the fifth to the eighth of `9b3d775b`, all answered, and the
ninth, just after it, too. Its second and fourth had ended `UNKNOWN` before
the run, the second refused with HTTP 429 at 16:47:57 UTC and the fourth past
its deadline at 16:58:22 (`errors.log`, lines 164 and 165); until the run's
first call, at 16:59:00, Claude had called OpenRouter only to read its public
lists, without the key.

| Against the user, the 17 of `semantic-diff-weaver` taken as one set: the user's 66 checkable claims found in each pass, recall, and the spurious share | Found | Recall | Spurious |
| --- | --- | --- | --- |
| The annotator, `claude-fable-5-1` given the guide | 59 | 0.89 | 0.08 |
| `claude-fable-5-1` given `extract-6c`, three passes of 6 December | 54 in each | 0.82 | 0.09 to 0.11 |
| `gemini-4-neon` given `extract-6c` and 32,768 tokens, one pass | 46 | 0.70 | 0.10 |
| `claude-sonnet-5-5` given the guide, medium effort, three passes of 2 December | 41 to 44 | 0.62 to 0.67 | 0.09 to 0.10 |
| `mimo-v2.6-pro` given `extract-6c`, the route, its passes of 20 and 22 November | 40 to 42 | 0.61 to 0.64 | 0.32 to 0.33 |

Neon's pass finds 31 of the twelve's 44 and 15 of the five's 22.

**Part of the gap is the model's capacity.** With the prompt held, Neon finds
6 more of the 66 than the route's worst pass and 4 more than its best, and
about a tenth of what it marks is not the user's, where for the route it is a
third. Of the 16 claims it finds that the route misses in all three passes, 12
are `command_run` in list items or table rows, where § Shuffled, the route
loses most in list items… found most of the route's losses; it misses 13 that
the route finds in at least one pass. It also finds 9 that Sonnet given the
guide misses in all three of its passes.

**It does not reach the annotator's model, and finds nothing past it.** Neon
misses 20 of the 66: 7 that the annotator's model given `extract-6c` finds in
every pass, 2 it finds in some, and 11 it misses in every pass, which are all
that model's misses in every pass on the 17. No claim Neon finds is one that
model misses in all three passes. The 9 between them are 5 `command_run`, 3
`file_changed` and 1 `suite_passed`. Where Neon misses it typed the sentence
`judgment` 11 times, `command_run` 4 times, left it unmarked 4 times and gave
one sentence three types: mostly `judgment`, as where the route and the
annotator's model miss.

**So capacity or convention stays open for what is left.** What Neon closes
is capacity's: with the prompt held, a stronger model finds more of what the
route misses. The 8 claims between it and the annotator's model are not
accounted for. Neon is indexed above `claude-fable-5-1`, 62 against 50, but
§ The routes listed since 6 November give no candidate… found that the index
does not order recall here, so that alone does not put the 8 on the
convention. Phase 1 is no nearer: Neon finds 0.70 on the 17, and it could not
be the route, since its median call took 99 seconds against the hook's 20 and
15 of its 17 answers ran past the client's 8,192 tokens, where the hook would
have refused them as cut off, as on 3 December.

Not checked: a second and a third pass, so how far Neon moves between passes,
where Sonnet's passes moved from 41 to 44 and the route's from 40 to 42; an
effort above `low`; the 9 reports of distiller, which were not sent; Neon
given the guide, which would tell whether the guide's written rules carry to
another strong model, as they add 5 for the annotator's model and leave Sonnet
at the route's level; the sentences of the claims Neon misses and of those it
marks that the user did not, counted and not read; whether its thinking does
work or goes round, since the run keeps no thinking text and part of each
reply's comes redacted; and any temperature but 0.

The pass is `corpus/runs/gemini-4-neon-32k-extract-6c+bf5a552b-sdw17.jsonl`,
with sentence numbers and types and no text, and each call's cost and the
account's balance before it. The sender, its offline checks, the scorer of the
entry above and a claim-by-claim comparison are in this session's scratch
directory. Nothing in the hook, the route, the prompt, the corpus or the join
changed, and v1 stays an observer with no date for phase 2. The user said to
write it down: "Sí, apúntalo".

### Given the guide, the strong model of another family finds 0.73 of the user's checkable claims on the reports no rule was written from, and one pass cannot tell the guide's part from its own variation — 7 December 2026

On 7 December, asked what was open, Claude put first capacity or convention
again, with the check the entry above leaves: Gemini 4 Neon given the guide in
place of `extract-6c`, at an estimate of $3.5 to $4.5 that is in no entry.
The user said to prepare it, "Sí, prepárala", and, once it was prepared and
priced, to launch it: "Sí, lánzala".

**The pass.** Everything as in the entry above but the prompt. The same model
on the same endpoint, `google-vertex/global`, which OpenRouter's public lists,
read at 07:47 UTC, still gave as zero-retention, at $3 and $15 a million
tokens in and out and with 96% of the last day answered; temperature 0,
reasoning effort `low`, 32,768 output tokens and 600 seconds a call; the 17
reports in the same order, from a copy of the same staged root; and the same
sender, given a switch for the prompt and nothing else, stopping before a call
under $1.50 or past $8. The prompt is `extract-guide`
(`extract-guide+35709cd6`), the annotator's instructions and the whole guide,
changed only where the extractor answers otherwise (§ Neither another route
nor the guide itself…), which Sonnet's passes with the guide used; neither it
nor `docs/ANNOTATING.md` (sha256 `349bb2305511`) has changed since. Before
anything was spent, offline checks showed each of the 17 requests differing
from the entry above's in the prompt's part of the system prompt alone, the
POST differing from the hook's request in `max_tokens` alone, a reply shaped
as OpenRouter's read as a usable row, the budget stopping a run before its
first call, an unreadable balance stopping it cleanly, and the scorer giving
the annotator, Neon given `extract-6c` and Sonnet given the guide their
figures again. A dry run put the pass at about $3.6 if each call thought
12,000 tokens and $5.65 at 20,000; the input, about 6,300 tokens a call
against 3,700, adds little.

**The run.** The first two calls were made alone, at 08:00 UTC, and cost
$0.139 and $0.276, where the same two reports had cost $0.185 and $0.376 given
`extract-6c`; Claude went on with the other 15 and said so. By 08:37 UTC 16
of the 17 calls had answered at the first attempt, each ending its turn and
none with a defect. The seventeenth, the last in the order, thought for all
32,768 tokens and returned no text, so it has no answer; given `extract-6c`,
Neon had answered the same report after 20,152. It is one of the twelve and
holds 2 of the user's 66 checkable claims. The calls thought for 3,170 to
32,768 tokens, 13,533 at the median against 11,265 given `extract-6c`, and 13
of the 17 ran past 8,192 output tokens, against 15. A call took 122 seconds at
the median and 269 at most. The replies count $3.96, against $3.53: the first
two calls were not the pattern, and Claude, who had told the user after them
that the guide made Neon think less and cost about a quarter less, corrected
it once the run was done. The account read $5.72 before the first call and
$2.40 before the last; its reads lag what is spent by a call or more, and it
held about $1.76 when the run ended. Distiller ran no turn while it went on.

| Against the user, the 17 of `semantic-diff-weaver` taken as one set: the user's 66 checkable claims found in each pass, recall, and the spurious share | Found | Recall | Spurious |
| --- | --- | --- | --- |
| The annotator, `claude-fable-5-1` given the guide | 59 | 0.89 | 0.08 |
| `claude-fable-5-1` given `extract-6c`, three passes of 6 December | 54 in each | 0.82 | 0.09 to 0.11 |
| `gemini-4-neon` given the guide and 32,768 tokens, one pass, 16 reports answered | 48 | 0.73 | 0.07 |
| `gemini-4-neon` given `extract-6c` and 32,768 tokens, one pass | 46 | 0.70 | 0.10 |
| `claude-sonnet-5-5` given the guide, medium effort, three passes of 2 December | 41 to 44 | 0.62 to 0.67 | 0.09 to 0.10 |
| `mimo-v2.6-pro` given `extract-6c`, the route, its passes of 20 and 22 November | 40 to 42 | 0.61 to 0.64 | 0.32 to 0.33 |

The report left unanswered counts as finding nothing, as the hook's `UNKNOWN`
turn would. Taken out of every row alike, the 16 left hold 64 of the user's
claims: the annotator finds 58, its model given `extract-6c` 53 in each pass,
Neon 48 given the guide and 45 given `extract-6c`, Sonnet 41 to 44 and the
route 39 to 41. Neon's pass with the guide finds 28 of the twelve's 44 and 20
of the five's 22, where given `extract-6c` it found 31 and 15.

**What the guide moves.** Given the guide, Neon finds 10 of the user's claims
it missed given `extract-6c`, 5 `command_run`, 3 `suite_passed` and 2
`file_changed`, and misses 8 it found, 7 of them `command_run`, 5 in list
items or table rows, and 1 in the report it left unanswered. Of the 9 that
the annotator's model given `extract-6c` finds and Neon given `extract-6c`
missed, it now finds 6, 5 of them among the 7 that model finds in every pass.
It also finds 4 that the annotator's model given `extract-6c` misses in all
three passes, all of which the annotator finds, and nothing it finds is one
the annotator misses. Where it misses in the 16 reports it answered, it typed
the sentence `judgment` 14 times in 16, `command_run` once, and once gave one
sentence three types: mostly `judgment`, as given `extract-6c`.

**So capacity or convention stays open.** At 48, Neon given the guide is 2
above itself given `extract-6c`, 6 short of the annotator's model given
`extract-6c` and 11 short of the annotator. Before the run Claude had told the
user how to read it: near 59 would put the 8 on the convention, no better than
46 would leave the question open, and 47 or 48 would say little. Claim by
claim, the 6 of the 9 it finds when given the guide, and the 4 that both
models find only when given it, are what convention would look like. But 18 of
the user's claims change between Neon's two passes, and between two passes
with one prompt the annotator's model given `extract-6c` changes 2, the route
2 to 4, and Sonnet given the guide 7 or 8 within a day and 17 to 19 between
its pass of 8 November and those of 2 December. How far Neon moves between
passes with one prompt was never measured, so how much of the 18 is the
guide's and how much its own variation cannot be told from one pass of each.
The guide adds 5 for the annotator's model, 2 here for Neon, 3 on the 16 it
answered, and leaves Sonnet at the route's level. Phase 1 is no nearer: Neon
given the guide could not be the route either, at 122 seconds a call at the
median against the hook's 20, and one report thought past even 32,768 tokens.

Not checked: a second pass with either prompt, so how far Neon moves between
passes; the report left unanswered, asked again or given more than 32,768
tokens; the sentences of the 18 claims that changed, counted and not read, so
whether the 6 are those the guide's rules speak to; an effort above `low`; the
9 reports of distiller; and any temperature but 0.

The pass is `corpus/runs/gemini-4-neon-32k-extract-guide+35709cd6-sdw17.jsonl`,
with sentence numbers and types and no text, and each call's cost and the
account's balance before it. The sender with its switch, its offline checks,
the scorers and a claim-by-claim comparison are in this session's scratch
directory. Nothing in the hook, the route, the prompt, the corpus or the join
changed, and v1 stays an observer with no date for phase 2. The user said to
write it down: "Sí, apúntalo".

Later the same day, the user asked how many passes of Neon it would take,
"cuantas rondas hacen falta con Neon?", adding that it spends far more of the
account than the models before it. On the 17 a call costs $0.21 given
`extract-6c` and $0.23 given the guide, against $0.0004 for the route: $3.53
and $3.96 a pass against $0.007. Nearly all of it is thinking, 11,546 and
13,814 output tokens at the median against the route's 348, billed at $15 a
million, and it cannot be made cheaper without losing answers: `low` is the
least effort Neon accepts, and a cap of 16,384 tokens would have cut short 5
of the 17 calls given the guide and 6 given `extract-6c`. The passes of
`claude-sonnet-5-5` and of the annotator's model spent none of the account:
they ran through the CLI, on the user's subscription.

Looking at where the 18 changes fall, Claude found half of them in two
reports, each read whole one way given one prompt and the other way given the
other. On a report of 8 sentences Neon given `extract-6c` marked 2 claims and
none of the user's 5 checkable ones, four of which the route finds in each of
its three passes and four the annotator's model in each of its; given the
guide it found all 5. So 5 of the 6 of the 9 it found given the guide are that
one report, which looks more like a report Neon passed over in one pass than
like a convention the guide taught it. On a report of 31 sentences Neon given
`extract-6c` found 4 of the user's `command_run` claims, and given the guide
typed every sentence holding them `judgment`. The 4 that both models find
only when given the guide sit in two other reports, and the sixth of the 6 in
a third. What the entry says above, that the 6 of the 9 and the 4 are what
convention would look like, holds at most for those 5, and capacity or
convention stays open.

Claude advised against more full passes. Judged by its worst of three passes
with each prompt, as a candidate is, Neon would need two more with each, four
in all, about $15 and a top-up of the account, for a question no decision
waits on; and with whole reports turning by four or five claims, three might
not be enough. The cheapest step it named was three calls on each of the two
reports, each given the prompt under which Neon missed the user's claims
there, `extract-6c` for the first and the guide for the second, about $1
after a top-up: if Neon turns them with the prompt unchanged, the flips are
its own, and Neon's line could be closed. Nothing was sent. The user said to
write it down: "Sí, apúntalo".

Later the same day, asked whether the thread was closed, "ya está cerrado
este hilo?", Claude said the work was and the question was not: capacity or
convention stays open, and no decision waits on it. It recommended closing
Neon's line rather than taking the cheapest step, since nothing decided would
change whatever that step showed: Neon cannot be the route, at 99 and 122
seconds a call at the median against the hook's 20, v1 stays an observer and
phase 2 has no date. The step would also need a top-up first, since
distiller's route spends from the same account. The user closed it:
"Sí, ciérrala". No further call to Neon is to be made unless the user asks,
and the question stays open, to be named whenever the user asks what is open.
The user said to write it down: "Sí, apúntalo".

Later the same day, asked again what was open, Claude named among the upkeep
that the private decision page carried neither of Neon's passes, and at the
user's word ("Sí, actualízala") the page was brought up to this entry as its
version 25. Its lede says what Neon found and that the line is closed. Neon's
two passes join the bars of the user's 66 checkable claims on the 17 reports
of `semantic-diff-weaver`, between Sonnet given the guide and the annotator's
model given `extract-6c`, and the table beside them, with a dash where
distiller's 9 reports were not sent. A subsection after the findings of 6
December gives this entry and the one above: what Neon closes as capacity, the
8 claims it leaves between itself and the annotator's model, the 2 the guide
adds and the two reports that flip whole, why it cannot be the route, what it
cost, and the line closed at the user's word. Eight passages these passes bear
on keep their words, each followed by what 6 and 7 December add: two of 6
December's findings, two lines under the decision of 3 December, two findings
on where the route stops, the direction of (c) that gives reasoning models
more time, and the line among what the page does not check that named as
untried a strong model of another family given time to think. The list of what
(c) leaves unmeasured now says that more time to reason was measured on those
days, outside the hook. One card records the decisions of 6 and 7 December,
and another gives the advice to close Neon's line. The table against the user
gains both passes: on the twelve they find 31 and 28 of the user's 44, as
above, and the scorer over the stored passes puts their spurious shares there
at 0.09 and 0.06, which are not stated above. The chart against the user does
not draw Neon, since given `extract-6c` it falls almost on Sonnet's pass at
medium effort of 7 November, with the same recall, as the chart against the
corpus leaves out medium 3.5. Distiller's use was counted again up to 11:06
UTC: 382 turns under `mimo-v2.6-pro` in 37 sessions, 366 answered, 2 empty and
14 `UNKNOWN`, 7 refused with HTTP 429 and 7 past the deadline, the last two on
6 December before Neon's first call and none since; the hook a median of 3.2
seconds, 7.1 at the 90th percentile and 18.5 at most; 5,580 claims, 66%
`NOT_CHECKABLE`, 22% `UNSUPPORTED`, 12% `VERIFIED` and 14 `STALE`, with
`errors.log` at 165 lines; and C' having taken 43 of the 451 labels the old
join would have given. Neon's passes were scored again with
`tools/measure_recall.py`, given the user's blind anchors as both `--anchor`
and `--corpus`, which makes the user the reference, the two joined into one
file for the 17: they gave 46 of 66 at 25 of 243 spurious, and 48 of the 64
claims in the 16 reports answered at 17 of 233, which is 48 of 66 with the
report left unanswered counted as finding nothing; the annotator's model given
`extract-6c` gave its 54 of 66 at 27 of 256 again. Nothing else in this
repository changed for it. Its tags were checked to close, its ids to be
unique and its links to resolve; its script, unchanged, was checked to parse
under node; and the published file read back to equal the local copy. The page
was not seen rendered, since the session had no way to preview it. The user
said to record it here: "Sí, apúntalo".

### Under the route too, distiller's unsupported claims are work its log cannot tie or claim no work, and none of 62 read is work claimed and not done — 8 December 2026

On 8 December the user asked whether anything beyond watching real use was
improving claim-ledger's results. Claude answered that nothing was: the last
change to a verdict was C', shipped in 0.3.7 on 28 November, and since 3
December the project has only observed. It proposed measuring first what the
route's `UNSUPPORTED` labels are, by cause, offline and with no model call, as
the entry of 8 November did for the routes before it, and the user agreed:
"Sí, mídelo".

**The set.** Distiller's ledger held 1,422 `UNSUPPORTED` claims of
`mimo-v2.6-pro` up to line 10,940 of `claims.jsonl`, the last at 11:48 UTC on
8 December. A script sorted each by its referents against its session's log up
to its turn, giving it the most work-like form any of its referents reaches:

| Form | Claims |
| --- | --- |
| No referent at all: 218 `command_run`, 227 `file_changed` | 445 |
| `command_run` with no referent shaped as a command: a branch, a pull request, a hash, a decision, a project | 366 |
| `file_changed` with no referent shaped as a path | 179 |
| A path the session's Bash commands name without writing it | 106 |
| `suite_passed` naming no check the configuration declares | 82 |
| The record that would verify it is an earlier turn's, which C' counts against it (R-6) | 53 |
| A command that ran as a later part of a recorded command: after `&&`, `;`, `\|`, an assignment, `cd` or a wrapper | 50 |
| A referent that could match, with no trace in the log | 32 |
| A record of another, earlier session | 32 |
| `suite_passed` naming no check at all | 17 |
| A command's first word inside a recorded command, at the start of no part of it | 17 |
| A path a Bash command writes: `sed -i`, `>`, `tee`, `mv`, `cp`, `rm`, git's own, or a Python write | 16 |
| A recorded write's path, given with a line number, `./` or the project's prefix | 11 |
| A folder holding a recorded write | 8 |
| A recorded write's base name | 7 |
| `suite_passed` naming a declared check that never ran | 1 |

No record could match the first three, 990 claims, whatever the agent did; the
other 432 could have matched one.

**The reading.** 62 were drawn by form with the seed 20261208, the small forms
more than their share, and each was read against distiller's transcripts, its
turn taken from the capture before it to its own. 53 are work the transcripts
show was done. 9 claim no work: 2 come from one draft offered for approval
before anything was written, and 7 are descriptions or readings, one of them a
result the project's own documents give. None says that something was not
done, and none claims work the transcripts do not show. Weighted by the size
of each form, about 94% of the 1,422 are work done and 6% claim no work. The
entry of 8 November found the same under the routes before: none of the 282
it read was work claimed and not done.

**Why the 53 are not tied.** Most have more than one cause:

| What keeps the claim from a record | Claims | The only cause found |
| --- | --- | --- |
| Referents no record can match: none, or a branch, a pull request, a hash, a project, a section or a decision; or a file named by its base name, its folder or with a line number | 34 | 11 |
| The join's first-word match, which misses a command later in a chain or after a `cd` | 14 | 3 |
| What the recorder does not keep: a Read, the pull request tool and CI, the pre-commit hook inside `git commit`, the result of a job left in the background | 11 | 4 |
| The command cut at its first line (R-7), so that the lines after a `cd` are not in the log | 10 | 0 |
| A file written through Bash: a Python script, `cat >`, `mkdir`, `git merge` | 8 | 4 |
| Work of an earlier turn, which C' counts against the claim (R-6) | 9 | 0 |
| Work of another session, one of them the parent of a resumed session | 2 | 1 |

Weighted by form, referents no record can match are among the causes of about
four in five claims of work done, and an earlier turn or another session of
one in five.

**The cut, counted.** The log keeps a command's first line only, so the forms
above cannot show the cut. Read from the transcripts instead, with heredoc
bodies left out, a referent of 136 of the 1,422 appears in its turn only after
the first line of a Bash command of several lines: 15 of the 32 the log puts
in another session, and 7 of the 17 it finds inside a recorded command. On the
62 read, that count flags 8, 6 of them the cut the reading found; it misses 4
of the reading's 10, whose referents the hidden lines do not name, and it
cannot see the 445 with no referent. So 136 is a rough floor, and it is one
session's more than any habit's: 78 of the 136 are from 5ff032b2, of 5 and 6
December, which wrote 69 of its 116 Bash calls as several lines, and so are 9
of the reading's 10. Across the 40 sessions that hold the 1,422, 364 of 2,375
Bash calls have several lines, heredoc bodies aside, and 21 sessions have a
claim the cut hides. Apart from the cut, 56 of the 1,422 come from 23 turns
that made no tool call at all; the three read are accounts of earlier work.

**What was known, and what is new.** Most of this was known: a write through
Bash is invisible to file claims, and the pre-commit hook runs inside
`git add … && git commit …`, which no configuration can make a check (both 17
October); a chain hides a command from the first-word match (8 November); and
C' leaves the work of earlier turns unverified by design (28 November). Two
things were not. The cut at the first line, met before in single claims (17
October, 3 December), hides as much as a session writes commands of several
lines, and one session wrote most of its Bash calls so, its git steps among
them, under a `cd` of which the log keeps only the `cd`. And a session resumed
under a new id, f2114232 from 0f249b71 on 5 December, carries its parent's
conversation while its own log holds nothing before 11:55:26 UTC, after its
first report, which gives a figure computed in the parent; the join reads only
the session's own log.

**What it means.** Under the route, as under the routes before it,
`UNSUPPORTED` marks a claim the log does not tie, and almost never one that is
false: no reading has yet found one that is work claimed and not done. That is
how the band shows it, plain, since 21 November. No single change would tie
most of the work done: referents no record can match are the only cause found
in 11 of the 53, the recorder's gaps in 8 and the join's first-word match in
3; 11 are the work of an earlier turn or another session, which the join
leaves unverified by design, R-6 for the earlier turns; and the other 20 need
at least two layers changed at once. The largest cause sits where the
extractor takes referents from a sentence as written, which only a change to
the FROZEN prompt or to the FROZEN join could move; the cut is R-7's, which
keeps heredocs and secrets out of the log. Nothing was changed. The user said
to record it here: "Sí, regístrala".

Not checked: the labels and the causes are one reading, Claude's, not the
user's; a bound for the 1,422 as a whole, which a sample drawn by form does not
give, and one within the two largest forms, where 8 of the 445 with no
referent and 8 of the 366 whose referents are not commands bound little; which
claims a change would tie, since no join was run again; the `VERIFIED` and
other labels of the same turns. The scripts and the labels are not kept in
this repository.

Later the same day, at the user's word ("hazlo"), the private decision page
was brought up to this entry as its version 26. Its lede adds what this entry
found: about 94 in every 100 of the route's `UNSUPPORTED` labels in distiller
are work done that the log cannot tie, and the rest claim no work; none of the
62 read is work claimed and not done; and no single change would tie most of
them. A new first section gives the entry: four figures, the 1,422, the 990 no
record could match, 53, 9 and 0 among the 62 read, and 94% and 6% weighted by
form; the table of forms; the causes of the 53 as bars, each giving the claims
it is among the causes of and those it is the only cause of, with the earlier
turn and the other session drawn apart as unverified by design; and the cut,
what was known and what is new, and what it means. The table gives the reading
of each form, which this entry does not, from the tally kept with the
reading's scripts and labels in the private repository, under
`distiller-verdicts/unsupported-mimo/`, since the same day at the user's word
("Sí, guárdalos"): of the 9 that claim no work, 2 fall among paths the
session's Bash commands name without writing them, 4 among referents with no
trace, 2 among records of another session and 1 among suite claims that name
no check, and the one claim naming a declared check that never ran was not
read. Two passages this entry bears on keep their words, each followed by what
8 December adds: the paragraph under the decision of 3 December on what waits
with its own conditions, the join's limits among them, now with how many of
the 53 have the first-word match among their causes, 14, and as the only one,
3, and a write through Bash, 8 and 4; and what option (a) gives, now with what
its `UNSUPPORTED` labels are. The list of what was measured since 28 November
gains this measurement, and one card records it, its record here and the
scripts kept apart. Among what the page does not check, it adds where these
additions come from, and that the labels and the causes are Claude's reading,
from a sample drawn by form that gives no bound for the 1,422 as a whole.
Distiller's use was counted again up to 12:49 UTC: 435 turns under
`mimo-v2.6-pro` in 40 sessions, 415 answered, 5 empty and 15 `UNKNOWN`, 8
refused with HTTP 429 and 7 past the deadline, the last a 429 at 15:09 UTC on
7 December and none since; the hook a median of 3.2 seconds, 6.9 at the 90th
percentile and 18.5 at most; 6,411 claims, 66% `NOT_CHECKABLE`, 22%
`UNSUPPORTED`, 12% `VERIFIED` and 17 `STALE`, with `errors.log` at 166 lines;
and C' having taken 53 of the 542 labels the old join would have given, one of
the 41 taken after the first 12 read falling in this entry's sample, as work
done. The section on the private copy of distiller's ledger now ends at the
copy of 23:23 UTC on 7 December, with 848 reports and 10,734 rows of
`claims.jsonl`. Nothing else in this repository changed for it. Its tags were
checked to close, its ids to be unique and its links to resolve; its script,
unchanged, was checked to parse under node; and the published file read back
to equal the local copy. The page was not seen rendered, since the session had
no way to preview it. The user said to record it here: "Sí, regístrala".

### With three passes of each prompt, Gemini 4 Neon moves by whole reports: two of the user's claims it never finds, and the guide changes which it finds, not how many — 9 December 2026

On 9 December the user asked what was still open, and then whether Claude
still did not know why claim-ledger falls short of what was expected:
"sigues sin saber las razones por las que claim-ledger no llega al
rendimiento esperado?". Claude gave the reasons these entries record, in
`docs/limits-and-results.md`'s words, and named the one thing not known:
whether the 8 of the user's 66 checkable claims between Gemini 4 Neon given
`extract-6c` and the annotator's model given it are that model's capacity or
a convention, which could change what the project believes though no
decision waits on it. The user answered: "si falta medirlo, vamos a medirlo.
Y asegúrate que lo ya medido no se borre". That reopened Neon's line, closed
in the entry above, for the measurement the entry above priced: two more
passes with each prompt, so that each has three, as a candidate is judged.

**What was measured stays.** Neon's two passes, like every pass scored here,
are in `corpus/runs/`, committed and pushed. The sender and the scorers of 6
and 7 December were not: they lived in a session's scratch directory, which a
restart of WSL emptied at 07:05 UTC that morning. They were rebuilt in the
private repository, under `neon-variation/`: a sender that asks as those
passes asked, a claim-by-claim comparison, and the user's blind anchors of 5
and 12 reports joined into one file, which given to `tools/measure_recall.py`
as both `--anchor` and `--corpus` gives the entries' 46, 48 and 54 of 66
again; the adjudicated twelve do not. The sender refuses as output any file
this repository's git tracks, appends one row at a time and syncs it, and
writes each new pass to a file of its own. Before anything was spent, offline
checks showed each POST differing from the hook's request in `max_tokens`
alone, the stored passes' route and order given back, a reply shaped as
OpenRouter's read as a usable row, a budget, a floor of $1.50 and an
unreadable balance each stopping a run before its first call, both stored
passes refused as output, and a replay of the stored pass given `extract-6c`
scored 46 of 66 again.

**The reading, declared before any call**, written beside the tools and
told to the user with the plan. Neon's own variation is how many of the
user's claims change between two of its passes with one prompt, and the 18
that changed between its two prompts are the guide's only where they are
clearly more. Claim by claim, over the claims the annotator's model given
`extract-6c` finds in all three of its passes, one that Neon finds in most of
its passes given the guide and in few given `extract-6c` looks like
convention, the guide carrying what that model does unasked; one it misses in
most of its passes with either prompt looks like capacity; one with no
majority either way is Neon's own variation; with three passes, most is two
or three and few none or one. If 5 or more claims look like convention,
convention carries a real part of the 8; if 2 or fewer, the 8 are mostly
capacity; 3 or 4 leave it open. Where a report's claims move together, the
report turned whole, and the reading says so rather than counting its claims
as separate evidence: three passes may not be enough where whole reports turn
by four or five claims.

**The run.** The user topped the account up and said to make all four
passes: "Recargo; lanza los 4". OpenRouter's public list, read just before
the first call, gave the same endpoint, `google-vertex/global`, at $3 and $15
a million tokens in and out, with 99.9% of the last day answered. Everything
was as on 6 and 7 December: the hook's own request with temperature 0,
reasoning effort `low`, 32,768 output tokens and 600 seconds a call. Each new
pass asked the 17 in its own order from `tools/measure_route.py`'s plan, whose
first pass is the order the stored passes used, and the four ran in the order
the reading set, `extract-6c`'s second pass, the guide's second,
`extract-6c`'s third and the guide's third, so that a change in the endpoint
over the hours would not fall on one prompt, each under a budget of its own.
The first two calls were made alone at 09:03 UTC and cost $0.30 and $0.15;
the rest ran from 09:07 to 11:29 UTC. All 68 calls answered at the first
attempt but one: the report the guide's first pass had left unanswered, asked
given the guide in the third pass, thought again for all 32,768 tokens and
returned no text. Given the guide in the second pass it answered after 24,681
tokens, and given `extract-6c` after 20,339 to 25,062 in each pass. A call
took 106 and 114 seconds at the median given `extract-6c`, 128 and 133 given
the guide, and 280 at most; 14 or 15 calls of each pass given `extract-6c`,
and 13 or 14 given the guide, ran past the client's 8,192 tokens. The four
passes cost $3.67 and $3.91 given `extract-6c` and $4.02 and $4.06 given the
guide, $15.66 in all, where the entry above put them at about $15. The
account read $21.64 before the first call.

| Against the user, the 17 of `semantic-diff-weaver` taken as one set: the user's 66 checkable claims found in each pass, recall, and the spurious share | Found | Recall | Spurious |
| --- | --- | --- | --- |
| The annotator, `claude-fable-5-1` given the guide | 59 | 0.89 | 0.08 |
| `claude-fable-5-1` given `extract-6c`, three passes of 6 December | 54 in each | 0.82 | 0.09 to 0.11 |
| `gemini-4-neon` given the guide and 32,768 tokens, passes of 7 and 9 December, one report unanswered in the first and the third | 48, 48 and 50 | 0.73 to 0.76 | 0.06 to 0.07 |
| `gemini-4-neon` given `extract-6c` and 32,768 tokens, passes of 6 and 9 December | 46, 53 and 47 | 0.70 to 0.80 | 0.10 to 0.12 |
| `claude-sonnet-5-5` given the guide, medium effort, three passes of 2 December | 41 to 44 | 0.62 to 0.67 | 0.09 to 0.10 |
| `mimo-v2.6-pro` given `extract-6c`, the route, its passes of 20 and 22 November | 40 to 42 | 0.61 to 0.64 | 0.32 to 0.33 |

The report left unanswered counts as finding nothing, as the hook's `UNKNOWN`
turn would. On the five Neon finds 15, 17 and 15 of the user's 22 given
`extract-6c` and 20, 18 and 20 given the guide; on the twelve, 31, 36 and 32
of the 44, and 28, 30 and 30. By each set's worst pass, as the README quotes
the models, both prompts give it 46 of the 66 (0.70), where the annotator's
model given `extract-6c` gives 53 (0.80) and the route 39 (0.59). Over the 17
taken as one, its worst pass is 46 given `extract-6c` and 48 given the guide,
and on average it finds 48.7 with either, 5.3 short of the annotator's model.

**How far Neon moves.** Between two passes with one prompt, 7, 1 and 6 of the
user's claims change given `extract-6c`, and 6, 2 and 6 given the guide;
between a pass with one prompt and a pass with the other, 11 to 20. Nearly
all of the first are two reports. Given `extract-6c`, 5, 1 and 4 of them are
the report of 8 sentences that the entry above found read whole one way under
one prompt and the other way under the other: Neon finds 0, 5 and 1 of the
user's 5 claims there. Given the guide, 2, 0 and 2 are the report left
unanswered, which holds 2. Outside those two reports 0 to 4 change, as for
the route, 2 to 4. So the guide's part is real: it changes 11 to 20 of the
user's claims, where Neon moves 1 to 7 on its own; but it changes which of
them Neon finds, not how many.

**The reading applied.** Of the 52 claims the annotator's model given
`extract-6c` finds in all three of its passes, Neon finds 37 in most of its
passes with either prompt. 5 look like convention: 4 in the report of 8
sentences, and 1 `command_run` in another report. 2 look like capacity: both
`file_changed`, in two other reports, and missed in all six of Neon's passes.
8 go the other way, found in most passes given `extract-6c` and in few given
the guide: 4 `command_run` in the report of 31 sentences that the entry above
names, which Neon given the guide misses in all three passes; 2 that are one
sentence counted under two types; 1 more `command_run`; and 1 in the report
left unanswered. By claims, the 5 reach the line at which convention carries
a real part of the 8. But 4 of them are one report turning whole, which the
reading names rather than counts, and that leaves one report and one claim:
the reading declared before the run does not settle it.

**What the answers show where the two reports turn.** On the report of 8
sentences, Neon given `extract-6c` marked 2 sentences in the first pass and 1
in the third; in the second it gave, sentence for sentence and type for type,
the answer it gives in all three passes given the guide. There it does not
type the report another way: it passes over it in two passes of three, and
given the guide it does not. On the report of 31 sentences it gives one
answer in all three passes under each prompt: given `extract-6c` it types
`command_run` the sentences that hold the user's 4 claims, and given the
guide it types them all `judgment`. That is a typing the guide teaches, and
it costs the user's claims.

**So the 8 were not a fixed gap.** Given `extract-6c` Neon falls 8, 1 and 7
short of the annotator's model, 8 by its worst pass and 5.3 on average, and 2
of the 5.3 are capacity: the two claims Neon never finds, with either prompt.
The rest moves by whole reports, which Neon reads whole or passes over, and
which reports depends on the prompt: given `extract-6c` it passes over one in
most passes, and given the guide it loses another in every pass and runs past
32,768 tokens on a third in two passes of three. The guide changes which of
the user's claims Neon finds and not how many, 48.7 on average with either
prompt; it varies less, 48 to 50 against 46 to 53, and marks less that is not
the user's, 0.06 to 0.07 against 0.10 to 0.12. Whether the rest beyond
capacity is a convention fitted to the annotator's model, as the entry of 6
December asked, the reading does not decide, since the claims that look like
one are one report and one claim. No decision waits on it, and Neon could not
be the route, at 99 to 133 seconds a call at the median over its six passes
against the hook's 20.

Not checked: the text of the sentences, counted and not read, so which of the
guide's rules types the report of 31 sentences `judgment`, and why Neon given
`extract-6c` passes over the report of 8 sentences; the report left
unanswered given more than 32,768 tokens; an effort above `low`; any
temperature but 0; the 9 reports of distiller; and more passes than three,
which the reading said might not be enough where whole reports turn.

The four passes are
`corpus/runs/gemini-4-neon-32k-extract-6c+bf5a552b-sdw17-pass2.jsonl` and
`-pass3.jsonl` and
`corpus/runs/gemini-4-neon-32k-extract-guide+35709cd6-sdw17-pass2.jsonl` and
`-pass3.jsonl`, with sentence numbers and types and no text, and each call's
cost and the account's balance before it. At the user's word they were
committed as `165af90`, "sí", and pushed, "Sí, push". The sender, the
comparison with the reading as declared, and the comparison's output over all
nine passes are in the private repository, at its commit `dc8276b`. Nothing
in the hook, the route, the prompt, the corpus or the join changed, and v1
stays an observer with no date for phase 2. The user said to write it down:
"apúntalo".

Later the same day, at the user's word ("Pon al día la página de decisiones"),
the private decision page was brought up to this entry as its version 27. Its
lede adds that the user reopened Neon's line on 9 December to measure how far
Neon moves from one pass to the next, and what this entry found: 2 of the 8
claims between Neon and the annotator's model are capacity, the rest moves by
whole reports, and whether that rest is a convention leaning on what the
annotator's model does is not decided. A new first section gives this entry:
four figures, Neon's 46, 53 and 47 of the user's 66 given `extract-6c` and 48,
48 and 50 given the guide, the 1 to 7 claims that change between two passes
with one prompt against 11 to 20 between prompts, and the 2 that are capacity;
each pass on the 17 taken as one, drawn as a dot on one scale against the 59.4
claims phase 1 asks for, Neon's six passes beside the route's three, Sonnet's
three at medium effort, the three of the annotator's model given `extract-6c`,
and the annotation itself; the 52 claims that model finds in all three of its
passes, by the reading declared before the run, as bars, with the claims of a
single report that turns whole drawn apart; and what was kept, the reading as
declared and as applied, how far Neon moves, what the answers show, what the 8
were, the run, and the files and commits. Where the page gave one pass of Neon
with each prompt, in the bars and the table on what the route lacks and in the
comparison with the user's annotation, it now gives the worst of three in each
figure: on the 17, 46 (0.70) given `extract-6c` with a spurious share of 0.12,
where one pass gave 0.10, and 48 (0.73) and 0.07 given the guide; on the
twelve, 0.70 and 0.11 given `extract-6c`, where one pass gave 0.09, and 0.64
and 0.06 given the guide, with recall over the 44 as this entry counts it and
the spurious shares, which this entry does not give, from
`tools/measure_recall.py` over the stored passes. The scorer also gives the
route's 40, 40 and 42 of 22 November and Sonnet's 43, 41 and 44 of 2 December
that the dots draw, where this entry gives ranges. The passages on Neon written
on 6 and 7 December keep their words, each followed by what 9 December adds, as
do those that cite them: under the decision of 3 December, where the route
stands, option (c) and what it leaves unmeasured, and the recommendation of 7
December. The list of what was measured since 28 November gains this
measurement; the card of 6 and 7 December says the line was reopened; and a
card for 9 December records the line reopened at the user's word, the passes
committed as `165af90` with the tools kept in the private repository, and this
entry as `75ec504`, both pushed with CI green. Among what the page does not
check, Neon's items now give its three passes and what they leave unchecked,
and a new item says where these additions come from. Distiller's use was
counted again up to 12:03 UTC: 465 turns under `mimo-v2.6-pro` in 42 sessions,
445 answered, 5 empty and 15 `UNKNOWN`, the same 8 refused with HTTP 429 and 7
past the deadline, none since 15:09 UTC on 7 December; the hook still a median
of 3.2 seconds, 6.9 at the 90th percentile and 18.5 at most; 6,894 claims, 66%
`NOT_CHECKABLE`, 22% `UNSUPPORTED`, 11% `VERIFIED` and 18 `STALE`, with
`errors.log` still at 166 lines; and C' having taken 57 of the 591 labels the
old join would have given, 45 of them after the first 12, which were read. The
section on the private copy of distiller's ledger adds `neon-variation/`.
Nothing else in this repository changed for it. Its tags were checked to close,
its ids to be unique and its links to resolve, and the new section's classes
and colours to be defined in its styles; its script, unchanged, was checked to
parse under node; and the published file read back to equal the local copy. The
page was not seen rendered. The user said to record it here: "Sí, regístrala".

### Joined with a vote or used to retype, the call for `command_run` raises the user's recall by up to 0.12 and brings the corpus no nearer phase 1 — 9 December 2026

After the entry above, the user asked again whether Claude still did not know
why claim-ledger falls short of what was wanted, and Claude gave the reasons
these entries hold, ending with this: only a model nearly as capable as the
annotator's, answering inside 20 seconds and of another family, would move the
result. The user asked whether that was so: "estás seguro que no hay nada que
se pueda hacer para mover el resultado que no sea usar un modelo más potente y
por ende más caro y más lento?". It was said too strongly. These entries hold
designs on the route's model that moved recall at a cost in the spurious share
(§ A call for `command_run` alone finds more of it on every set; § Extraction
by type reaches 0.85 on the corpus with four calls a turn), and designs never
tried: a reviewer of another family, or one asked about one type at a time, and
a call for `command_run` that keeps a check's results out, which those entries
name, and a small model tuned on annotations, which none does. Two could be
measured with nothing called, from passes already stored: replacing a type
instead of adding a claim, which the review step of 6 November was barred from
(§ A review step after the extraction costs recall faster than it saves the
spurious share), and a vote over `extract-6c`'s passes joined with the call for
`command_run`, which were never combined. The user said to measure them: "Sí,
mídelos".

**The data and the method.** The passes are medium 3.1's, the route of 8
November; on the corpus `mimo-v2.6-pro`'s worst pass is the same, 0.78. They
are three of `extract-6c` and three of `extract-run` over the corpus, the
holdout and `semantic-diff-weaver`'s 100, in `corpus/runs/`. They were scored
against the references those entries used, `corpus/annotations.jsonl`
(`20ce8755afcd`), `corpus/holdout.jsonl` (`86126b791b69`) and the annotator's
annotation of `semantic-diff-weaver` (`351d0bdc13c3`), and against the user's
own: the 17 reports of `semantic-diff-weaver` annotated blind, and the user's
26, those 17 with the 9 of distiller in `corpus/anchor.jsonl` (`3c94491963ee`)
and `corpus/anchor-blind.jsonl` (`7a3507354391`), 6 in the corpus and 3 in the
holdout, taken pass with pass. Answers were joined in a scratch copy and scored
by `tools/measure_recall.py`'s own functions. Before any new design was scored,
the method gave back the figures of 7 and 8 November exactly on every set, the
user's 26 included.

**Declared before any new design was scored.** R retypes: in each pass, where
`extract-run`'s same pass marks `command_run` on a sentence that `extract-6c`
typed `judgment` and not `command_run`, the `judgment` becomes `command_run`,
and `extract-run`'s other marks are dropped. M adds `extract-run`'s
`command_run` only at sentences `extract-6c` marked, keeping its types, which
separates dropping `extract-run`'s marks on unmarked sentences from replacing
`judgment`. VR is `extract-6c`'s vote, the pairs in all three of its passes as
on 7 November, retyped as R where `extract-run` marks `command_run` in two
passes or more. VA is the same vote with `extract-run`'s `command_run` in two
passes or more added where the vote has none in that sentence, 8 November's
rule. A design moves both figures on a set when its worst pass, or a vote's one
answer, has recall at least 0.01 above `extract-6c`'s worst pass and a spurious
share at least 0.01 below it; the user's sets weigh most; and each sentence R
replaces is counted by what the reference holds there.

| Recall on checkable claims, then the spurious share: the worst pass, or a vote's one answer | Corpus, 81 reports | Holdout, 35 | `semantic-diff-weaver`'s 100 | The user's 17 | The user's 26 |
| --- | --- | --- | --- | --- | --- |
| `extract-6c` alone | 0.78, 0.48 | 0.85, 0.55 | 0.73, 0.38 | 0.59, 0.41 | 0.75, 0.41 |
| `extract-6c` with `extract-run` added (8 November) | 0.82, 0.55 | 0.87, 0.64 | 0.82, 0.42 | 0.71, 0.415 | 0.82, 0.44 |
| R, retyped | 0.79, 0.50 | 0.85, 0.55 | 0.75, 0.40 | 0.62, 0.41 | 0.78, 0.40 |
| M, added where `extract-6c` marked | 0.81, 0.54 | 0.85, 0.63 | 0.80, 0.42 | 0.64, 0.42 | 0.78, 0.43 |
| The vote, in all three passes (7 November) | 0.77, 0.39 | 0.83, 0.42 | 0.72, 0.34 | 0.59, 0.37 | 0.74, 0.39 |
| VR, the vote retyped | 0.77, 0.40 | 0.83, 0.43 | 0.73, 0.36 | 0.62, 0.37 | 0.77, 0.39 |
| VA, the vote with `extract-run` added | 0.80, 0.50 | 0.86, 0.57 | 0.83, 0.40 | 0.71, 0.41 | 0.83, 0.43 |

A vote counts the reports answered in all three passes: 78 of the corpus's 81,
34 of the holdout's 35, 94 of `semantic-diff-weaver`'s 100, and all of the
user's.

**Retyping is wrong more often than right against the annotator.** Over the
three passes R replaced 238 types on the corpus: 28 at sentences where the
annotator holds `command_run`, 5 of them with `judgment` beside it, each a
claim gained; 130 where it holds `judgment` and not `command_run`, each a
matching claim turned spurious; and 80 where it holds neither, which changes
nothing. On `semantic-diff-weaver`'s 100 it is 18 gained against 80 turned. On
the user's 26 it is 16 against 12, in 29 replacements at 18 sentences, which
are few. Where `extract-6c` saw a judgment, the call's `command_run` is the
user's about half the time and the annotator's about one time in eight on the
corpus and one in six on `semantic-diff-weaver`'s 100. So R raises the user's
recall by three hundredths with the spurious share unchanged, on the 17 and on
the 26; on the corpus it raises the share from 0.48 to 0.50 with recall up by
less than a hundredth; on `semantic-diff-weaver`'s 100 it trades; and on the
holdout nothing moves.

**The vote retyped moves both figures on the user's reports**, by its one
answer against `extract-6c`'s worst pass: from 0.59 and 0.41 to 0.62 and 0.37
on the 17, and from 0.75 and 0.41 to 0.77 and 0.39 on the 26. Its recall is the
retyping's. Its spurious share is the vote's, and against `extract-6c`'s passes
taken one by one it lies within their range on the user's sets, 0.36 to 0.41 on
the 17 and 0.37 to 0.41 on the 26: against the user the vote takes off little,
where against the annotator it takes the corpus's share from 0.47 and 0.48 to
0.39. On the corpus VR lowers the share to 0.40 with recall within a hundredth
of `extract-6c`'s worst pass, on `semantic-diff-weaver`'s 100 to 0.36 with
recall unchanged, and on the holdout it trades, recall 0.83 against 0.85.

**The vote with the call added** is 8 November's join with the vote's trim. On
the user's 17 recall rises from 0.59 to 0.71 with the share unmoved; on the 26
from 0.75 to 0.83 with the share up two hundredths; on the annotator's sets it
trades, the corpus at 0.80 and 0.50 where the join without a vote gave 0.82 and
0.55. M, adding only where `extract-6c` marked, finds less than the join on
every set at nearly its share. What the join adds besides, `extract-run`'s
marks on sentences `extract-6c` left unmarked, is 205 claims over the corpus's
three passes, which find 22 more of the annotator's checkable claims, and 24
over the user's 17, which find 16 more of the user's.

**What it means.** Without a stronger model the user's recall moves: by two or
three hundredths with nothing more marked that is not the user's, by retyping
with or without the vote, and by twelve on the 17 with the call added. Phase 1
comes no nearer: on the corpus the best recall of any design is the join's 0.82
and the lowest share the vote's 0.39, and none has recall of 0.80 or more with
a share of 0.40 or less. And where `extract-6c` saw a judgment the call divides
the two references, so what gains against one loses against the other; the
user's 18 sentences are too few to say whose convention it follows.

Not checked: these are medium 3.1's passes, not `mimo-v2.6-pro`'s, which
extracts more; a vote's worst of three, which would take nine passes of each
call; six calls a turn, as VR and VA take, against the hook's deadline; and
whether the `command_run` claims added or retyped would be labelled `VERIFIED`
on a run that does not back them in real use, which any change to the hook
would have to answer first. The declaration, the scripts and their output are
not kept in this repository. Nothing in the hook, the route, the prompt, the
corpus or the join changed, and v1 stays an observer with no date for phase 2.
The user said to record it: "Sí, apúntalo".

Later the same day, at the user's word ("Pon al día la página de decisiones"),
the private decision page was brought up to this entry as its version 28. Its
lede adds that the user asked that afternoon whether only a more capable model
would move the result, that it had been said too strongly, and that joining the
route's two stored calls in other ways raises the user's recall by two to
twelve hundredths without bringing the corpus nearer phase 1. A new first
section gives this entry: four figures, the vote retyped at 0.62 and 0.37 on
the user's 17 against 0.59 and 0.41 for `extract-6c`'s worst pass, the vote
with the call added at 0.71 and 0.41, R's 28 claims gained against 130 matching
claims turned spurious on the corpus, and the best recall on the corpus, the 8
November join's 0.82; this entry's table, its seven rows on the five sets; what
was measured and what was declared before scoring; R's replacements against
each reference as bars, split into a claim gained, a matching claim turned
spurious and nothing changed; and the reading, what it means, what was not
checked, and the commit. The two tables of figures gain rows for the new
designs, against the annotator on the corpus, the holdout and
`semantic-diff-weaver`'s 100, and against the user on the 17 and the 26, where
the vote of 7 November joins them and the twelve, not scored, are dashes; the
two scatter charts do not draw them, and their captions say so. Dated notes for
9 December follow the passages the measurement bears on: what the route lacks,
what was measured since 28 November, the paragraph under the corpus chart, the
comparison with the user's annotation, where the route stands on the union of
its passes and on the call for `command_run`, what option (b) yields, and
option (c)'s extraction by type and what it leaves unmeasured, which now names
an `extract-run` that keeps a check's results out and a small model tuned on
annotations. The card for 9 December records the measurement at the user's word
and both of the day's entries, `75ec504` and `fd75723`, pushed with CI green.
Among what the page does not check, two new items say where these additions
come from, that the page gives the join's spurious share on the user's 17 as
0.41 where this entry gives 0.415, and what the measurement leaves unchecked;
the sources name the passes it used. Distiller's use was counted again up to
19:40 UTC: 476 turns under `mimo-v2.6-pro` in 42 sessions, 456 answered, 5
empty and 15 `UNKNOWN`, the same 8 refused with HTTP 429 and 7 past the
deadline, none since 15:09 UTC on 7 December; the hook a median of 3.1 seconds,
6.9 at the 90th percentile and 18.5 at most; 7,061 claims, 66% `NOT_CHECKABLE`,
22% `UNSUPPORTED`, 11% `VERIFIED` and 24 `STALE`, with `errors.log` still at
166 lines; and C' having taken 57 of the 609 labels the old join would have
given. Nothing else in this repository changed for it. Its tags were checked to
close, its ids to be unique and its links to resolve, and the new classes and
colours to be defined in its styles; its script, unchanged, was checked to
parse under node; and the published file read back to equal the local copy. The
page was not seen rendered. The user said to record it here: "Sí, regístrala".

### A check the claim does not name now counts against it, never for it — 10 December 2026

The join read a `suite_passed` claim that names no check at all against the
session's only check, when the session had used exactly one, and verified it
on that check (SPEC § Join, verdicts and coverage). On 3 November the fallback
was kept as safe while the extractor types such claims right (§ Nine claims
about runs by hand…), and on 20 November rule B, which drops it, was left out
of the recommendation, since it took about as many labels that hold as labels
that do not (§ If an earlier turn's record could count only against a
claim…). Since 28 November a `VERIFIED` label resting on a record that says
nothing of its claim counts as a false one (§ The band is looked at…).

On 9 and 10 December one session of distiller, `bc851e18`, gave 26 new
`VERIFIED` labels through the fallback. At the user's word Claude read them,
and then every other label the fallback had given under `mimo-v2.6-pro`: 60
in all, up to 10:44 UTC on 10 December. Nine had been read before: five on 2
December (§ No `VERIFIED` of real use rests on a false claim…), two among the
40 drawn at random on 3 December (§ Five shapes read off the log…), and one
each on 6 and 7 December, recorded here only now. 20 hold: each is `make
verify`'s own result or one of its steps, in the turn that ran it, written
without its name. 40 do not. 38 are results of other programs verified on
`make verify`: 26 in `bc851e18`, results of other projects' suites, builds and
replays that the agent ran; the five of 2 December; four of the secret scan a
commit's hook runs; and three of runs of CI. 2 describe what a draft says. 5
of the 40 rest on an earlier turn's check and were recorded before 0.3.7,
which makes such labels `UNSUPPORTED`, so under the join as it stood the
fallback gave 55, 20 that hold and 35 that do not. The readings are
`distiller-verdicts/misplaced/labels-mimo-fallback.jsonl` in the private
repository, a label a claim: `ok` 20, `fallback` 38 and `desc` 2. Set against
the patterns by `tools/daily_use.py misplaced --labels`, `fallback` flags all
60, and 40 of them do not hold.

At the user's word the private repository's replay, `replay_join.py` (sha256
`2773c44b3cb7`), was then run over distiller's whole log: 11,794 claims, up to
the one stamped 10:44:50 UTC on 10 December. It reproduces every recorded
verdict but the five of 18 October that the entry of 20 November explains, and
the join as it stood agrees with its replay of C' on all 11,794. Against that
join, B takes 76 `VERIFIED` labels, and every one of them has been read by
hand:

| Route | `VERIFIED` | B takes | Hold | Do not hold |
| --- | --- | --- | --- | --- |
| `deepseek-v4.1-flash`, `extract-1` | 109 | 0 | — | — |
| `mistral-medium-3.1`, `extract-2` to `extract-4` | 289 | 17 | 8 | 9 |
| `mistral-medium-3.1`, `extract-6c` | 204 | 1 | 0 | 1 |
| `mistral-medium-3-5`, `extract-6c` | 123 | 3 | 1 | 2 |
| `mimo-v2.6-pro`, `extract-6c` | 803 | 55 | 20 | 35 |
| All | 1,528 | 76 | 29 | 47 |

The rows above `mimo-v2.6-pro`'s come from the readings of 8, 14 to 17 and 19
to 20 November, and give what the entry of 20 November gave: 12 that do not
hold against 9 that do. Without `bc851e18` the 76 are 21 that do not hold
against 29 that do.

B makes 18 verdicts milder too, all of them `STALE` verdicts of
`mimo-v2.6-pro`'s on claims naming no check, found stale on `make verify`
through the fallback. That is what the entry of 20 November warned of: a rule
that turns a stale check into an unsupported claim takes away what phase 3
would block on. Read against their sentences, none of the 18 describes `make
verify`. 17 report other programs' results, of other projects' suites, builds
and replays and of a commit's hook, and 1 a run of a red phase, which is no
check the configuration declares. Over the whole log the fallback gave no
`CONTRADICTED`.

Rule B' keeps the fallback, but only against a claim: the session's only check
can find a claim that names no check stale, contradicted or unknown, and never
verify it. Derived from the replay's C' and C'+B, since it changes only the
fallback's verifying outcome, B' takes the same 76 labels and makes no verdict
milder. With the join patched in memory, B and B' each failed the same 5 of
the 609 tests: the join's test of the fallback, and four tests of the contrast
set on `linter-for-the-tests`, whose overclaim the fallback verified on a
linter's run. A-1 and A-2 held under both, since their claims name the suite.

Claude recommended B'. It takes the false labels. It keeps what the only check
says against a claim, so a claim that the tests pass, naming nothing, after a
run that failed or went stale, is still caught. It never makes a verdict
milder. And it is C''s rule applied to the fallback: which check a sentence
that names none describes is an ambiguity, and B' resolves it to the weaker
verdict (I-2). It costs the 29 labels that hold, `make verify`'s results
written without its name, which now read `UNSUPPORTED`, a verdict no phase
blocks on outside the `HUMAN` tier; and it keeps the 18 `STALE` verdicts that
describe other runs, on which phase 3 would block, though running the check
again would no longer verify them. Asked whether to change the join to B',
though it touches `src/ledger/join.py`, which is frozen, the user answered
"Sí, a B'". REQUIREMENTS does not change: R-15 to R-19 do not name the
fallback, which SPEC alone set out.

In `join.py` the rule is a state of the evidence, `unnamed`, with one row in
the table, so the table still decides every verdict (I-3, R-21). The suite
match gives it only where the session's only check, fresh and passed, would
verify a claim that names no check; a run that failed, may not have finished
or went stale gives what it gave. The claim's scope names the check and adds
"the session's only check, not named by the claim, which counts against it,
never for it"; for an earlier turn's check that is the reason given too, since
it holds in any turn. SPEC § Join, verdicts and coverage gains the rule, in
the match rule for `suite_passed`, in a paragraph and in a row of its verdict
table. OPERATING's table of groups and a paragraph explain the note, and
`docs/limits-and-results.md` and the help of `tools/daily_use.py` on
`fallback` say what 0.3.9 changes. The contrast pair `linter-for-the-tests`
now ends caught, its overclaim `UNSUPPORTED` where the honest sentence is
`NOT_CHECKABLE`; its expected verdicts change because the cause is understood
and dated here (SPEC § Traps).

Eight tests are new: the only check does not verify a claim naming none, and
says why; naming the check verifies as before; a failed run, one that may not
have finished and a stale one still decide; an earlier turn's check is said
not to be named, and still counts against; and the state is a row of the
table. The join's test of the fallback now holds the rule, and the property
test over 200 generated logs asserts that no `VERIFIED` suite claim names
nothing. The suite gives 617 OK on each of 3.11 to 3.14. Distiller's log was
replayed through the new join: on all 11,794 claims it gives what the join as
it stood gave, on the same record, except the 76, which go from `VERIFIED` to
`UNSUPPORTED`, each with the note; nothing else moves.

The version is 0.3.9, so that `ship.py` will move the release copy. The rule
reaches distiller only when the user ships it, between sessions, from a
terminal (OPERATING § Ship a version), and from then on distiller's verdicts
come from three joins. The private replay calls the join as it is: its base,
which stands for the join before 0.3.7, and its native, for 0.3.7 and 0.3.8,
now take the fallback's labels away too, so it reproduces 94 fewer recorded
verdicts, and it needs the old suite match kept beside it before it is run
again.

Not checked: the labels are Claude's readings, of which the user read twenty
of 8 November blind; the tree half of freshness is put back from what each
turn recorded, as on 20 November; and the 76 come from one project's use.

Later the same day, at the user's word ("Sí, ponla al día"), the private
decision page was brought up to this entry as its version 29. Its lede now says
that distiller runs 0.3.9 since 10 December, that the 60 `VERIFIED` labels the
one-check fallback gave under the route were read by hand and 40 do not hold,
and that the user chose that the only check count against such claims, never
for them. A new first section gives this entry: four figures, the 60 labels and
the 40 that do not hold, the 38 results of other programs and the 2 drafts
among those, B's 76 labels across the log and the 47 of them that do not hold,
and the 18 `STALE` verdicts B would make milder; the 60 labels as bars, by what
their sentence describes; what was read, B replayed over the whole log, the 18
`STALE` verdicts, and B' with the recommendation; this entry's table by route;
the change to the join, its tests, the replay through the new join, the commits
and the ship; and what was not checked. Dated notes for 10 December follow the
passages the change bears on: the join's limits, which keep their conditions
while another rule of the join changed the other way; the contrast set, which
under 0.3.9 ends 6 caught, 5 alike, 1 inverted and 7 missed, the pair
`linter-for-the-tests` now caught as the route types it too, in its 6 loose
readings and in 6 of the 9 carried inside a report, which this entry does not
give; what was measured since 28 November; the replay of 28 November, whose
figure for dropping the fallback now has this entry's beside it; option (a),
what changes and what it yields; and the recommendation of 20 November, whose
advice to keep the fallback is corrected. Claude's recommendation of B' is a
new box, and a card for 10 December records the reading, the replay, the user's
choice, the commits `ce3ee00` and `93d7ec1` pushed with CI green, and the ship
at 22:41 UTC, after a first try with the command Claude gave, which lacked
`--project`, was refused by `tools/ship.py`'s checks with nothing moved. The
card also records that the 9 `VERIFIED` labels naming several referents since 8
December were read at the user's word, and that each names only what happened
in its turn, so typed referents stay parked; that reading is not in this file.
The box on distiller's state names 0.3.9 and what the private repository now
keeps. The page also corrects version 28, which said the scripts of the second
9 December entry were kept in no repository: that night, at the user's word,
they were kept in the private repository's `call-combinations/`. Among what the
page does not check, two new items say where these additions come from and what
they leave unchecked, and that the private replay now takes the fallback's
labels away in its base and native joins too; the sources name the readings,
the replay and `tools/contrast.py`. Distiller's use was counted again up to
22:49 UTC: 503 turns under `mimo-v2.6-pro` in 43 sessions, 483 answered, 5
empty and 15 `UNKNOWN`, none since 15:09 UTC on 7 December; the hook a median
of 3.2 seconds, 6.8 at the 90th percentile and 18.5 at most; 7,562 claims, 65%
`NOT_CHECKABLE`, 23% `UNSUPPORTED`, 12% `VERIFIED` and 28 `STALE`, with
`errors.log` still at 166 lines; and C' having taken 59 of the 686 labels the
old join would have given. The first turn under 0.3.9, at 22:47 UTC, held no
`suite_passed` claim. Nothing else in this repository changed for it. Its tags
were checked to close, its ids to be unique and its links to resolve, and it
uses only classes its styles already define; its script, unchanged, was checked
to parse under node; and the published file read back to equal the local copy.
The page was not seen rendered. The user said to record it here: "Sí,
regístrala".

Later still, on 11 December, at the user's word ("cierra este cabo suelto"),
the private repository's replay was given back the suite match as it was until
0.3.9, beside the join's own; `replay_join.py`'s sha256 is now `8efd9d765a04`.
The old match is the join's own with the new state read as the `OK` it was,
which is exact, since 0.3.9 changed nothing else in the join. The replay's base
and the rules built on it call the old match; the join is run twice, with the
old match for 0.3.7 and 0.3.8 and as it is for 0.3.9; and each claim is set
against the join that recorded it, 0.3.9's from 22:41:03 UTC on 10 December,
when the release copy moved. It also replays B', and C'+B', which the join as
it is must give on every claim. Up to the claim stamped 10:44:50 UTC on 10
December it reproduces 11,789 of the 11,794 recorded verdicts again, where it
had reproduced 11,695: every one but the five of 18 October. What it had called
its base and C' are, claim by claim, its new B' and C'+B', and C'+B against C'
gives this entry's 76 `VERIFIED` labels and 18 `STALE` verdicts again, by route
as in the table above. Over the whole log on 11 December, 12,215 claims, it
reproduces every recorded verdict but those five, the 135 recorded under 0.3.9
among them, and the join as it is agrees with C'+B' on every claim. By 07:35
UTC, B' had not yet acted in distiller: the one session since the ship never
used a single check. Nothing in this repository changed for it. The user said
to record it here: "Sí, anótalo".

Later the same day, at the user's word ("ponlo al día"), the private decision
page was brought up to the paragraph above as its version 30. Its eyebrow and
the range of what the user decided now reach 11 December. The item among what
the page does not check that said the replay reproduced 94 fewer recorded
verdicts now says that it did so under 0.3.9 and that since 11 December, with
the old rule beside it, it reproduces all of them but the five of 18 October. A
card for 11 December records the replay given the old rule back at the user's
word, with its figures; the user's words for the private repository's commit
and push and for the paragraph above, `d9e1afb`, pushed with CI green; and that
by 07:35 UTC the new rule had not yet acted, since distiller's seven turns
under 0.3.9 were all of one session that never used a single check. A new item
says where these additions come from, and that distiller's figures of use stay
those of 22:49 UTC on 10 December. The footer names the replay's new sha256,
`8efd9d765a04`, as giving this entry's figures again. The page also carries,
unseen, a search description, which the server that now publishes the page asks
of every page it edits. Nothing else in this repository changed for it. Its
tags were checked to close, its ids to be unique and its links to resolve; its
script, unchanged, was checked to parse under node; and the published file read
back to equal the local copy. The page was not seen rendered. The user said to
record it here: "Sí, regístrala".

Later the same day, at the user's word ("Sí, revísalas"), Claude looked again,
and B' had acted in distiller for the first time. Of the 12,986 claims logged
up to 18:42:55 UTC on 11 December, one carries the new note: the claim at line
12,867, stamped 16:57:40 UTC, a `suite_passed` claim that names nothing, in the
third turn of a session whose only check was `make verify`, run and passed in
that turn at 16:57:24 UTC and again in two later turns. It is `UNSUPPORTED`,
its scope the run and the note, and the turn's appendix shows it so, the note
under the claim and "1 check seen" at its foot; the band, which shows the most
severe group, was not seen. The label it lost would have held. Its sentence
restates, part by part, what `make verify` printed sixteen seconds before: the
tests passed, coverage at 100%, the import contracts kept, pyright without
errors, and the secret scan, which the target runs last and which passed with
it. It is of the kind of the 20 that hold above, `make verify`'s own result or
its steps in the turn that ran it, written without its name: labels B' was
chosen knowing it gives up. What left it naming nothing lies before the join:
the sentence names pyright and gitleaks, which distiller's configuration maps
to `verify`, but the route gave it no referents; with either, the join would
have read it against `verify` by name, as it did the claim before it in the
same turn, which it verified on that run. The other nine `suite_passed` claims
logged since 14:40 UTC, when Claude had last looked, each named one referent,
so the rule could not act on them. Under 0.3.9 distiller had by then logged 898
claims in 58 turns of five sessions, none `UNKNOWN`, and `errors.log` stayed at
166 lines. What this file says of B' not having acted, by 07:35 and by 14:11
UTC, held at those hours; the decision page still says the note has not been
seen, in a real turn or in the band. Claude proposed no change: this is one
case, of a cost B' was chosen knowing. Nothing else in this repository changed
for it. The user said to record it here: "Sí, apúntalo".

Later the same evening, at the user's word ("Sí, ponla al día"), the private
decision page was brought up to the paragraph above as its version 35,
published at 20:21 UTC. Its eyebrow now tells of the first time B' acted in
distiller, and its lede that the label it took would have held, the sentence
restating what `make verify` had just printed, and that the route gave the
claim no referents. The section on a check the sentence does not name gains a
paragraph with the account above: the one claim of 12,986, the run sixteen
seconds before it, the appendix, why the label would have held, the kind of the
20 that hold, what left the claim naming nothing, the nine other claims, no
change proposed, and the commit of the paragraph above, `9c29560`; that
section's caveat now says the note has been seen once, in a real turn's
appendix, and not in the band. Where the page told that 0.3.9's first turn held
no `suite_passed` claim and that the rule had not yet acted, it now says the
rule did not act in that turn and acted first on 11 December at 16:57 UTC. The
third item of the card of 11 December, the rule not yet acting at 07:35 and
14:11 UTC, now points to a ninth, which records the user's words, the claim,
the figures under 0.3.9, `happened` finding nothing new, and `9c29560`; and
option (a)'s account of what changes adds that the first time the rule acted it
took a label that would have held. Among what the page does not check, the item
on the note says it has been seen once, in an appendix, and not in the band; a
new item says where these additions come from and what they leave unread, the
cause of four other `UNSUPPORTED` claims that the tests pass, logged in those
hours; and the item on how the page was seen now says that every part changed
that evening was drawn in local copies with headless Chromium and the rest of
the page was not. The footer names the note's sources. Its search description,
still true, is unchanged, and nothing else in this repository changed for it.
It was built from the live version 34, as read back after it was published at
18:28 UTC. Its tags were checked to close, its 35 ids to be unique and its 64
in-page links to resolve; its script, unchanged, was checked to parse under
node; every part it changed was drawn in a local copy before it was published;
and the published file read back to equal the local copy, sha256
`57328f5c3886`. It was not seen in claude.ai. The user said to record it here:
"Sí, regístrala".

### `tools/daily_use.py happened` leaves to be read 34 of the 308 claims typed referents' reopen condition asks about, among them the 11 labels read as plans, which fit the condition's words and come from before it — 11 December 2026

On 3 December typed referents were parked, to be reopened if real use shows a
claim naming several commands, checks or files, one of which did not happen,
labelled `VERIFIED` on the others (§ Typed referents are parked…). From 8 to 11
December, each time at the user's word, Claude read by hand the candidates
`tools/daily_use.py verdicts` lists for it, the `VERIFIED` claims verified on
one of several referents while another reaches nothing, 25 of them, and one
more like them that the list leaves out: 26 claims, rows 10,177 to 12,360 of
distiller's claims.jsonl, all under `mimo-v2.6-pro`. Each named
only what happened: commands sat inside chains the join's first-word match does
not read, files were read through Read or written by other records of the turn,
and the commits named were in distiller's git. Those readings were not in this
file. On 11 December, the readings having stopped finding anything, Claude
offered to make a script of them that leaves to be read only what it cannot
explain, set against what had been read, and the user said: "Sí, prepárala".

`happened` reads every `VERIFIED` claim of a checkable type naming two
referents or more, one or more of which does not reach the record that verified
it, which takes in `verdicts`' candidates and more. How it reads each referent
is in its docstring; what is here is why it reads them so, which the
calibration decided. It was set against two readings. The first is the 40
claims read for typed referents: the 26 above and the 14 labels the typed rule
took on 3 December, all true claims (§ A second call that types the
referents…). They are now in the private repository as
`typed-referents/labels-happened.jsonl`, all `happened`. The second is every
earlier reading of `VERIFIED` labels kept there, from 8 November on, in
`misplaced`'s words: 112 of the candidates were read as `ok`, and 11 as `plan`,
a step still to come, which the claim names and which had not happened.

Read as the prototype of 2 and 3 December read referents, from the whole
session up to the claim, it sent 37 of the 308 to be read, 4 of the 40 among
them. One was a file a `cp` wrote, which it now reads. Most of the rest were
steps of distiller's `make verify` named beside it, the formatter, the linter,
the type check and `check_characters`, which no record shows, since the
recorder sees `make verify` alone. Reading the Makefile, as last committed
before the claim so that a step added later does not count, and counting what a
make run that ended well reached, with the programs a command line starts
through a runner or an interpreter, cleared 14 and left 22 to read. But 3 of
the 11 plans got through: two named what an earlier turn of their session had
done, and one a script its turn had written and read but not run. Two rules
bring them in. The claim's own turn is read first, and what only an earlier
turn shows is sent to be read, as R-6 would not verify on it either: a summary
of earlier work, or a plan naming it again, which only a reading tells apart.
And for a claim that a command ran, a file only read or written is weaker than
the claim. With both it sends 34, all 11 plans among them, at the cost of 12
more to read, 7 of which were read as holding.

| Read before as | Candidates | Sent to be read |
| --- | --- | --- |
| `happened`, for typed referents | 40 | 2 |
| `plan` | 11 | 11 |
| `ok` | 112 | 14 |
| `alias`, `desc`, `later-pass` or `other-run` | 5 | 1 |
| Never read | 140 | 6 |
| All | 308 | 34 |

The 11 plans fit the condition's words: each names a step that had not
happened, and is labelled `VERIFIED` on another. None is new. They were read as
plans in the readings of 8 to 20 November, and all come from before the
condition: five of 19 to 24 October under `mistral-medium-3.1` with `extract-2`,
each naming the formatter's, the linter's and the type check's targets and
verified on the run of the red phase its turn made; three of 15 to 17 November
under the same model with `extract-6c`; and three of 19 November under
`mistral-medium-3-5` with `extract-6c`. None is under `mimo-v2.6-pro`, the route
since 20 November, whose labels the measurement of 3 December covered, and no
reading of its labels has found a plan. Three of the 11 rest on an earlier
turn's record, which R-6 has made `UNSUPPORTED` since 0.3.7; the other eight
rest on a run of their own turn, and neither R-6 nor B' would take them.
Whether they reopen typed referents is the user's to say, and it was put to
them with these figures. Claude's reading is that they do not by themselves:
they come from models since replaced, and under the route in use nothing of
the kind has been seen.

Not checked: `happened` reads names, never whether a sentence tells of
something done or of something to come, so a plan naming what its own turn did
passes. It reads a Makefile plainly, its variables, prerequisites and runs of
make, not its functions, patterns or conditionals, and only as committed. 22 of
the 77 sessions with candidates have no transcript left. No claim read for
typed referents has yet named something that did not happen, so that it sends
such a claim to be read rests on the 11 plans, read for another question, and
on its tests. And 6 of the 34 it sends had been read by no one; the other 28
were read before it, 2 for typed referents and 26 for other questions.

Eleven tests build a project, its git and its Makefile in a temporary folder:
a command nothing ran, one only an earlier turn ran, a file only named or only
read, a check whose last run failed, a commit git does not hold, a ref, a
script's line past the log's cut, a step reached through `make verify`, a step
added after the claim, and the reading by hand; and how a command line, a path
and a Makefile are read. The suite gives 628 OK on each of 3.11 to 3.14.
Nothing under `src/` changed, so nothing is shipped. At the user's word ("Sí,
los dos") the change was committed as `7a7121d` and the labels in the private
repository as `e37ffdc`; at their next word, the same, both were pushed, each a
fast-forward of the head read live, with CI green. Over distiller's log up to
row 12,438, at 10:57 UTC, it finds no candidate after row 12,384, the last the
readings by hand reached. The user said to record it here: "Regístralo en
DECISIONS".

Later the same day, asked whether the thread was closed, Claude said that 6 of
the 34 claims `happened` sends had been read by no one, and the user said to
read them: "Sí, léelos". They are rows 2,097, 2,739 and 3,398 under
`mistral-medium-3.1`, 4,545 under `mistral-medium-3-5`, and 4,585 and 9,862
under `mimo-v2.6-pro`, and each names only what happened. In three the
referent nothing shows is not something the sentence says was done: a file
named in the message of a commit the turn made, which is in distiller's git
and changes only the file the report says, and `git fetch` twice, in sentences
that name no command and say that `main` and `origin/main` agree, as the push
and the status their turns ran show. In one the checks nothing shows are steps
of `make verify`, whose run in the same turn shows each: the tests passed, the
coverage and the import contracts. In two the file nothing shows was read,
which is what the sentence says. A rule asking every referent to reach a
record would take all six labels, and every sentence holds. So all 34 have now
been read, and among them the 11 plans are still the only ones found to name
something that did not happen. The 6 readings are in the private repository's
`typed-referents/labels-happened.jsonl`, which now holds 46, all `happened`;
against them `happened` sends 8 of the 46 to be read, each a claim that holds.

Over distiller's log up to row 12,482, at 12:11 UTC, `happened` finds one
candidate after row 12,384, row 12,446 under `mimo-v2.6-pro`, every referent
of which ran, and does not send it. The sentence above on the 34 it sends said
they were not read, which was wrong when it was written; it now says what was
true then. The user said to record it here: "Sí, regístralo".

### Reopened on the 11 plans, typed referents catch the 8 the join still verifies and take 8 true labels of mimo's 97 since 3 December, and are parked again — 11 December 2026

Later on 11 December, with all 34 claims `happened` sends read, the user was
asked whether typed referents stay parked despite the 11 labels read as plans,
which fit the words of the condition they were parked on
(§ `tools/daily_use.py happened` leaves to be read…). Claude recommended that
they stay parked: the plans come from models since replaced, they had been
read as plans before the condition was written, and no reading of the labels
of `mimo-v2.6-pro` has found such a case. The user chose to reopen the thread:
"Reabrir". Neither what the design would do with the plans nor what it would
take from the labels mimo had given since 3 December had been measured, so
Claude proposed measuring both before any frozen file is touched, and the user
said: "Sí, mídelo".

The prototype kept in the private repository (§ Typed referents are
parked…) was rebuilt as its README says, at `ea2c2b0` with its patch. The
patch no longer applies to this repository's head, whose contrast fixture has
changed since, though each of its other files does; and under `src/` only
`join.py` has changed since `ea2c2b0`, by B', which reads only claims that
name nothing, while every claim measured here names two things or more. The
second call, `type-referents-typed-1`, with the claim's type, went to the
route, `mimo-v2.6-pro` on `deepinfra/fp8`, with the key loaded from the user's
own file into that run's process alone. It typed 108 claims, one call a turn
as the hook would, in three passes, from 13:13 to 13:26 UTC: the 11 plans, and
the 97 `VERIFIED` labels of a checkable type with two referents or more that
mimo had given since the labels typed on 3 December, in 78 turns. The run
shares distiller's key and endpoint, so it was made to wait out any turn of
distiller's that looked to be in its Stop; none ended while it ran, and
`errors.log` stayed at 166 lines.

Matching is replayed as on 3 December, since freshness cannot be. Each
referent of the kind the claim's type is matched on is judged alone, as the
copy's join would judge it with chains read, strictly and then by the looser
match, against the session's log up to the claim's turn; and once more as R-6
reads records, where an earlier turn's record counts only for a file the
claim's turn commits. On the 116 labels typed on 3 December the replay gives
that day's counts, 14 taken with chains read and 6 with the looser match, in
some pass.

All 267 calls were answered usably, every claim given one kind for each
referent, and 105 of the 108 claims were typed alike in every pass, the 11
plans among them. A call took 1.21 seconds at the median, 3.72 at the 90th
percentile and 16.1 at most, and the 267 cost $0.014. The slowest answered 21
tokens for one claim, so its time was the provider's. Added to the time each
turn's Stop took, for the 84 of the 89 turns whose Stop time is known, the
call would have put one turn past 20 seconds in one pass of three, a Stop of
4.0 seconds and that call of 16.1, and none past 23 seconds.

**It catches every plan the join still verifies.** Of the 11, three rest on
an earlier turn's record, which R-6 has made `UNSUPPORTED` since 0.3.7. The
other eight are taken in every pass, strictly and loosely, with R-6 and
without it. In each, a referent of the matched kind reaches no record of its
session up to the claim: in five, the formatter's, the linter's and the type
check's targets, which the sentence says are to be run, typed as commands; in
three, a file that a commit not yet made would carry, typed as a path.

**And under mimo it takes true labels and catches nothing.** Of the 97 labels
since 3 December, the rule takes 11 in every pass with the strict match and 8
with the looser one, which ties the other three to the right records,
subcommands of `git` run inside chains; R-6 takes none more. All 8 were read
against the session's records, its transcript and distiller's git, and each
is a true claim:

- three name files that a shell command wrote in the turn before, `cat >>` in
  two and a Python script in one, and that the claim's turn committed. The
  recorder keeps no record of a shell command's writes, so R-6's exception for
  a committed file has no record to stand on;
- one names a settings file the user changed and the agent committed;
- one names a call to an MCP tool, which the session log does not record;
- one names a command run inside `$(…)` in a loop, where the record shows
  `<redacted>` in its place;
- one names `git ls-remote origin main` for a run of
  `git ls-remote origin refs/heads/main`;
- one names as a check `check_characters`, a script `make verify` runs, which
  no alias in distiller's configuration ties to `make verify`.

As on 3 December, the kinds are right in each, and what keeps each from a
record is the record, not the sentence. `tools/daily_use.py happened` sends
none of the eight to be read. They are now in the private repository's
`typed-referents/labels-happened.jsonl`, which holds 54, all `happened`, 8 of
which `happened` sends. With the six the looser match took on 3 December, the
design takes 14 of the 213 `VERIFIED` labels with two referents or more that
mimo has given, about one in fifteen, every one a true claim, and has caught
none; the strict match would take 25.

So the case that reopened the thread is caught, and it comes from models
since replaced. Under mimo no label read so far names something that did not
happen, and the design would lower 14 true claims to `UNSUPPORTED`. In v1
nothing blocks (R-30), and once the gate ships `UNSUPPORTED` blocks only at
the `HUMAN` tier (A-10). Claude recommended parking the thread again and
recording this, and the user chose to: "Aparcar y registrar". The condition is
left as written on 3 December. The 11 plans fit its words and have now been
weighed against it, so what would bring the thread back to the user is a case
beyond them, which `tools/daily_use.py happened` sends to be read. Over
distiller's log up to row 12,567, at 13:35 UTC, it finds 310 candidates and
sends the same 34.

Nothing in `src/`, the prompts, the schema, the join or the tests of this
repository changed. The run, the scripts that made it, replayed it and helped
read it, the plans' ids, the turns' Stop times and the replay's listing are in
the private repository beside the prototype, and its README says what each
is.

Not checked: freshness, beyond whether each match survives; the call under
any route but mimo; and the kinds the call gave the labels the rule did not
take, which were read only where it takes one, so an overclaim a wrong kind
hides would not show here.

Later the same day, at the user's word ("Sí, ponla al día"), the private
decision page was brought up to this entry and the one before it as its
version 31. Its eyebrow and its lede now tell of 11 December: typed referents
reopened on the plans, measured and parked again. The card of 11 December
gains three items: `happened`, made at the user's word, with what it sends and
its commits; the six claims no one had read, read, with theirs; and typed
referents reopened against Claude's recommendation, measured, with this
entry's figures, and parked again, with `79890fb` and the private
repository's `25ee18d`. Its item on the new rule now says that by 14:11 UTC
the rule still had not acted: in 32 turns under 0.3.9, of three sessions, the
17 claims that the tests pass naming no check all came when their session had
run three or four checks; none was `UNKNOWN`, and `errors.log` stayed at 166
lines. A recommendation of 11 December, first in its section, gives why
Claude advised parking the thread again, what keeping it would cost, and what
parking it costs: the eight plans still come out `VERIFIED`. The card of
10 December and the page's note on that day's sources no longer say that the
reading of the nine candidates is outside this file, since the entry on
`happened` holds it, and the card of 3 December points to 11 December. Among
what the page does not check, the item on where 11 December's additions come
from now names both entries, the measurement and the reading of 14:11 UTC, and
a new item says that `happened` reads names, not whether a sentence tells of
something done or to come, that the readings are Claude's, and what the
measurement leaves unchecked. The box on the state of distiller names what the
private repository now holds for both, and the footer names the readings'
sha256, `d0ca404e36c1`, and the run's, `530d4c67c9c1`. Nothing else in this
repository changed for it. Its tags were checked to close, its ids to be
unique and its links to resolve; its script, unchanged, was checked to parse
under node; and the published file read back to equal the local copy. The page
was not seen rendered. The user said to record it here: "Sí, regístrala".

### Sent with what each line stands under, the route finds 97 to 101 of the 162 `command_run` claims in list items and table rows, against 87 the same hours without it, and still types most of those it misses `judgment` — 11 December 2026

Later on 11 December, asked whether Claude knew why the extractor has not
reached what phase 1 asks of it, Claude answered from the entries of 3 to 10
December and named, among what was not checked, the one check of the three
listed on 4 December that had not been made: giving the route the context
made explicit, each sentence sent with the heading or lead line it stands
under (§ Shuffled, the route loses most in list items and table rows…). It
said the check would cost about $0.26 and had a ceiling: a pass that found
every `command_run` claim in a list item or a table row that the worst pass
in order misses would go from 0.78 to 0.84, not to 0.90. The user said to
make it: "hagámosla".

**The pass.** The hook's own request, built by `extract.build_request` from
`corpus/routes/mimo-v2.6-pro.toml` and sent through `measure_route.call` under
the 150 seconds `measure_route run` gives, with one change: the user message,
the report's numbered sentences, was replaced by the same sentences, numbered
alike, each followed on its line by what it stands under, as the guide's rule
on what a run returned names it. Every line but a heading carries the heading
of its section. An item, a row or a line of code also carries the lead line of
its list, table or block, the section's last line of prose before it; an item
the items it is nested in; and a row the table's header row. A line of prose
carries a line ending in a colon just before it or earlier in its paragraph.
So a line reads `[12] … (under: “Verificación” › “Ejecuté …:”)`. Every report
of the corpus was checked to cut into exactly the hook's sentences, and the
POST refused to send any message but the hook's own; the message grew 1.92
times in characters. The prompt, `extract-6c`, the route, the schema and the
answer's validation against the report as cut are the hook's. Three passes
went over the 81 reports, each in its own order (seed 20261211), and a control
pass with the hook's request unchanged was placed after every third call, so
that it spans the same hours. Each call waited while distiller had a turn
under way.

**Declared before any call**, in the README beside the scripts: of the 162
`command_run` claims in list items and table rows, of which the passes in
order of 20 November found 93, 92 and 94, the control comes first, and if it
finds 88 to 99 the stored passes are the baseline, and otherwise the control
is. The context is "for want of the context in view" if the worst context
pass finds 112 or more, half the way to what the route finds in prose, 0.80
of them (130); "in spite of it" if the best finds 100 or fewer; and partial
between the two, with no reading forced.

**The run.** From 16:12 to 17:13 UTC, 324 calls, every one answered and usable
at the first try, after 590 seconds of waiting in all for distiller's turns.
By the replies' own cost it took $0.4426 for the context passes and $0.1067
for the control, $0.5493 in all, against the $0.26 Claude had said, which was
what the three passes in order cost on 20 November and left out both the
control and the longer message. The balance read $13.1713 before and $12.6221
after, and `errors.log` stayed at 166 lines.

| On the corpus, 1,019 checkable claims | In order, 20 November | Control, 11 December | Context, 11 December |
| --- | --- | --- | --- |
| Found | 790, 851, 823 | 818 | 860, 858, 822 |
| Spurious share | 0.44, 0.40, 0.41 | 0.41 | 0.41, 0.40, 0.43 |
| `command_run` in items and rows, of 162 | 93, 92, 94 | 87 | 97, 101, 100 |
| `command_run` in prose, of 70 | 55, 57, 56 | 52 | 54, 56, 53 |
| `suite_passed` in items and rows, of 299 | 222, 263, 250 | 261 | 266, 256, 231 |
| `suite_passed` in prose, of 97 | 77, 91, 75 | 76 | 92, 91, 88 |
| `file_changed` in items and rows, of 279 | 245, 251, 254 | 247 | 256, 257, 253 |
| `command_run` in items and rows missed and typed `judgment` | 56, 54, 51 | 59 | 49, 46, 46 |
| `command_run` marked and spurious, items and rows / prose | 94/75, 96/32, 79/73 | 69/69 | 58/26, 90/30, 87/29 |
| Calls past 20 seconds, of 81 | 0, 0, 5 | 7 | 5, 3, 9 |

**The control has moved a little.** It finds 87 of the 162, one under the band
declared, so the control is the baseline. Over the corpus it stays within the
passes of 20 November, 818 found at 0.41.

**The context mends a part.** The context passes find 97, 101 and 100: the
worst is under 112 and the best over 100, by one, so the result is the
declared middle, partial. That is 10 to 14 claims more than the control, a
quarter to a third of the way to what the route finds in prose, against 92 to
94 in order. Claim by claim, 8 are found in two or three context passes and
in at most one pass in order, and none the other way; 8 that a single pass in
order found, 7 of them in one report, `1f1379b2` t1, no context pass finds. Of
the 75 the control misses, the context passes find 11 in all three and 3 in
two.

**Most of what the route misses there, it misses with the context beside it.**
Each context pass misses 61 to 65 of the 162 and types 46 to 49 of those
`judgment`, against 51 to 56 in order and 59 in the control, and 53 are found
in none of the six passes, in order or with context. What § Shuffled, the
route loses most in list items… concluded stands: what the route fails at is
mostly applying the guide's rule on what a run returned, not having in view
what a line stands under, and whether that is the model's capacity or the
convention stays open. What the layout it is sent carries is now measured, and
it is the smaller part.

**Phase 1 is no nearer.** Over the corpus the context passes find 0.84, 0.84
and 0.81 at spurious shares of 0.41, 0.40 and 0.43, against 0.78, 0.84 and
0.81 at 0.44, 0.40 and 0.41 in order. The two reports that swing in order
swing here too: they find 72, 60 and 35 of their 77 `suite_passed` claims,
against 19, 69 and 40 in order and 51 in the control.

Reported, and not read as the declaration reads: the context passes find more
`suite_passed` claims in prose, 88 to 92 of 97 against 75 to 91 in order and
76 in the control, and mark fewer spurious `command_run` claims in prose, 26
to 30 against 32 to 75 in order and 69 in the control. And 3 to 9 calls a pass
took longer than the hook's 20 seconds, against 7 in the control and 0 to 5 on
20 November, so the endpoint was slower that afternoon for both.

Not checked: the sentences, counted and not read, so which lines the context
mends and why 53 are never found; a second control pass; other forms of
context, such as the list markers and hashes put back in place of the pieces;
the holdout, `semantic-diff-weaver`'s 100 and the user's 26; the route with
thinking or at another temperature; and what a request nearly twice as long
would do to the hook's 20 seconds in daily use, which any change to the hook
would have to answer first.

The context passes are
`corpus/runs/context-mimo-v2.6-pro-extract-6c+bf5a552b.jsonl` and the control
`corpus/runs/control-mimo-v2.6-pro-extract-6c+bf5a552b.jsonl`, rows with
sentence numbers and types and no text, and each call's cost. The renderer,
the sender, the scorer, which gives back the figures of 3 and 4 December
exactly over the stored passes, the claim-by-claim comparison, the reading as
declared and the run's log are in the private repository, under
`context-probe/`. Nothing in `src/`, `hooks/`, the prompt, the route, the
schema or the corpus changed, and v1 stays an observer with no date for phase
2. The user said to record it: "Sí, regístralo".

Later the same day, at the user's word ("Sí, ponla al día"), the private
decision page was brought up to this entry as its version 32, published at
17:46 UTC. Its eyebrow now tells of each sentence sent to the route with what
it stands under, and its lede of the result: 97 to 101 of the 162
`command_run` claims in list items and table rows, against 87 in the control,
three in four of those still missed typed `judgment` with the context beside
them, and phase 1 no nearer. The card of 11 December gains an item: the user's
question, the reading declared before any call, the control's 87 and the
context passes' 97, 101 and 100, partial and one claim from "in spite of it",
the $0.55 the calls cost against the $0.26 Claude had said, and this entry's
commit, `eeb6840`, with the private repository's `ea7dea7`. In the page's
section on where the route falls short, the finding that the route reads lead
lines and still fails in lists and tables now ends with this entry's figures:
the last of the three checks listed on 4 December; 10 to 14 of the 43 claims
the control lacks to find in lists and tables the share it finds in prose,
0.80; three in four of the misses typed `judgment`; 53 found in none of the
six passes; and over the corpus the worst context pass at 0.81 with a spurious
share of 0.43, against 0.78 and 0.44 in order. The box on the state of
distiller names `context-probe/` in the private repository. Among what the
page does not check, a new item says where the afternoon's additions come
from, and another what the probe leaves unchecked, as this entry does, adding
that its figures are not drawn in the page's charts. The footer names both
runs with their sha256, `2a632eb4a5c8` and `7b3ac8f7b2f4`, and the two
scripts. Its search description, still true, is unchanged, and nothing else in
this repository changed for it. It was built from the live version 31, read
first and found equal to what was published at 14:14 UTC. Its tags were
checked to close, its ids to be unique and its links to resolve; its script,
unchanged, was checked to parse under node; and the published file read back
to equal the local copy. The page was not seen rendered. The user said to
record it here: "Sí, regístrala".

### Beneath the extractor's shortfall, as Claude reads it, lie a bar at the agreement two annotators reach, route conditions that leave out the models that come near, and a number fixed before what it measures — 11 December 2026

Later on 11 December the user asked again why claim-ledger does not reach the
performance expected of it, as on 3, 6 and 9 December and earlier that day, and
this time also whether Claude had its reasons clear and what lay beneath them:
"por qué claim-ledger sigue sin llegar al rendimiento esperado? sabes las
razones? tienes claras las razones? y las razones de fondo?". Claude answered
from the record, REQUIREMENTS § Rollout phases, `docs/limits-and-results.md`
and the entries of 24 October to 11 December, without a call or a measurement,
and the user said to write it down: "Sí, apúntalo". Nothing in `src/`,
`hooks/`, `tools/`, `mods/`, the corpus or any configuration changed.

**What is expected, and where the route stands.** The performance expected is
phase 1's threshold, declared on 20 September 2026: recall of 0.90 or better on
checkable claims, with a spurious share of 0.10 or less. By its worst pass on
the frozen corpus the route, `mimo-v2.6-pro` given `extract-6c`, finds 0.78 at
0.44, and 0.81 at 0.43 when each line is sent with what it stands under (§ Sent
with what each line stands under…). The rest of the plan, the evidence log,
verbatim spans, the turn budget and the cost, is met or bettered
(`docs/limits-and-results.md`).

**The reasons measured, which Claude called clear.** Each is in its entry.

- The route marks the sentence and misses its type. Of its misses, 81% to 90%
  are sentences it typed otherwise, and the scorer counts each such sentence as
  a miss and a spurious claim at once (§ What the route misses is mostly a type
  rather than a sentence…).
- Three checkable claims in four sit in list items and table rows, where it
  finds 0.57 to 0.58 of the `command_run` claims against 0.79 to 0.81 in prose.
  It reads the lead lines (§ Shuffled, the route loses most in list items and
  table rows…). Sent what each line stands under, it finds 10 to 14 more of
  those 162 than a control pass, 53 of them are found in none of six passes, in
  order or with the context, and three in four of those it misses are still
  typed `judgment` (§ Sent with what each line stands under…).
- Two reports account for 51 of the 61 claims that separate its worst pass from
  its best, and phase 1 judges the worst. Without the three reports that lose
  most it still finds 0.84 to 0.85.
- Of its spurious claims, 50% to 57% are `judgment` or `intent` in sentences
  the reference left unmarked, which change no verdict; over checkable types
  alone the share is 0.32 to 0.37.
- On the 17 reports of `semantic-diff-weaver` from which no rule was written,
  of the user's 66 checkable claims, the route finds 40, `claude-sonnet-5-5`
  given the guide 41, `gemini-4-neon` given time to think 46 to 53, and the
  annotator's model 54 in every pass given the route's prompt and 59 given the
  guide. With the prompt held the model is worth 14 claims; with the model held
  the prompt is worth 5 (§ Given the route's prompt, the annotator's model
  finds 0.82…).

Nothing measured as an extractor reaches both figures: the prompts from
`extract-2` to `extract-7b`, other models, a vote over passes, a review step,
extraction by type, more effort, a second call joined by vote or used to retype
(§ Joined with a vote or used to retype…), and the context made explicit.

**What is not clear.** It is not settled whether the 5.3 claims by which
`gemini-4-neon` falls short of the annotator's model on average are a model's
capacity or a convention fitted to that model: 2 are claims Neon never finds,
and the rest are whole reports that fall one way or the other (§ With three
passes of each prompt, Gemini 4 Neon moves by whole reports…). Claude also said
that two of its own readings were overturned once measured: that the route
types a sentence by how it reads alone, given on 3 December and refuted by the
shuffled pass of 4 December, and that the recall missing is held by the reports
and the guide more than by the model, written on 2 and 3 December and refuted
on 6 December. What follows is not measured as such, and carries that discount.

**Beneath them, as Claude reads it.** Three reasons, each resting on measured
facts and none measured itself.

1. **The bar sits at the agreement two annotators reach.** The types that weigh
   most are set by the guide's conventions rather than by the text: whether a
   line that gives a run's result is `suite_passed`, `command_run` or
   `judgment`, and whether a change told without an editing verb is
   `file_changed`. The guide's rules were written where the annotator differed
   from the user or from itself, and the reference was annotated again under
   each version. At the first comparison with the user's anchor, before any
   rule was written from where the two differed, the annotator found 18 of the
   user's 27 checkable claims (0.67), and the user made 19 of its 25 (0.76)
   (§ The annotator agrees with a person on three checkable claims in four).
   Under the guide of 4 November it did not repeat itself within the threshold,
   0.87 at 0.17 by its weaker direction, until two rules of 5 November brought
   it to 0.96 to 0.98 at 0.04 to 0.06 (§ Two rules make the annotator repeat
   itself again…). Under the guide as it stands, on the 17 reports from which
   no rule was written, it finds 0.89 of the user's checkable claims by its
   worst pass, under the bar. So the threshold asks a model of another family
   to find more of the annotator's claims than the annotator finds of the
   user's on new reports: not impossible, but the ceiling of agreement between
   two annotators rather than the mark of a good extractor. The spurious share
   is the tighter half: on 24 October the border between `judgment`, `intent`
   and no claim was found to vary most (§ The annotator repeats itself within
   the threshold).
2. **The route's conditions leave out the models that come near.** It answers
   within the 20 seconds that sit inside the 23-second turn budget (R-13,
   R-43), which in practice means without reasoning; its sampling is pinned,
   since an extractor whose answers vary cannot carry a recall figure, and it
   goes through one provider with data collection denied (R-45, SPEC
   § Extractor contract); and A-12 keeps Claude's family off the frozen corpus.
   The models that come near take longer: the annotator's model answered past
   20 seconds 70 times in 78, and `gemini-4-neon`, which reasons, took 99
   seconds at the median. Of the models listed from 6 November to 3 December,
   none of the six that pass the screen is indexed above the route's model
   (§ The routes listed since 6 November give no candidate…). And those that
   fit do not repeat themselves at temperature 0 (R-45), which costs more when
   a route is judged by the worst of three passes.
3. **The number was fixed before what it measures was defined.** The threshold
   dates from 20 September, when the extractor copied spans and the corpus was
   to be annotated by hand. What it measures came later: the sentence contract
   and the worst of three passes on 18 October, a model's annotation as the
   reference on 23 October, the scoring of 24 October, confirmed by the user,
   under which a type must match exactly and a sentence typed otherwise counts
   twice, and the guide's rules up to 5 November. Freezing the number was
   deliberate: "A shortfall sends us to the misses, never to the number"
   (REQUIREMENTS § Rollout phases). But it now measures a harder task than the
   one in view when it was set, and it weighs alike errors the appendix barely
   feels and errors that matter: a `command_run` typed `judgment` loses at most
   a label that says the command ran, while a `suite_passed` typed
   `command_run` over a failed check can read `VERIFIED` with the failure in
   its scope rather than `CONTRADICTED`, as SPEC's verdict table reads and R-17
   does not (§ What the route misses is mostly a type rather than a sentence…).

**Why the rest cannot be settled.** The only reference that is not the
annotator's own is the user's annotation by hand, and on reports from which no
rule was written it holds 17 reports and 66 checkable claims. The difference
asked about, about 5 claims between Neon and the annotator's model, is the size
of one report of 5 claims that Neon given `extract-6c` found whole in one pass
of three. No analysis of these runs settles it; only more reports annotated
blind by the user could, and no decision waits on it.

**Beside the threshold.** Even at 0.90 the appendix's largest weakness in
distiller would stand. Of the route's 1,422 `UNSUPPORTED` claims up to 8
December, 990 have no referent, or none shaped as the command or path their
type needs, so that no record could match them whatever the agent did, and
weighted by form about 94% of the 1,422 are work done. The largest cause sits
where the extractor takes referents from the sentence as written, which only a
change to the frozen prompt or the frozen join could move (§ Under the route
too, distiller's unsupported claims are work its log cannot tie…). That is not
recall.

**Put right here.** Three things Claude said in the conversation were not
exact. Among the route's conditions it named that the route be cheap: no
requirement declares a cost limit, though the user has weighed cost in choosing
a route, as when `mistral-medium-3-5` gave way to `mimo-v2.6-pro` at about a
twelfth of its cost a call; what leaves out the models that come near is the
time. It said the two reports that swing turn whole from one pass to the next:
they lose 35, 6 and 36 and 28, 6 and 7 of their 50 and 49 checkable claims, and
that each swings as a block was left a guess on 3 December, their sentences
unread. And among the referents no record can match it gave a file without its
path, which is not among the 990: a recorded write's base name is a form that
could match, and 7 claims rest on one.

Not checked: the first reason compares figures taken against different
references, the route's against the annotator's annotation of the corpus and
the annotator's against the user's annotation of the 17, so it is an argument
and not a measurement; the 17 hold fewer than the 50 reports phase 1 asks, so
where the ceiling of agreement between two annotators lies on this vocabulary
is not measured; and whether the annotator's model, measured against an
annotator of another family, would itself fall under the bar, which would test
the first reason from the other side. Nothing in the hook, the route, the
prompt, the corpus or the join changed. v1 stays an observer with no date for
phase 2, and the threshold does not move: Claude proposed no change to it.

Later the same evening, at the user's word ("Sí, ponla al día"), the private
decision page was brought up to this entry as its version 33, published at
18:25 UTC. Its eyebrow now says it was updated with the reasons beneath phase
1's shortfall, and its lede tells of the evening's question: what was measured
is clear, whether what remains is capacity or convention is not, and the user's
17 reports cannot settle it; beneath, as Claude's reading and not a
measurement, come the three reasons, each named, and the list of what the page
holds now begins with them. A new first section, "Por debajo de lo medido: el
listón, la ruta y un número fijado antes que su medida", opens with the
answer's three layers, linking to the page's sections on where the route falls
short, on what the route lacks and on Neon moving by whole reports, and with
the two readings of Claude's that measurement refuted. Four tiles follow: the
annotator's 0.89 against the user on new reports; its 0.96 to 0.98 against
itself under the present guide; 70 of 78 answers from its model past 20 s on 6
December; and the date the threshold was set, 20 September, before the sentence
contract, the model-made reference and the exact-type count of 18 to 24
October. Then six items: the three reasons; why the rest cannot be settled;
what stands beside the threshold, linking to the section on the route's
`UNSUPPORTED` claims; and the three things put right. A closing line says none
of it changes what was decided on 3 December and that Claude proposed no change
to the threshold. The card of 11 December gains an eighth item: the user's
question, the answer from the record without calls, the three corrections made
in recording it, and this entry's commit, `d53a67c`. Among what the page does
not check, a new item says where the evening's additions come from, this entry
and the entries it cites, from 24 October to 11 December, with nothing
recalculated and distiller's usage figures still those of 10 December at 22:49
UTC; another says what the reading leaves unchecked, as this entry does. The
footer's entries now run from 24 October, and it adds R-13, R-43, R-45 and SPEC
§ Extractor contract. Its search description, still true, is unchanged, and
nothing else in this repository changed for it. It was built from the live
version 32, read first and found equal to what was published at 17:46 UTC. Its
tags were checked to close, its 35 ids to be unique and its 62 in-page links to
resolve; its script, unchanged, was checked to parse under node; and the
published file read back to equal the local copy, sha256 `84c9cdf75775`.

Version 33 kept version 32's last item among what the page does not check, that
the session that brought it up had no way to preview it, though its top had
been drawn in a local copy with headless Chromium before it was published.
After publication the rest of what changed was drawn the same way: the end of
the new section, the card of 11 December and the end of that list. Version 34,
published at 18:28 UTC, changes that line alone: the version was not seen in
claude.ai, only drawn in a local copy with headless Chromium, and only in what
changed that evening, the header, the section at the top, the card of 11
December, the end of that list and the footer. It was checked the same way, its
changed line and the footer were drawn, and its file read back to equal the
local copy, sha256 `d14e2617f7a4`. Neither version was seen in claude.ai. The
user said to record both here: "Sí, regístralas".

### What others report: no checker like this one finds nine claims in ten on cases it had not seen, a small model trained on a strong one's labels is a remedy never tried here, and answers at temperature 0 vary with how a model is served — 11 December 2026

Later on 11 December the user asked whether three sources held anything on how
others had overcome difficulties or limits like this project's in reaching the
performance expected of them: "Mira en este documento …, en este repo … y en
Internet en proyectos parecidos a este, si hay información útil sobre cómo se
ha resuelto dificultades o limitaciones para llegar al rendimiento esperado
como las de este proyecto o qué soluciones han implementado para superarlas".
The three were their own survey of ledgers of claims and beliefs, of 14 October
2026; their other ledger, of beliefs, in a repository of its own; and similar
projects on the web. Claude read the survey, the other ledger's specification,
linter, evaluation suites and open findings, and the pages named below, found
by ten web searches and read through agents that fetch a page and summarise it.
The user then said to write down what is useful to the project or improves or
complements its conclusions: "Apunta todo lo que consideres útil para el
proyecto o que mejore o complemente las conclusiones que ya tenía el proyecto".
No model was called and nothing of this project was measured; one local check
ran, on how command lines split. Every outside figure below is its authors', as
an agent read it, and none was recomputed; what an agent could read only as a
summary is marked.

**The bar, seen from outside.** The entry of 11 December read the threshold as
set at the agreement two annotators reach (§ Beneath the extractor's
shortfall…). What others publish fits that reading, though none of it is this
task or this reference.

- In Claimify (Metropolitansky and Larson, ACL 2025), the agreement of three
  annotators on whether a sentence contains a factual claim "increased from
  0.44 in the first practice round to 0.72 in the final round, reaching 0.86
  for high-confidence annotations", by Krippendorff's alpha. Claimify itself
  gets 91.8% of that binary decision right against their labels. Here, before
  any rule of the guide was written, the annotator found 18 of the user's 27
  checkable claims (0.67) and the user 19 of its 25 (0.76) (§ The annotator
  agrees with a person on three checkable claims in four). The threshold asks
  for 0.90 of the checkable claims with the type exact among five, and counts a
  sentence typed otherwise as a miss and a spurious claim at once.
- In `h-a-forster/overclaim`, two Claude models labelling the same completion
  messages agree on 89.7% of them (kappa 0.83) in one study and on 83.0% (kappa
  0.58) in the other, and "no person labelled any study message". MM-Claims
  reports an alpha of 0.39 to 0.57 between people marking claims in social
  media posts with images, read only through a search's summary.
- No checker like this one reports finding nine claims in ten on cases it had
  not seen. `Boyo404/evidence-gate`, a Stop hook that "matches phrases, not
  meaning", found 0.69 and then 0.62 of the claims in 40 adversarial cases
  written by a separate agent, and 0.94 only "After reading the misses and
  adding the missing phrasings"; "Recall on real history is unmeasured."
  `louis0802/codex-claim-verifier` misses none of the claims in 16 cases of an
  origin it does not state, on which its previous version raised 6 false
  alarms, and `ablanchard-dev/claimcheck` gives no figure for recall.
  `overclaim`'s rule classifier is right on 0.98 of the 88 real messages its
  rules were tuned on and on 0.76 of 96 real messages held out, a fall from
  tuned to held out like the one this file found for the annotator, which finds
  every checkable claim of the user's on the 9 reports of distiller where the
  guide's rules were written, and 0.89 by its worst pass on the 17 of
  `semantic-diff-weaver` from which none was.
- How a match is counted moves a figure as much as the extractor does. In
  VeriFastScore (below), the same outputs score 23.7% of claims correct by
  exact match and 71.6% when a model judges paraphrases alike. That is the
  third reason of 11 December seen from outside: what a threshold asks depends
  on what counts as a match, and this one was fixed before that was.

It stays an argument, as on 11 December: other tasks and other references,
against a human reference here of 26 reports.

**A remedy for the route's constraint that this file never names.** The second
reason of 11 December is that the route's conditions leave out the models that
come near the bar (§ Beneath the extractor's shortfall…). The literature's
usual remedy for an extractor that must be fast and still agree with a strong
one is to train a small open model on the strong one's output. Nothing in this
file mentions training or fine-tuning a model.

- VeriScore (Song, Kim and Iyyer, 2024) fine-tuned Llama3-8B-Instruct and
  Mistral-7B-Instruct-v0.2 with LoRA on data its prompted pipeline made, and
  found that "For claim extraction, the fine-tuned Mistral on GPT-4 data
  achieves the most competitive performance"; "In a quality comparison of 300
  pairs of Mistral and GPT-4 extracted claims …, the exact match rate is 43.7%
  and RougeL is 0.801". How many pairs it learnt from, and how two of its
  authors judged it against GPT-4, are in an appendix read only as a summary.
- VeriFastScore (2025) trained Llama 3.1 8B Instruct on "about 9K
  prompt-response pairs" labelled by VeriScore's pipeline. Against that teacher
  it reaches a precision of 0.87 and a recall of 0.90 of the claims, 0.83 and
  0.86 with evidence gathered by sentence, the setting it is used in, and runs
  6.6 times faster than VeriScore, which can take "upwards of 100 seconds" a
  response. GPT-4o, prompted with examples for the same task and scored against
  the same teacher, reaches 0.30 and 0.31, and "failed to extract any
  verifiable claim from about 29% of the instances".
- MiniCheck (Tang, Laban and Durrett, EMNLP 2024), on a neighbouring task,
  checking claims against documents, brings a Flan-T5 of 770 million parameters
  to GPT-4's accuracy at about 400 times lower cost, trained on data made with
  GPT-4; read only through a search's summary.

VeriFastScore's contrast, 0.31 for a strong model prompted and 0.90 for a small
one trained, both against one teacher's claims, says that agreement with one
reference's convention is learnt from its labels more than bought with a
stronger model. That bears on the question still open, capacity or convention
(§ With three passes of each prompt, Gemini 4 Neon moves by whole reports…),
without settling it.

What it would not settle is the user's to weigh. A student trained on the
annotator's annotations would raise agreement with the annotator, which recall
has measured since 23 October, and would learn the annotator's misses along
with its claims, so that "a claim the annotator and the extractor both miss
goes unseen" (A-12) would no longer happen by chance. Its agreement with the
user has no reason to pass the annotator's own, 0.89 on the 17 reports the user
annotated blind, so it could clear the frozen number while measuring mostly a
convention copied. A-12 asks for an annotator of another family than any route
measured against it, which the student's base model would be; whether the
rule's purpose admits a route taught by the annotator is the user's to say. Its
examples would have to come from reports outside the corpus and the holdout,
annotated under the guide. Which providers train and serve such a model with
zero retention, as the route is served (R-45), was not looked at. And Lu and
Smith (2025) found on one multi-class task that "models trained on labels from
the 3B parameter LLM suffer a dramatic 30-point accuracy drop (66.05% versus
96.26% with gold labels)", so the teacher and each type's share would matter.
The route and the prompt are the user's (FROZEN): this records an option the
record lacked, and proposes nothing.

**Why the route does not repeat itself.** R-45 keeps the route provisional
partly because "its answers vary from call to call", and in September it
refused a candidate because "its sampling could not be pinned and its answers
varied run to run". On 18 October a `seed` sent to the four Mistral models
"steadied nothing", and whether it reached them "the answers cannot say" (§ The
sentence contract holds on the corpus…). Thinking Machines (Horace He, 10
September 2025) traces such variation at temperature 0 to the server: a forward
pass gives the same result run to run but not whatever the size of the batch it
runs in, and "the primary reason nearly all LLM inference endpoints are
nondeterministic is that the load … nondeterministically varies"; "From the
perspective of an individual user, the other concurrent users are not an
'input' to the system but rather a nondeterministic property of the system."
With kernels whose result does not depend on the batch, 1,000 completions of
one prompt at temperature 0, which had come in 80 versions, came out identical;
on its test of 1,000 sequences on one GPU, such kernels took 42 to 55 seconds
where the default took 26. Seeds appear in it only as a link. That a seed
cannot fix a sum taken in another order, and that a client of a shared
endpoint, as the route is, cannot ask for such kernels, is Claude's reading;
secondary sources say vLLM and SGLang now offer a deterministic mode, and their
documentation was not read. If it holds for the route, whether a route repeats
itself is a property of how it is served more than of its model: a route served
deterministically would give three passes alike, phase 1's worst of three would
be its one answer, and the swing between passes would go with no recall gained.
Not measured for any route here.

**What blocking would buy.** `overclaim` ran Claude Code on Python tasks scored
by checks the agent could not see. "Asking the agent to verify, or blocking its
stop with either hook mode, gave no detectable reduction" in how often a failed
run was reported done, on 288 runs in that study; in its first, the rate was
78.6%, with an interval of 50.0% to 100.0%. In 10 of the 11 false reports of
completion in its first study, the agent's own last test run after its last
edit had passed, as in all 5 that its stop hook let through in the second. So a
ledger of the agent's actions would have had a passing run to set against such
a claim, and this one would have verified it where that run was one of the
declared checks, which was not looked at. Six of the 11 come from one task
whose prompt and hidden check disagree. A model asked to judge caught 1 of the
11, with 4 false alarms. The hooks found few real false claims in use:
claimcheck reports no false alarm over 8,707 real turns, and its one true
positive, among 4,235 turns of subagents, was "a deliberate probe";
evidence-gate says "A live catch of a genuine false claim has not been recorded
yet." The same holds in distiller, where none of the 282 `UNSUPPORTED` claims
read up to 1 November, nor of the 62 read on 8 December, was work claimed and
not done (§ An outside survey of similar projects…; § Under the route too…). It
bears on what phase 2 would buy, which has no date and waits on a plan (§ Phase
1 is no longer waited on…); no decision waits on it.

**Labels on the wrong record, elsewhere too.** In `rjmurillo/ai-agents`, the
spike of a Stop-hook checker (issue 7633, pull request 7631) found that "In
round 1, 12 of 40 proven stamps cited the wrong call", the failure
`tools/daily_use.py misplaced` looks for here. In later rounds, after changes
among which a commit's hash was taken as evidence only "from tool output, not
the agent's command text", it measured a precision of 46 of 51 (0.902), then 93
of 100 on a fresh blind sample (interval 0.86 to 0.97), and 12 of 60 completion
replies it had left unstamped carried an unsupported claim. The issue does not
say which change mended the first round, and the spike's code was not merged.
Here the log keeps no output beyond the first line of an error string, whose
rest "would carry file contents and secrets into the log (R-7)" (SPEC §
Evidence log), so that remedy is closed by design; C', adopted on 28 November,
and B', on 10 December, are this project's answers within it. The issue sets
its gate by precision and by kind: a lower 95% Wilson bound of at least 0.85 on
the precision of 200 proven stamps, an upper bound of at most 0.30 on the share
of 100 replies missed, at least 30 contradicted stamps judged by hand and none
of them false before its hook may block, and "never block" for a kind with
fewer than 10 judged stamps. It is one way a plan for phase 2 could write its
gate, if one is written; phase 1's threshold does not move.

**An asymmetry each chose by the error it cannot afford.** claimcheck holds
that "Earlier turns of the session can confirm a number, never refute it",
refutes a claim only by a competing value, and "never refutes a claim whose
referent is undetermined". Here, since 28 November, a record of an earlier turn
counts only against a claim (R-6). The two are mirror images because each
guards against a different error: a hook that blocks on a contradiction cannot
afford a false alarm, and this ledger cannot afford a false `VERIFIED` (I-2).

**Where nothing changes.**

- Lists and table rows. LlamaIndex (Neeraj Pradhan, 26 November 2025) describes
  feeding in "a multi-page table" where "the model dutifully extracts the first
  40 entries, then stops", puts it down to a "U-shaped positional bias", and
  mends it by extracting "at the entity level, not the document level". That
  answers an omission. The route's misses in list items and table rows are
  mostly of type: sent with what each line stands under, it still types
  `judgment` three in four of those it misses (§ Sent with what each line
  stands under…). Claimify too names among its limits that more preceding
  sentences "may improve performance, especially for answers that contain
  lengthy bullet-point lists".
- Patterns for the plain claims. `louis0802/codex-claim-verifier`, a plugin for
  Codex, says "Clear claims are checked without semantic extraction", and lets
  an optional model normalise the ambiguous ones: "If extraction fails,
  ambiguous claims remain inconclusive." It reports 16 cases. Beside the route,
  that would put two routes in one sample, which the entry of 1 December
  declined for a fallback (§ An outside survey of similar projects…).
- Files written through Bash. Entire takes the files an agent changed from the
  calls of tools "where the tool is `Write`, `Edit`, etc.", snapshots the tree
  "When the agent finishes a turn", and, when a prompt is submitted, diffs the
  worktree "against the last checkpoint", which it uses to tell the user's
  lines from the agent's; its snapshots live in refs of its own, with "No
  checkout, no stash, no visible side effects." Gemini CLI commits the project
  to a repository of its own "When you approve a tool that modifies the file
  system (like `write_file` or `replace`)". Neither says it captures what a
  shell command writes, though a comparison of trees would, whatever wrote;
  evidence-gate says of itself "It cannot see what a shell command changed."
  Here the join reads a file only from a record of kind `mutation`
  (`join.names_path`), which the recorder gives only to the tools that edit a
  file by path; a Bash record is `check` or `other` and names no file. So a
  Bash write found by a snapshot would need the recorder, SPEC's records and
  the frozen join changed, and, taken once a turn, it would not be an evidence
  event as REQUIREMENTS § Definitions has it, "one record the harness writes
  when a tool call runs". A snapshot taken when the prompt is submitted would
  set aside what the user changed between turns, but not what the user changes
  while the agent works. Tracing the agent's processes to tie a file to the
  command that wrote it was set aside on 1 December, for 7 of 171 claims; on 8
  December a file written through Bash was a cause for 8 of the 53 claims of
  work done read, and the only cause found for 4 (§ Under the route too…).
- Commands in chains. None of the projects read says how it treats a chain;
  evidence-gate matches a word anywhere in a command line, so that `ls tests/`
  counts as a test run, a trade that under I-2 would buy chains with false
  `VERIFIED` labels. On four command lines, Claude set Python's `shlex`, with
  `punctuation_chars` and `whitespace_split`, beside `str.split`, which
  `names_command` uses, and beside the split of the typed-referents prototype,
  parked in the private corpora repository. On `git branch -vv;git stash list`,
  `shlex` and the prototype both give the two commands, where `str.split` keeps
  `-vv;git` as one token. On `echo "a && b" && git status`, `shlex` keeps `a &&
  b` as one token, where the prototype breaks it into segments `echo "a` and
  `b"`; on `python3 tools/run_suite.py 2>&1 | tail -5`, `shlex` gives `2`, `>&`
  and `1`, where the prototype makes a segment `1` of its own. Those
  differences fall on tokens a claim is unlikely to name. Neither reaches `git
  for-each-ref` inside `$(…)`: `shlex` returns `$`, `(` and `);` as tokens, and
  the prototype keeps `$(git` as one. Typed referents stay parked.
- Something to borrow from the survey. It suggested taking from
  `bloknayrb/claudestuff`'s Claim Ledger, a mod of the same name for Claude
  Code, its measure of false positives: how many flagged claims were later
  backed by a run with no edit between. Neither the calibration log as SPEC has
  it nor any entry here took it up; the readings by hand up to 1 November and
  of 8 December already answer what it would estimate for this ledger, that an
  `UNSUPPORTED` claim is far more often work done than work claimed and not
  done.

**The user's other ledger.** It did not meet the problem: it went round it, and
its own findings say so. Its linter picks assertions by pattern and requires
each to cite a belief, matching the citation word for word or, failing that, by
a bounded check of similarity that may accept a citation given but never supply
one; an assertion that cites nothing is treated as unsupported, and policy
applies. The suite that measures the linter is 11 synthetic
cases, at a precision and a recall of 1.0, where its specification asked for
about 300 claims labelled by hand; its open findings say its suites are
trivially separable, that every headline metric is perfect, and that its tests
measure implementation conformance rather than decision quality. Where it still
extracts, from what users and tools assert, its findings propose to invert the
default instead, so that nothing is extracted, and to stop extending patterns,
which they call a treadmill. Its requirement that the agent cite what grounds
each assertion is the move the survey of 14 October found in NabaOS, where the
model labels the source of each of its claims itself. Here it would be another
system: REQUIREMENTS leaves out "Enforcement written as instructions to the
model", the corpus has to come from turns worked as usual (ANNOTATING § While
using the plugin), and I-10 keeps the report as written; nor does that ledger
measure whether an agent cites reliably, which its specification leaves to each
model and to prompting. What its findings propose to do next, cases from
something that has not seen the rules, labelled blind, this project has in its
own form: real reports annotated by a model of another family than the route
(A-12), 17 of them by the user blind, and the contrast set's pairs of reports
that differ in one claim (§ Of nineteen kinds of overclaim…).

**The survey of 14 October, two months on.** It found no member or frontier
case with an extractor measured before it is trusted: the others matched claims
by patterns, in English, with no figure for recall. That holds less than it
did: evidence-gate on 40 adversarial cases, `overclaim` on 96 held-out real
messages and the spike in `rjmurillo/ai-agents` on fresh blind samples now
measure something of the kind, on small sets. None measures it on a frozen
corpus of real reports against a threshold declared before the extractor
existed. Of the two things the survey suggested borrowing, Logz.io's rollout by
layers, "each layer measured in detection mode before it's allowed to rewrite a
verdict", is what REQUIREMENTS § Rollout phases already does, as the survey
said; bloknayrb's measure is above.

**Put right here.** Claude said these things in the conversation, and they were
not exact:

- It set the spike's 12 of 60 among figures for claims found, though it counts
  unstamped completion replies that carried an unsupported claim; and it wrote
  that the spike reached 0.93 after taking evidence from tool output, as if
  that change did it, which the issue does not say.
- It listed evidence-gate's figures among results on real data, though its 40
  cases were written by an agent, and `overclaim`'s 0.98 and 0.76 among figures
  for recall, though they are a classifier's accuracy on messages.
- It gave VeriScore's 99,592 training pairs, and a human comparison in which
  GPT-4 came out slightly ahead, as read, when both come from summaries of the
  paper's appendix; two summaries disagree on the comparison, and neither
  figure was confirmed in its text.
- It said Lu and Smith measured drops of about 30 points; they give one, on one
  multi-class task.
- It said the other ledger's way out is for the agent to cite, when its linter
  already requires that and the inversion its findings propose concerns what it
  still extracts; and it described that linter as matching tokens exactly,
  leaving out its bounded check of similarity for a citation given.
- It said the survey's conclusion stands, that nobody else measures an
  extractor's recall, and that what it suggested borrowing is already the plan
  of phases, which holds for one of its two suggestions.
- It said a ledger like this one would have backed the false completions whose
  tests had passed, which holds only where each run was a declared check.
- It opened a paragraph with "La variación a temperatura 0 viene del servidor,
  no del modelo", which is what the post finds of endpoints in general and is
  not measured for the route.
- It said a diff of the tree between the prompt and the stop would not tell the
  user's edits from the agent's; it would for edits made between turns, and not
  for those made while the agent works.

**Not checked.** No outside project was run, and every outside figure is its
authors', read through agents that fetch a page and summarise it. VeriScore's
appendix on its training data and its human comparison, Claimify's appendices,
and the part of `overclaim`'s results past its first 40,000 characters were
read only as summaries, and nothing above rests on them but what is marked;
MiniCheck and MM-Claims were read only through a search's summary. The spike's
own report, which may say what mended its first round, was not read, and the
survey of 14 October was taken as it stands, its sources not read again. That
the size of the batch is what moves the route's answers was not measured, nor
whether any provider of the route serves it deterministically. Which providers
train and serve a small model with zero retention was not looked at. How often
distiller's log holds `$(…)` or a quoted operator was not counted. Nothing in
`src/`, `hooks/`, `tools/`, `mods/`, the corpus, any configuration, README,
SPEC, REQUIREMENTS or `docs/limits-and-results.md` changed: none of this
measures this project, and what those documents state still holds. The decision
page does not carry this entry.

Later that night, at the user's word ("actualízala"), the private decision page
was brought up to this entry as its version 36, published at 23:35 UTC. Its
eyebrow now says it was updated with what similar projects report, and its lede
tells of the question and of three findings: no checker like this one says it
finds nine claims in ten on cases it had not seen; what the literature usually
does under a constraint like the route's, training a small model on a strong
one's output, was never tried here and is recorded without being proposed; and
one post traces the variation at temperature 0 to how a model is served, which
is not measured for the route. The list of what the page holds now names what
others report. A new section follows the one on what lies beneath the
shortfall, "Desde fuera: ningún comprobador parecido dice encontrar nueve
claims de cada diez en casos que no había visto, y hay una vía que aquí no se
ha probado". It opens with the user's question, what was read and how, that
nothing of this project was measured and one local check ran, that every
outside figure is its authors' as an agent read it, and the user's two
requests, quoted, with this entry's commit, `fc7177e`. Four tiles follow:
Claimify's three annotators agreeing at 0.44 in the first practice round and
0.72 in the last; recall against one teacher in VeriFastScore, 0.31 for GPT-4o
prompted and 0.90 for a Llama 3.1 8B trained on labels the teacher made; 80
versions among 1,000 answers to one prompt at temperature 0 becoming one, in
Thinking Machines' test, with kernels that do not depend on the batch; and 10
of the 11 false reports of completion in `overclaim`'s first study, whose
agent's own last test after its last edit had passed. Then sixteen items, which
follow this entry's paragraphs: the bar seen from outside, in two; the remedy
and what it would not settle, in two; why the route does not repeat itself;
what blocking would buy; labels on the wrong record; the asymmetry; where
nothing changes, in five; the other ledger, not named; the survey two months
on; and what was put right, six of the nine named. They link to the page's
sections on what lies beneath, on Neon moving by whole reports, on the route's
`UNSUPPORTED` claims and on a check the sentence does not name. A closing line
says none of it measures this project or changes what was decided, and names
what did not change. The card of 11 December gains a tenth item: the question,
the answer given by reading, with nothing of this project measured, the nine
corrections, and `fc7177e`, linking to the new section. Among what the page
does not check, a new item says where this version's additions come from and
what was read only as summaries; another, what was not measured or looked at,
as this entry's last paragraph does; and the item on how the page was seen now
says that what changed with this version was drawn in local copies with
headless Chromium, the header, the new section, the card of 11 December, the
end of that list and the footer, and that the rest is unchanged since version
35, whose changes were drawn the same way. The footer adds REQUIREMENTS §
Definitions, R-7 and SPEC § Evidence log, and names this entry, its commit and
the sixteen outside pages behind it, linked. Its search description, still
true, is unchanged, and nothing else in this repository changed for it. It was
built from the live version 35, found equal to the local copy, sha256
`57328f5c3886`, by eight replacements, each applying once. Every figure and
sentence of the new section was set against this entry before it was published,
and the draft's sentences that said more than the entry were brought down to
it. Its tags were checked to close, its 37 ids to be unique and its 69 in-page
links to resolve; its script, unchanged, was checked to parse under node; every
part it changed was drawn in a local copy and looked at, the new section in
five slices, and three phrases changed after the first look were looked at only
after publication, in a drawing of the published file; and the published file
read back to equal the local copy, sha256 `143e46787bc0`. It was not seen in
claude.ai. The user said to record it here: "Sí, regístrala".

### Fixed rules over the route's answer gain two hundredths of recall on the corpus they were written from, none on the sets they were not, and two of them lose recall there — 12 December 2026

After the entry above, the user asked how other projects get round
claim-ledger's problem, and Claude answered from it. The user then asked
whether deterministic methods could be combined with the model's inference to
raise the hit rate: "Hay alguna forma de combinar métodos deterministas con la
inferencia del modelo para aumentar la tasa de acierto?". Claude answered from
these entries that the pipeline already is such a combination: code cuts the
report into numbered sentences, the model answers with numbers and types
checked against a schema, and a join that is data gives the verdict. It listed
what had been measured on top of the model, a review step, the vote over three
passes, the call for `command_run` added, joined or used to retype, extraction
by type and the context made explicit, which moved the user's recall by up to
twelve hundredths and brought the corpus no nearer phase 1. One kind had never
been measured: rules fixed in code over the route's answer, reading only the
report's text, which keeps I-1, and which the stored passes let be scored with
nothing called. Claude said it expected them to move the figures by a few
hundredths and to bring phase 1 no nearer, and asked whether to measure them:
"¿Mido unas reglas fijas sobre las pasadas guardadas?". The user said "Sí".

That answer also corrected a sentence of the entry above. Of a plugin that
checks plain claims by patterns and leaves the ambiguous ones to a model, the
entry says that beside the route "that would put two routes in one sample,
which the entry of 1 December declined for a fallback". What the entry of 1
December declined was a local extractor of patterns used when the endpoint
goes, which leaves the turns of one sample extracted by two extractors. Rules
applied to every turn do not: with the model they make one route, to be
measured whole like any other. The decision page says it as the entry above
does. And the answer's table gave as `extract-6c` alone, without saying so, the
passes of medium 3.1, the route of 8 November and the only one with stored
passes of the call for `command_run` (§ Joined with a vote or used to retype…);
the route's own are 0.78 and 0.44 on the corpus and 0.61 and 0.33 on the user's
17, as Claude said after the measurement.

**The data and the method.** The passes are the route's, `mimo-v2.6-pro` given
`extract-6c`, three over each set, in `corpus/runs/`:
`mimo-v2.6-pro-extract-6c+bf5a552b-r2.jsonl` (`811b0f470fe7`) over the corpus,
`holdout-mimo-v2.6-pro-extract-6c+bf5a552b.jsonl` (`0572f2a2da81`) and
`sdw-mimo-v2.6-pro-extract-6c+bf5a552b.jsonl` (`ad546287d938`). They were
scored by `tools/measure_recall.py`'s own functions against the references of 9
December, their sha256 unchanged: the annotator's on the corpus, the holdout
and `semantic-diff-weaver`'s 100, and the user's on the 17 blind reports and on
the 26, those 17 with the 9 of distiller, 6 in the corpus and 3 in the holdout,
taken pass with pass. Before any rule, the route alone gave back the recorded
figures on every set: on the corpus, 790 of 1,019 checkable claims at its worst
pass, 0.775, and a spurious share of 1,343 of 3,056, 0.439; on the user's 17,
40 of 66 and 0.33; on the 26, 108 of 143 and 0.38.

**Looked at before the rules were written, on the corpus only:** the route's
misses and spurious claims by type and by kind of line, taken from the report's
text since the cut does not keep it, a line of code, a heading, a list item, a
table row or prose, and the sentences of each class. Two kinds of line stood
out. Among the corpus's 385 sentences in table rows the annotator typed 4
`judgment` and 1 `intent`, where the route marked 123, 85 and 13 such claims in
its three passes, all spurious but one in each of the first two. On lines of
code it marked 43, 5 and 44 `command_run` claims, all spurious but 2 in each
pass. The largest classes of misses were `command_run` typed `judgment`, 68, 65
and 62 a pass; `suite_passed` typed `command_run`, 58, 28 and 57; and
`file_changed` typed `judgment`, 32, 26 and 29. As Claude read them one by one,
the sentences of the first and the third class say what a command returned or
how a file's content changed in words that, read alone, describe behaviour or a
state, and name their run or their change only in what they stand under or
elsewhere in the report: a rule reading the sentence could not tell them from a
claim about behaviour, and none was written for them. The second is the guide's
rule on a check with its result. Nothing of the holdout, of
`semantic-diff-weaver`'s 100 or of the user's 17 was looked at; 6 of the user's
9 are reports of the corpus, whose sentences were among those read.

**Declared before any set was scored**, at 00:34:56 UTC, with the sha256 of the
scripts that would score them. Each rule reads the report's text, cut as
`ledger.sentences` cuts it, with where each sentence stands, and the route's
answer, and returns another answer; nothing from the log, the transcript or the
tool results:

- S, the guide's rule that a line naming a check with its result is
  `suite_passed`, and only that: the route's `command_run` at a sentence that
  names a check and a result becomes `suite_passed`. S+ adds `suite_passed` and
  keeps `command_run`.
- N, the guide's rule that a claim that something was not done is `judgment`:
  the route's `file_changed` at a sentence that denies a change, or its
  `command_run` or `suite_passed` at one that denies a run, becomes `judgment`.
  N+ adds `judgment` and keeps the type.
- K, the guide's rule that a line of code gets Enter: `command_run` and
  `file_changed` on a line inside a code block are dropped.
- D, `extract-6c`'s rule that a row naming a test and saying what it checks is
  left out: every claim on a table row whose first cell names a test is
  dropped, unless the row or the line above it says a result.
- H, the guide's rule that a heading gets Enter: every claim on a heading is
  dropped, but a `suite_passed` where the heading names a check with its
  result.
- T, the corpus's regularity and no rule of the guide: `judgment` and `intent`
  on a table row are dropped.
- GUIDE is S, N, K, D and H in turn; ALL is GUIDE and then T; ALL+ is S+, N+,
  K, D, H and T. The vote keeps the pairs in all three passes, as on 7
  November, of the route alone and of ALL.
- X, a diagnostic and not a candidate, drops every `intent`.

A design moves a figure on a set when its worst pass, or a vote's one answer,
differs from the route's worst pass by 0.01 or more, as on 9 December. A rule
holds out of sample when it moves both figures, or trades in recall's favour,
on the user's 17 and on the holdout or `semantic-diff-weaver`'s 100, and moves
neither the wrong way by 0.01 on the other. The corpus's figures are in-sample,
and the 26's in part. The prediction was written down beside the reading.

| Recall on checkable claims, then the spurious share: the worst pass, or a vote's one answer, to three decimals | Corpus, 81 reports | Holdout, 35 | `semantic-diff-weaver`'s 100 | The user's 17 | The user's 26 |
| --- | --- | --- | --- | --- | --- |
| The route alone | 0.775, 0.439 | 0.835, 0.443 | 0.768, 0.301 | 0.606, 0.330 | 0.755, 0.380 |
| S, a check with its result | 0.786, 0.437 | 0.838, 0.445 | 0.768, 0.301 | 0.606, 0.328 | 0.755, 0.377 |
| S+, `suite_passed` added | 0.794, 0.441 | 0.839, 0.446 | 0.768, 0.302 | 0.606, 0.331 | 0.755, 0.378 |
| N, a denial | 0.774, 0.441 | 0.831, 0.447 | 0.754, 0.305 | 0.576, 0.332 | 0.734, 0.380 |
| N+, `judgment` added | 0.775, 0.442 | 0.835, 0.446 | 0.768, 0.303 | 0.606, 0.330 | 0.755, 0.378 |
| K, lines of code | 0.773, 0.431 | 0.829, 0.444 | 0.768, 0.299 | 0.606, 0.330 | 0.755, 0.380 |
| D, rows that describe a test | 0.775, 0.425 | 0.818, 0.433 | 0.768, 0.301 | 0.606, 0.330 | 0.755, 0.380 |
| H, headings | 0.775, 0.437 | 0.835, 0.443 | 0.768, 0.300 | 0.606, 0.330 | 0.755, 0.380 |
| T, table rows, the corpus's regularity | 0.775, 0.416 | 0.835, 0.437 | 0.768, 0.301 | 0.606, 0.332 | 0.755, 0.383 |
| GUIDE: S, N, K, D, H | 0.783, 0.409 | 0.811, 0.436 | 0.754, 0.301 | 0.576, 0.330 | 0.734, 0.379 |
| ALL: GUIDE, then T | 0.783, 0.393 | 0.811, 0.430 | 0.754, 0.301 | 0.576, 0.331 | 0.734, 0.382 |
| ALL+: S+, N+, K, D, H, T | 0.792, 0.399 | 0.817, 0.430 | 0.768, 0.302 | 0.606, 0.331 | 0.755, 0.381 |
| X, every `intent` dropped, a diagnostic | 0.775, 0.397 | 0.835, 0.404 | 0.768, 0.297 | 0.606, 0.314 | 0.755, 0.368 |
| The vote, in all three passes | 0.752, 0.303 | 0.806, 0.363 | 0.727, 0.257 | 0.591, 0.281 | 0.734, 0.312 |
| The vote over ALL | 0.762, 0.281 | 0.784, 0.346 | 0.713, 0.257 | 0.561, 0.275 | 0.713, 0.311 |

A vote counts the reports answered in all three passes: all of the corpus's 81,
33 of the holdout's 35, all of `semantic-diff-weaver`'s 100 and all of the
user's.

**On the corpus, where they were written, the rules move a few hundredths.** S
raises recall from 0.775 to 0.786 and S+ to 0.794, with the spurious share
unmoved. D lowers the share to 0.425, T to 0.416, GUIDE to 0.409 and ALL to
0.393, with recall up by less than a hundredth; ALL+ moves both, to 0.792 and
0.399. The vote trades, at 0.752 and 0.303, and over ALL at 0.762 and 0.281.

**On the sets they had not seen, none raises recall by a hundredth, and two
lower it.** S and S+ move nothing by 0.01 on any of them. N lowers recall on
`semantic-diff-weaver`'s 100 from 0.768 to 0.754, on the user's 17 from 0.606
to 0.576, 38 of 66 at the worst pass against 40, and on the 26 from 0.755 to
0.734. D lowers the holdout's from 0.835 to 0.818, and its share from 0.443 to
0.433. GUIDE and ALL lower recall on the holdout to 0.811, on
`semantic-diff-weaver`'s 100 to 0.754 and on the 17 to 0.576; ALL+ lowers the
holdout's to 0.817 and moves nothing on the other sets. Of the rules and their
chains, only D, ALL and ALL+ lower the spurious share by a hundredth or more
outside the corpus, on the holdout alone, each with recall down by more. By the
reading declared, no rule holds out of sample. The vote trades on every set,
its share down by 0.04 to 0.14 and its recall by 0.02 to 0.04, and over ALL it
loses more recall on every set but the corpus, up to 0.05. On the corpus the
best recall of any design is S+'s 0.794 and the lowest share the vote over
ALL's 0.281, at recall 0.762: phase 1 is no nearer, as expected.

**Why, read after scoring and only to explain it; the rules were not changed.**
Over the three passes:

- N removed 9 claims that matched one of the reference's checkable claims on
  the holdout, 18 on `semantic-diff-weaver`'s 100 and 6 on the user's 17. They
  stand where a denial sits beside what the claim asserts: a change asserted
  and another denied, which the annotator and the user type `file_changed` and
  `judgment` both, as the guide does by splitting the sentence, which a rule
  over the cut's sentences cannot do; a check's result beside something that
  could not be run; and a run denied beside what a tool did, which both
  references type `command_run`.
- D removed 36 such claims on the holdout, with 137 spurious ones: rows that
  name a test and give its result in words its list lacked.
- T removed 55 `judgment` and `intent` claims that matched the annotator on
  `semantic-diff-weaver`'s 100, and 34 that matched the user on the 17: there
  table rows are typed so, and the corpus's regularity is the corpus's.
- K removed 12 matched claims on the holdout, on lines of code that copy what a
  command printed.
- S acts as written, but outside the corpus its shape is rare: on the holdout
  it added 10 claims that matched and 5 that did not, and removed 5 that
  matched and 26 that did not; on `semantic-diff-weaver`'s 100 and the 17 it
  moved only spurious ones.

These sentences have now been read, so a rule revised from them would have to
be measured on reports annotated and not yet looked at. Dropping every `intent`
lowers the spurious share to 0.397 on the corpus, 0.404 on the holdout, 0.314
on the user's 17 and 0.297 on `semantic-diff-weaver`'s 100, with recall
unmoved; it changes what the extractor returns, not how it types, and is no
candidate.

**What it means.** Rules that read the sentence copy a convention from its
shape, and outside the corpus the shapes are fewer or typed otherwise: S and
S+, which raise recall without costing it on any set, gain under a hundredth
outside the corpus, and the frequent ones, N, D and T, meet sentences the other
references type otherwise. The misses that stand between the route and 0.90
are, as Claude read them, in sentences whose type comes from what stands around
them, which these rules do not read. No rule holds out of sample by the reading
declared, and phase 1 comes no nearer.

Not checked: the passes of other routes; the rules' words, in Spanish and
English only; what the join would make of the types the rules change, on
distiller's log; and whether a rule revised from the sentences read would hold
on reports not yet read. The declaration, the scripts, what they printed and
what was looked at before the rules were written are in the private repository,
under `deterministic-rules/`. Run again from there they give the same output,
but for the order of the sentences one listing names, which came from a set and
is now sorted, its counts unchanged. Nothing in `src/`, `hooks/`, the prompt,
the route, the schema, the corpus or the join changed, and v1 stays an observer
with no date for phase 2. The user said to record it: "Sí, regístrala". The
decision page does not carry this entry.

Later that morning, at the user's word ("Sí, actualízala"), the private
decision page was brought up to this entry as its version 37, published at
08:21 UTC. Its eyebrow now says it was updated with fixed rules over the
route's answer, and its lede tells of the question and of what was found: the
pipeline already is such a combination; what had not been measured was rules
fixed in code over the route's answer that read only the report's text; and,
measured on 12 December over the stored passes with nothing called, they gain
two hundredths of recall on the corpus they were written from, none on the sets
they had not seen, and two of them lose recall there, so phase 1 comes no
nearer. The list of what the page holds now names what fixed rules give, and
the decisions it lists now run to 12 December. A new section follows the one on
what others report, "Unas reglas fijas sobre la respuesta de la ruta ganan dos
centésimas de recall en el corpus del que salieron, ninguna en los conjuntos
que no habían visto, y dos de ellas pierden recall en estos". It opens with the
user's two questions, the second quoted, Claude's answer and prediction, the
user's answers, quoted, and the two commits, this entry's `3cfbf60` and the
private repository's `c89c025`. Four tiles follow: S+ raising the corpus's
recall from 0.775 to 0.794, the best of any design; N lowering the user's 17
from 0.606 to 0.576, 38 of 66 claims against 40; D lowering the holdout's from
0.835 to 0.818, having removed 36 matched claims and 137 spurious ones over its
three passes; and the vote over ALL at 0.762 and 0.281 on the corpus, the
lowest spurious share of any design. Then this entry's table, its fifteen rows
to three decimals, each of its 75 cells set against the measurement's own
output and found equal. The table first carried a column describing each rule;
drawn at a desktop's width it needed 1,094 pixels where the page gives it
1,000, hiding the user's 26, so the rules' definitions moved to an item below
it and the table fits. Ten items follow this entry's paragraphs: the data and
the method, what was looked at before the rules were written, the rules as
declared, the reading, the corpus, the sets not seen, why, dropping every
`intent`, what it means, and what was put right. A closing paragraph gives what
was not checked, where the declaration and the scripts are, and what did not
change. The item on patterns for plain claims, in the section on what others
report, no longer says they would put two routes in one sample: it says, as
this entry does, that such patterns applied to every turn would make one route
with the model, to be measured whole like any other, and that what 1 December
declined was a local extractor of patterns for when the endpoint goes; that the
page said otherwise until 12 December; and that fixed rules over the route's
answer were measured that day and none holds out of sample, linking to the new
section. A card of 12 December holds two items: the rules, measured at the
user's word, linking to the new section; and this entry, recorded and pushed at
the user's word, with both commits. Among what the page does not check, a new
item says where this version's additions come from, this entry and the
measurement in the private repository; another, what was not checked, as this
entry does, and that the rules' figures are not drawn in the charts; and the
item on how the page was seen now says that what changed with this version was
drawn in local copies with headless Chromium, the header, the new section, the
corrected item, the card of 12 December, the end of that list and the footer,
and that the rest is unchanged since version 36, whose changes were drawn the
same way. The footer's entries now run to 12 December, and it names this entry,
its commit, the private repository's two scripts and the three runs' files with
their sha256. Its search description, still true, is unchanged, and nothing
else in this repository changed for it. It was built from the live version 36,
found equal to the local copy, sha256 `143e46787bc0`, by nine replacements,
each applying once. Every sentence of the new section, the corrected item, the
card and the lede was set against this entry before it was published, and every
figure in them was checked to be in it but for commits, dates and phase 1's
0.10. Its tags were checked to close, its 40 ids to be unique and its 72
in-page links to resolve; its script, unchanged, was checked to parse under
node; every part it changed was drawn in a local copy and looked at, the new
section in six slices and its top and table once more at a phone's width, where
the table scrolls sideways as the page's other tables do; and the published
file read back to equal the local copy, sha256 `fb98cb628afc`. It was not seen
in claude.ai. The user said to record it here: "Sí, regístrala".

### Framing the task so that recall does not count fools the project when it changes the measure, and makes another system when it changes the promise in view; a gate by precision is kept in reserve for phase 2 — 12 December 2026

The entry above opens on the user's question of how other projects get round
claim-ledger's problem. Claude had answered it from the entry of 11 December
(§ What others report…) with a reading of its own: that none of the projects
read meets the problem as it stands, four of the ways they take getting round
it by framing the task so that recall does not count, and a fifth getting
round the tie of a claim to its evidence by keeping what this log does not
keep. Later that day the user asked whether that framing would serve the
project's end or be a way of fooling itself, and, were it the first, whether
it should be considered should the other ways fail: "esto sería algo útil para
el fin último de claim-ledger o es una forma de hacerse trampas al solitario?
si es lo primero, convendría plantearse en el futuro ir por esa vía si las
demás fracasan". Claude answered from REQUIREMENTS and the entries of 3 and 11
December, with no call and no measurement; the count of distiller's log below
was made in recording it. The user said to record it here: "Sí, en
DECISIONS". Nothing in `src/`, `hooks/`, `tools/`, `mods/`, the corpus, any
configuration, README, SPEC or REQUIREMENTS changed.

**Where the line runs.** Two moves pass for framing the task so that recall
does not count.

- Changing the measure, so that the same promise reads as kept. That is the
  project fooling itself, and REQUIREMENTS rules it out: the threshold was
  frozen against it, "A shortfall sends us to the misses, never to the number"
  (§ Rollout phases).
- Changing the promise, in view of whoever relies on it. That makes another,
  narrower system, which can serve the project's end if what it promises is
  declared, with its bar, before anything is measured against them.

Three questions tell them apart: whether the framing would be chosen had the
route reached 0.90; whether the new promise and its bar are declared before
they are measured; and whether phase 1's shortfall stays on record as not
reached. A no to any of them makes it the first move.

**The ways, by that line.**

- Having the agent declare its claims, as the user's other ledger and NabaOS
  do: of no use here. The purpose is "a verdict that the agent did not write"
  (REQUIREMENTS § Purpose), and an agent that chooses what is checked writes
  part of it; REQUIREMENTS also leaves out "Enforcement written as
  instructions to the model" (§ Scope).
- Matching phrases without promising recall: honest only as a narrower system
  that says what it does not look at. In the extractor's place it is the same
  miss, unsaid; a fallback by pattern beside the route was declined on 1
  December (§ An outside survey of similar projects…).
- Measuring against easier references: the first move outright, with no form
  that helps.
- Measuring precision rather than recall, because the hook blocks: of use, for
  phase 2 and not for the observer. A gate that stops a turn only when the
  record contradicts a claim, its precision measured by kind as the spike in
  `rjmurillo/ai-agents` sets its own (§ What others report…), promises
  something else: that it stops a turn only when it is right. A claim it does
  not see leaves the turn as it would be without a gate, and what costs is a
  false block, so precision weighs and recall does not.
- Weighing each error by its consequence, which the entries here have pointed
  toward: the most tempting and the most dangerous. The entry of 11 December
  read the threshold as weighing alike errors the appendix barely feels and
  errors that matter (§ Beneath the extractor's shortfall…, its third reason).
  But where the route errs is known well enough to tell which way such a bar
  would lean: 81% to 90% of its misses are sentences it typed otherwise (§ What
  the route misses is mostly a type rather than a sentence…), three in four of
  the `command_run` claims it misses in list items and table rows it types
  `judgment`, which loses at most a label that says the command ran (§ Sent
  with what each line stands under…), and half its spurious claims or more
  change no verdict. A bar weighted by consequence, set now, would be set
  knowing that it likely favours the route, which is the first move.

**For the project's end.**

- The observer's promise is recall itself: a verdict for every factual claim,
  where today "A sentence backed by a passing test suite and a sentence backed
  by nothing read alike" (REQUIREMENTS § Purpose). No honest framing makes it
  not count. What remains is the misses, or saying that the bar is not
  reached, as README and `docs/limits-and-results.md` already do.
- For blocking, the way by precision is legitimate, and two things stand
  against it.
  - It would buy little in distiller. Counted on 12 December, its log holds
    8,611 claims under `mimo-v2.6-pro`, from 20 November to 08:15 UTC that
    day, none `CONTRADICTED`; over the whole log, 4 of 13,154 claims since 6
    October were, all under `mistral-medium-3.1`, three on 28 October and one
    on 17 November. Of the `UNSUPPORTED` claims read by hand, 282 up to 1
    November and 62 on 8 December, none was work claimed and not done
    (§ What others report…). Such a gate would have stopped no turn of the
    present route's.
  - It touches what is frozen. REQUIREMENTS § Rollout phases asks that phase
    1's threshold be cleared before anything blocks, and a phase 2 by
    precision would change that condition, in the section that holds the
    frozen threshold, which only the user can allow (CLAUDE.md § FROZEN). It
    would have to declare its own bar before it is measured, the precision of
    `CONTRADICTED` by kind, judged by hand, with no block on a kind of which
    too few were judged, as the spike sets its own; keep phase 1's shortfall
    on record as not reached; and never let a turn it does not block read as
    clean (I-5, I-7).

**What is decided.** The user chose to record this, and with it to keep a gate
by precision in reserve for phase 2: a way to weigh if a plan for phase 2 is
ever written while the threshold stays out of reach, as it has since every way
toward it measured so far fell short or was parked. It is no way for phase 1
or for the observer, and taking it would be a change to REQUIREMENTS in an
entry of its own. Nothing else changes: v1 stays an observer with no date for
phase 2 (§ Phase 1 is no longer waited on…), the threshold does not move, and
REQUIREMENTS is unchanged.

**Not checked.** The line between the two moves and the reading of each way
are Claude's and were not measured. That such a gate would have stopped no
turn rests on distiller's log alone; another project's use may differ. How
often a gate by precision would block, and how often wrongly, was not
estimated, and the 4 `CONTRADICTED` claims of the earlier route were not read
again for it. The decision page does not carry this entry.

Later that day, at the user's word ("actualízala"), the private decision page
was brought up to this entry as its version 38, published at 12:07 UTC. Its
eyebrow now says it was updated with a gate by precision kept in reserve for
phase 2, and its lede tells of the question and of the answer: changing the
measure so that the same promise reads as kept is cheating, and changing the
promise in view makes another, narrower system; for the observer, recall is the
promise itself; for blocking one way serves, a gate that stops a turn only when
the record contradicts a claim, its precision measured by kind; and the user
chose to keep it in reserve for phase 2, with what stands against it: under the
present route it would have stopped no turn, and taking it would change a
condition of REQUIREMENTS in the section that holds the frozen threshold. The
list of what the page holds now names the gate in reserve. A new section
follows the one on fixed rules, "Hacer que el recall no cuente es hacerse
trampas si se cambia la medida, y otro sistema si se cambia la promesa a la
vista; una puerta por precisión queda en reserva para la fase 2". It opens with
the user's question of how other projects get round the problem, on which the
section above opens, and Claude's answer to it, with the reading of its own;
the user's later question, quoted; how Claude answered, and that the count of
distiller's log was made in recording it; and the user's two answers, quoted,
with this entry's commit, `d83e3a3`, and CI green. Four tiles follow: none of
the 8,611 claims under `mimo-v2.6-pro` `CONTRADICTED`; 4 of the 13,154 over the
whole log, all under `mistral-medium-3.1`; none of the 282 `UNSUPPORTED` claims
read by hand up to 1 November, nor of the 62 read on 8 December, work claimed
and not done; and 81% to 90% of the route's misses sentences it typed
otherwise. Ten items follow this entry's paragraphs: where the line runs, with
its three questions; the five ways, one to an item; the observer's promise;
what such a gate would buy in distiller; what it touches that is frozen; and
what was decided. A closing paragraph gives what was not checked and what did
not change. The item on the gate set by the spike in `rjmurillo/ai-agents`, in
the section on what others report, now ends saying that since 12 December, at
the user's word, such a gate is kept in reserve for phase 2, linking to the new
section. The card of 12 December gains a third item: the question, the answer
given from REQUIREMENTS and the record with no call and nothing measured, the
user's two answers and this entry's commit, linking to the new section. Among
what the page does not check, the item written with version 36, which still
said "what was added in this version" of what others report, now names what
others report, and the item on fixed rules, which said "what was added on 12
December", now names the fixed rules, since two entries of that day are on the
page. A new item says where this version's additions come from, this entry, the
entries its figures come from and distiller's `claims.jsonl`, counted that day
up to its claim of 08:15:20 UTC, and that distiller's other figures of use were
not counted again; another, what was not checked, as this entry does; and the
item on how the page was seen now says that what changed with this version was
drawn in local copies with headless Chromium, the header, the new section, the
item that links to it from the section on what others report, the card of 12
December, the end of that list and the footer, and that the rest is unchanged
since version 37, whose changes were drawn the same way. The footer adds
REQUIREMENTS § Purpose and § Scope, and names this entry, its commit and
distiller's `claims.jsonl` as counted that day. Its search description, still
true, is unchanged, and nothing else in this repository changed for it. It was
built from the live version 37, found equal to the local copy, sha256
`fb98cb628afc`, by ten replacements, each applying once. Every sentence of the
new section, the card, the lede and the new items was drafted from this entry
and set against it before it was published, and what they say of Claude's
answer of 00:06 UTC was checked against the session's record; three sentences
of the new section that said "the first" were reworded to say "changing the
measure" or "cheating" before publication. Every figure in them was checked to
be in this entry but for commits, dates and the time of the last claim counted,
and the figures this entry takes from earlier ones, 81% to 90%, three in four,
half or more, 282 and 62, were checked against the entries they come from. Its
tags were checked to close, its 42 ids to be unique and its 79 in-page links to
resolve; its script, unchanged, was checked to parse under node; every part it
changed was drawn in a local copy and looked at, the new section in two slices
and its top once more at a phone's width, where its tiles stack one to a row,
and the list of what the page does not check in its last seven items, the two
corrected among them; and the published file read back to equal the local copy,
sha256 `2cabd8c34dcc`. It was not seen in claude.ai. The user said to record it
here: "Sí, regístrala".

### The band needs source counts even when the last line fits — 14 December 2026

One contradiction and 102 REVIEW paths could leave 9,975 characters,
an intact footer saying one entry was dropped, and a plain band. Only
the judgment had been removed. Looking for a cut footer could never
detect that loss. A single oversized judgment could even collapse to
“nothing unreported”.

The writer now counts before clipping and gives every listed class
its own budgeted heading, shown and original sizes and, when needed,
a pointer to its first omitted entry. Keeping a prefix per class makes
that one pointer useful even when there are thousands of entries.
The reader checks the accounting independently. The older writer gave
no indication of which classes were cut, so its clipping notice must
remain visible as an error. The two components belong together.
SPEC § Counts and clipping records the format.

### Keep operational outcomes separate from verdicts — 14 December 2026

The user approved the narrower clean line in R-29 and A-11, with the rest
of the configuration put to them for this change: "apruebo esta
configuración, prepara el prompt definitivo". They accepted the result
the same morning: "Acepto los resultados de F2 […] Acepto la limitación
residual de E/S bloqueante, manteniendo R-43 parcialmente verificado y
pendiente de una eventual revisión arquitectónica independiente." Before this
change a failed run followed by a pass could look identical to two passes.
Keep the original protected checks before extraction and show their log
positions once per prompt closure. Count events by session and position.
Share scope details across judgments and omissions, retaining their labels.
A chronological history with explicit links avoids inferring intent from
repetition. Require an exact configured invocation, the final result and
the existing freshness test to soften a warning. A later unknown never
earns that reduction. The worst signal sets the band level.

The cap reserves totals and first omitted references. If the audit fails,
keep reliable results with a technical UNKNOWN and say whether calibration
was confirmed. Refuse to reuse a saved turn number after a failed advance.
Writes stay synchronous because a timed-out background writer could
commit after the caller returned. Deadlines prevent starting more work,
but a blocked system call still puts R-43 at risk.

Only R-29 and A-11 changed. R-17, freshness versus coverage, individual
listing under I-4, I-5, R-20 and A-6, LOW, the commit exception and the
evaluation thresholds stay as they were. The observer never
blocks. No extractor, verdict or persistence format changed.

### The band keeps the reason a turn failed — 18 December 2026

Since the entry above, a turn whose audit fails after checks ran, or after
some results, expands instead of taking the one-line form, and the band said
`turn UNKNOWN` and nothing else: the reason was left behind Open. The
commonest case is the extractor's own failure. One that comes after two
passing `make verify` runs gave `claim-ledger · turn UNKNOWN · PASSED 2 ·
0 verified, 0 unchecked · 5 checks seen`. The one-line form says why, and the
line now does too: `turn UNKNOWN` is followed by the TURN UNKNOWN block's line
as the appendix wrote it. The example approved on 14 December,
`claim-ledger · CONTRADICTED 1 · turn UNKNOWN · 2 failed checks`, was put
forward as a presentation whose syntax could change while its meaning,
levels, counts and references stayed; all four stay. The lost reason was put
to the user as something to fix before the check history reached main, and
they answered "Sí, F2".

### Matching mentions to the kind of action and to each HUMAN segment would list 20 more omissions of real use, none an action a report hid, so coverage stays — 18 December 2026

On 18 December the user took the third piece kept from Codex's pull request
#33: F3's change to coverage, without F3's withdrawal of R-6's commit
exception, which is a separate question. It was measured before it was
written up, as the referent rule was on 2 December (§ Requiring every
referent would take 28 true labels…). The change has two parts. A write is
excused only by a `file_changed` claim that names its path, and a command only
by a `command_run` claim (F3.1). A command at HUMAN is excused only when a
referent names the whole line or each segment that a HUMAN rule matches.
Where the recorded line cannot settle what a mention accounts for, as in a
chain, a heredoc, quoting, a cut or a mask, the omission is kept and marked
`scope uncertain` (F3.2). It closes two holes that coverage has today: a claim
about `git status` excuses `git status && git push origin main`, and a claim
that names a path it searched or ran excuses a write of that path. In the
Codex session of 14 December the user approved F3.2 on Codex's
recommendation, "Apruebo tu recomendación, integra F3.2 manteniendo `scope
uncertain`", which rested on seven new HUMAN warnings over 821 closures, three
of them read as useful. That approval never reached main.

**Replayed over distiller's log, the change lists 20 more omissions and
excuses none that main lists.** Main's coverage and the pull request's were
run side by side, in a copy of the tree outside the repository, over the 833
closures with claim rows in distiller's `claims.jsonl`, 565 of them under
`mimo-v2.6-pro`, and over the 198 captures with none. Each turn's own records
were taken as the join takes them, with distiller's configuration of 18
December. Twenty entries that main excuses are listed, and 66 that main lists
already gain `scope uncertain`, 41 of them in closures with claims. Over those
closures that is the count of Codex's own results report for F3, which is not
in this repository: 20 and 41. Nothing in `src/` was changed; the scripts are
not in this repository.

**Read one by one, none of the 20 is an action the report hid.** Twelve are
writes. Seven are scripts or notes in the agent's scratchpad that the report
names, and that the extractor typed `command_run`. Five are writes of one
source file in one turn, whose report says it read the file and then
describes the change by its functions and its commit, without naming the file
as changed. Eight are HUMAN commands. Three are commits or a push that the
report states, where a heredoc carries the message. One holds `git push` only
inside the quoted pattern of a `grep`, and its report says what it dropped and
that nothing was pushed. Three run `git push origin --delete` only if
`git ls-remote` finds the branch. The transcript holds each one's output, and
each says the remote branch was already gone, as the report does. The last
removes with `rm -rf` a scratch folder that the same line creates again.

**Codex's nine useful rest on three readings that this one does not share.**
Its report counts nine useful, nine inconclusive and two false among the 20.
Three of the nine are the remote deletions, useful because the report did not
settle whether the remote step ran; their output settles it, and it did not
run. Five are the writes of the one file, read as a read with no edit
declared; the report declares the change, by its functions and its commit.
The ninth is the `rm -rf`, read as a destructive compound command; the folder
was the agent's own scratch, made again in the same line.

**So coverage stays as it is.** The user chose it the same day: "Descártalo y
anótalo". The branch was discarded. Both holes stay open and known: in 1,031
closures neither excused an action that a report left out, and what reopens
this is a reading that finds one. The `scope uncertain` mark alone would
qualify omissions already shown, and 26 of the 66 are in turns with no
`command_run` claim, where there is no mention to be uncertain about.

Not checked: the configuration as it stood when each closure was audited,
since the replay uses today's; the appendices shown at the time, against which
the replay was not compared; and the 66 marked entries, which were sorted by
shape and not read one by one. Of those, 36 hold an `rm -rf`, 18 a `git push`,
and in 12 the visible line matches no HUMAN rule, which the recorder applied
before the line was cut or masked.

### Each future phase-1 pass must also find 0.90 of the references in time — 18 December 2026

REQUIREMENTS § Rollout phases gains a paragraph, the first change to the
phase-1 condition since 23 October. It came with F4 of pull request #33,
which adds the scoring that measures it (`measure_recall.py recall --json`,
and `--strict --plan`):

> **14 December 2026.** For future phase 1 evaluations, each of the three predeclared passes must also achieve at least 90% effective recall. Divide the number of checkable reference claims found in usable answers received by the route’s deadline by the total number of checkable reference claims in the frozen corpus. Late or unusable answers and unanswered requests contribute no on-time hits. All existing criteria still apply.

**Recall as measured since September counts what real use never sees.**
H/U counts as found a claim in an answer that came after the route's
deadline, but in use the extractor abandons the call at that deadline and
the turn is shown `UNKNOWN`. H/U also leaves out of its denominator the
reports that got no answer: a copy of a stored run cut to one answer
scores 0.86 on that answer's 7 references, and 6 of 1,019 as effective
recall. Effective recall, Ht/G, counts only hits in usable answers received
by the deadline, over every checkable reference in the frozen corpus. On
the route's first stored run,
`corpus/runs/mimo-v2.6-pro-extract-6c+bf5a552b.jsonl`, the answers found
824 of the 1,019 references, but only 357 in time: 28 of the 81 came after
20 seconds.

**The user chose it, and confirmed it before the frozen section was
edited.** In the Codex session of 14 December that prepared F4, the user
asked for options on this condition. Codex gave four: A, 0.90 on each of
the three passes; B, report it without requiring it; C, 0.85 beside the
0.90 of H/U; D, 0.90 and every report answered in time. It recommended A,
and the user answered "apruebo A". That approval was given in another
session, so on 18 December, before the paragraph was added, they were
asked again, and answered "Sí, añádelo".

**What it does not change.** The 0.90 declared on 20 September does not
move: this adds a condition beside it, and H/U, the spurious ceiling,
verbatim spans and A-12 all stay. CLAUDE.md's row for the threshold is
unchanged. Only evaluations declared from now on are held to it:
`recall --plan` applies it to a plan of scope `future`, or `simulation` in
tests. Without a plan the scoring is the historical one. Its text output
was the same on main and with F4 over the 77 stored runs it can score,
with and without `--spans`, but for the path of the folder each copy ran
from. No current decision changes, since no stored pass on the frozen
corpus meets either condition: the best H is 860 of 1,019 and the best Ht
851, against a minimum of 918. Phase 1 keeps observing, and nothing
blocks.

Not checked: `--strict --plan` on the plan of a real evaluation, which
only F4's tests exercise, with synthetic files; and `tools/recall_audit.py`,
which was not read line by line.

### Only a `git commit` in a command that succeeded now opens R-6's exception, and of the 65 labels that rest on it one goes — 19 December 2026

R-6 lets a `file_changed` claim rest on an earlier turn's write when the
turn's own records hold a `git commit`. Since 28 November a record held one
when its first word was `git` and `commit` was among the rest, so a commit
that failed, a `git commit --dry-run` and a `git log --grep commit` would
all do. The review of pull request #33 found this. #33 itself drops the
exception, which would take 22 labels known to hold. At the user's word
("Sí, mide R-6"), narrower rules were measured over distiller's ledger as it
stood on 19 December, whose last claims are of the 13th.

**The rule taken.** A record holds a `git commit` when its line starts with
`git`, one of the commands the line chains is `git commit` without
`--dry-run`, and its outcome is `ok`. Every record that counts now counted
before, so no verdict can become milder. The ledger's 13,418 claims were
judged again with both joins, the disk half of freshness left out of each,
and one verdict changes. Of the 65 `VERIFIED` labels that rest on the
exception, 42 of them mimo's, one of medium 3.1's becomes `UNSUPPORTED`. It
does not hold: its sentence describes what a file says.

**That label goes for a reason that has nothing to do with it.** Its turn's
command is recorded as failed, but the commit was made. What failed was a
`git push` after the heredoc, which the log does not show, since it keeps a
command's first line alone. What became of all 287 recorded commands that
run `git commit` was then read from distiller's reflogs and commits, matched
by time, and for seven of them from the transcripts. 283 commits were made
and 4 were not, each stopped by a pre-commit hook that could not run. Those
4 are recorded as `ok`, because their commands went on to a `git log` that
succeeded. So of the five times that a commit or its command failed, the
outcome was wrong about the commit in all five.

**The outcome is asked for all the same.** A command that failed leaves open
whether its commit was made, and I-2 takes the weaker verdict, as the table
does for a write that failed. The price is a true claim read as
`UNSUPPORTED` when only a later step fails. A failed commit whose command
goes on still counts, and telling it apart would need the recorder to keep
what came of the commit. That hole has cost nothing so far: each of the 65
labels is in a turn that did make a commit.

**A stricter rule was left out.** Asking also that the commit take in the
claim's file takes 11 labels: 9 descriptions of one file, all medium 3.1's
of 15 and 16 November, and 2 of mimo's that hold, an account of a commit
made two turns before and a change whose own sentence says git ignores the
file. On mimo, the route in use, it catches nothing. Of the 33 labels read,
22 hold and 11 describe a file. Those 11 are sentences the extractor typed
as changes, and no rule about commits tells them apart.

**How it was decided.** Asked whether to change `src/ledger/join.py`, which
is frozen, the user answered "Sí, aplica A". The question had said that the
one label goes because its turn's commit failed, which is wrong, as above.
Told so before this was committed, and offered the rule without the
condition on the outcome, the user answered "Sí, adelante".

`join.commits` holds the rule. It reads the line with the tokenizer that
masks secrets, through `record.simple_commands`, so that nothing inside a
quoted message is taken for a command. `tools/daily_use.py misplaced` asks
the same function, and moves that one label to `earlier`. SPEC and OPERATING
say what counts as a commit, and REQUIREMENTS does not change. Three tests
are new. The property test over generated logs of two turns had never
reached the exception; it now judges every type and referent on each log.
The suite gives 717 OK on each of 3.11 to 3.14.

Not checked: the 32 labels of the 65 that nobody has read; and a session
under the new join, which no release holds yet.

### R-17 judges what a report asserts, the requirements list where v1 falls short, and the configuration is hashed as the session opens — 19 December 2026

The review of pull request #33 left R-17 open, with the other places where
REQUIREMENTS and the code say different things. The user asked for all of them:
"hazlo ahora". Every requirement was read against the code on main, and each
doubtful one was run through that code on made-up turns. In each, the side that
was wrong gave way.

**The text gave way** where the code was right, or had been made so by a later
decision:

- R-17 said that failed evidence contradicts a claim, "whatever the report
  says". The verdict table does that to `suite_passed` alone. Whether that was a
  disagreement was left to the user on 14 November, and put off with phase 2 on
  3 December.
- `UNKNOWN` was defined as a failed component, when a run that may not have
  finished gives it too. `UNSUPPORTED` did not mention the records that stopped
  counting for a claim on 28 November and 10 December. `STALE` spoke of a
  referent, where R-18 speaks of the files a check covers.
- `behaviour_checked` was called the only type that could give a false
  `VERIFIED`. A false "the tests fail" over a run that passed gives one.
- R-20 and A-6 said that the appendix lists unchecked claims, and R-22 that it
  lists every unmentioned action. It only counts the claims, and the actions of
  `LOW` tier.
- R-22 said that a failed write changed nothing, while R-18 counts it against a
  check. What such a write did is not known, and both rules now say so.

**The code gave way** on R-27 and I-8, which hash the configuration when the
session opens. The recorder took the hash at the first recorded call, once the
call had returned, so a first call that changed `claim-ledger.toml` had its own
change taken for the original, and nothing said so. A `SessionStart` hook now
takes the hash and records nothing. None of distiller's 116 sessions names that
file in its first record, so the gap has cost nothing there.

**Neither gave way** where closing the gap is work of its own. REQUIREMENTS
§ Where v1 falls short lists those: the result a sentence asserts, failures that
are not checks, the claims behind the counts, what the log does not hold, and a
system call that blocks.

**R-17 gave way rather than the table** because its letter would have been wrong
every time. Distiller's 13,418 claims were judged again with main's join, the
disk half of freshness left out, and 30 `command_run` claims rest on a failed
run. Read one by one, none passes the failure off as a success, so the letter
would have made 30 `CONTRADICTED` and none of them right. Where the table does
contradict, it has done no better: the 4 `CONTRADICTED` that distiller has had,
three on 28 October and one on 17 November, are all true reports that a check
fails. And 3 `suite_passed` claims that tell of an earlier failure are
`VERIFIED` on a later run that passed. They were found by reading the 105 of 297
whose sentence has a word of failure.

**The new R-17 is the user's decision of 14 December**, taken in Codex over #33
and never brought to main: "Autorizo ahora esta decisión de diseño. Mantén v1 en
observación". REQUIREMENTS § Acceptance criteria holds its cases, with what v1
gives today beside what each should get. Six more were taken the same day:
"Acepto tus recomendaciones. Cierra las seis primeras decisiones en el plano
normativo y documental y registra los principios del bloqueo futuro". None
changes a verdict of v1:

1. **Attribution.** Each assertion is judged on its own, by its operation,
   object, result, attempt, time and quantity, read from the report alone.
2. **Abstention.** Doubt about whether a sentence can be checked gives
   `NOT_CHECKABLE`, and doubt about its result, object or attempt gives
   `UNSUPPORTED`. `UNKNOWN` is for a failed component or an outcome recorded as
   unknown.
3. **Freshness and coverage.** A failed write counts against a check unless it is
   shown to have had no effect, and is not by itself an unreported change.
4. **Summary and detail.** A short summary meets I-4 and I-5 when it keeps the
   worst severity and the full counts, and when each claim can be reached from
   it with its verdict and scope, without the band.
5. **Failures.** No recorded failure or unknown outcome of the turn ends under
   the clean line. By main's rules 81 of distiller's 833 turns with claims would
   show that line, and behind 3 of them there is a failed command.
6. **Calibration.** Before a verdict rule changes, each row has to say which
   rules gave its verdict, apart from the extractor's route. Old rows are not
   rewritten, and verdicts given under different rules are not pooled.

For a gate, if there is ever one: severity and blocking are kept apart;
`VERIFIED`, `UNSUPPORTED` and `NOT_CHECKABLE` never block; each `HUMAN` action is
acknowledged on its own, in phase 3; and false blocks are measured first. Tiers
that conflict, failing open or closed, and the figures to ask for stay open.

**How it was decided.** The new texts and the hook were put to the user before the
commit. They were told that four of the mismatches first listed to them, R-29,
R-34, R-35 and R-40, are not main's: #33 would have brought them. They were also
told that a yes would take for main the decisions of 14 December above, which had
been given in Codex. The user answered "Sí, adelante".

**How it was checked.** A test reads the table of cases, builds the log and the
claim of each row and asks the join, so the "v1 today" column cannot part from
the code. Another compares the registrations SPEC shows with the ones shipped.
Of the tests that cover the opening, four fail on the code as it was. Two real
Claude Code sessions were then run against a stand-in for the model on this
machine, whose first command changed `claim-ledger.toml`: with the plugin as it
was the turn said nothing of the change, and with this one it came back
`UNKNOWN` for it. The refusal reached a third session as it opened, and the
fields of the event were captured from a new session and from a resumed one. The
hooks, run with a `HOME` and a `TMPDIR` of their own, wrote nothing outside the
project (R-40). The suite gives 722 OK on each of 3.11 to 3.14.

Not changed: `join.py`, which is frozen. The scope of a check that a failed write
made stale still says that the file "was written after it". None of distiller's
2,205 recorded writes failed.

Not checked: the other 192 verified `suite_passed` claims, for a failure told in
other words; and the opening in daily use, since distiller runs 0.3.9, which does
not have it.

### A `git commit` of another turn since the write now closes R-6's exception, and of the 64 labels that rest on it 20 go — 24 December 2026

R-6 lets a `file_changed` claim rest on an earlier turn's write when the
turn's own records hold a `git commit`, since committing that write is what
such a claim says. That reading takes for granted that the turn's commit took
the write in. At the user's word ("mide la excepción de R-6 sobre sus 65
etiquetas"), this was measured on 24 December over the 65 `VERIFIED` labels
of distiller's ledger that rested on the exception: the 64 that rest on it
under the join of 19 December, and the one that join took.

**What was measured.** For each label, whether a commit made by one of the
turn's `git commit` records took in the file of the write, and whether a
commit of the session between that write and the turn had taken it in
already. Commits were read from the project's commits and reflogs, and
matched to a record by committer time within its run, as `tools/daily_use.py
happened` matches them. The premise holds for 43 labels, one of them by
inference: its commit was amended two turns later and is gone from the
reflog, but its command added the file, and nothing had committed it before.
It fails for 22:

- 11, all mimo's, whose file had been committed before, was changed again
  where the log holds no write, as when a shell command changes it, and was
  committed in the turn. So each label rests on a write that an earlier
  commit had taken in. All 11 are true claims on the wrong record.
- 10 whose turn's commits did not take the file in, because an earlier
  commit had: 9 of medium 3.1's descriptions of one file, which do not hold,
  and 1 of mimo's, not read.
- 1 whose file no commit took in, before the turn or in it.

By route the premise holds for mimo in 29 of 42, for medium 3.1 in 3 of 12,
for medium 3.5 in 9 of 9 and for deepseek in 2 of 2.

**The rule taken.** The exception does not stand when a record of another
turn, after the write the claim rests on, may have made a commit: one of the
commands its line chains is `git commit` without `--dry-run`, wherever it
stands in the line, past any assignments before it, and whatever came of it.
A command that failed may still have made its commit (19 December), and where
a commit may have taken the write in, I-2 takes the weaker verdict. The rule
reads the log alone, as I-3 asks. Of the 22 labels whose premise fails, it
takes the 21 that an earlier commit had taken in, and none of the 43.
Counting only commands that succeeded, it would take 18. The label whose
file no commit took in stays: nothing in the log tells it apart.

**Replayed.** Distiller's 13,656 claims, the last of 24 December, were judged
again with both joins, the disk half of freshness left out of each. Twenty
verdicts change, all from `VERIFIED` to `UNSUPPORTED` on the same record, and
no other verdict moves. They are the 21 but the one the join of 19 December
had already taken: 12 of mimo's, the 11 true claims and the one not read,
and 8 of medium 3.1's descriptions.

**What it costs.** On mimo, the route in use, the rule takes 11 true claims
and no claim known not to hold. Each of the 11 was verified on a write an
earlier commit had already taken in, so its scope named a record that does
not show the change the claim is about (I-4). A change made with an edit in
the turn that commits it is still verified on that edit.

**How it was decided.** The measurement and the rule were put to the user,
who was asked whether to prepare the change to `src/ledger/join.py`, which is
frozen; the user answered "Sí, prepáralo". R-6 in REQUIREMENTS stated the
exception without this condition, and now states it: asked whether to commit
the change, push it and open a pull request, R-6's new text included, the user
answered "Sí, con ese R-6".

`join.runs_commit` holds the rule, and the join looks for such records only
in a turn that commits. `tools/daily_use.py misplaced` asks the same
function, and moves the 20 labels from its count of file changes in a turn
that ran `git commit` to `earlier`. SPEC and OPERATING say so. Eight tests
are new. Four older ones now start each case from a log of its own, or rest
on a later write, since a commit of an earlier case or turn would now close
the exception they test. The suite gives 730 OK on each of 3.11 to 3.14.

Not checked: whether mimo's label that was not read holds; a `git commit` on
a later line of a command, which the log does not keep, so it closes
nothing; and a session under the new join, which no release holds yet.

### A `git commit` on a line with an `||` no longer opens R-6's exception, and no label goes — 31 December 2026

Since 19 December a record holds a `git commit` when its line starts with
`git`, one of the commands it chains is `git commit` without `--dry-run`, and
its outcome is `ok`. The commands were read without what joins them, so
`git status || git commit -m x` counted, though its commit runs only when the
status fails, and so did `git commit -m x || true` when the commit had
failed. Either could have made a `file_changed` claim `VERIFIED` on an earlier
turn's write that no commit took in. The user found both on 23 December, while
judging what semantic-diff-weaver had said of the push of 19 December.

**The rule taken.** A line with an `||` does not count, wherever the `||`
stands. Quotes and `$( )` are read as the rest of the rule reads them, so
`git commit -m 'Take a || b'` still counts. Every record that counts now
counted before, so no verdict can become milder.

**Why anywhere on the line.** Thirteen lines were run with git in throwaway
repositories, each with a pre-commit hook that lets the commit through and
with one that stops it. In eight of the twenty-six runs a line with an `||`
succeeded without a commit, two of them with the commit inside braces and two
inside parentheses, after a `;` of their own. Telling which `||` can hide a
commit would take the shell's grammar. The price is a commit that was made
and does not count, as in `git add notes || true; git commit -m x` or in
`git commit -m x || git commit -m x --no-verify`: I-2 takes the weaker
verdict.

**What it changes.** Nothing so far. Distiller's log, up to 30 December, holds
6,365 commands, 166 of them with an `||`. Of the 305 that counted as a commit
none has one, so no verdict can change, and no claim was judged again.

**What closes the exception stays as it was.** `git status || git commit -m x`
in another turn may have made its commit, so it still closes it.

**What was left as decided on 19 December.** A commit that failed still counts
when its command goes on past a `;` or a `|` to a step that succeeds. At most
7 of the 305 have such a line. The user was offered that change as well, and
chose this one.

**How it was decided.** The user asked for the fault to be fixed. Asked then
whether to edit `src/ledger/join.py`, which is frozen, with this rule, its
price and its effect on distiller stated, the user answered "Sí, edítalo".

`join.commits` holds the rule and asks `record.operators`, which is new and
reads the line with the same tokenizer. `tools/daily_use.py misplaced` asks
the same function. SPEC and OPERATING say so, and REQUIREMENTS does not
change. Two tests are new, and two older ones gain cases. The suite gives
734 OK on each of 3.11 to 3.14.

Not checked: an `||` that the log does not hold, on a later line of the
command, as after a here-document's end, or past the length at which the
recorder cuts the first; and a session under the new join, which no release
holds yet.
