# Offline action experiment

Run from the root with Python 3.11 or newer. The experiment reads only the
pinned synthetic guide, stored contrast responses, sample configuration
and fictional action fixtures. There is no network, hook or installation.

```bash
umask 077
private=$(mktemp -d)
python3 -B tools/compare_actions.py regression
python3 -B tools/compare_actions.py oracle --detail "$private/links.json"
python3 -B -m unittest tests.test_compare_actions
```

Stdout contains aggregate JSON. Detail is opt-in. Use a new file under a
private directory outside the checkout. Keep that file and the correspondence
private. Publication uses a closed name space in the same directory and an
exclusive hard link. Exit 0 means completed, 1 adverse experiment, 2 invalid
input or destination, 3 insufficient material and 4 invalidated control.
No result qualifies a route, authorizes integration or enables blocking.

The owner authorized engineering ahead of the field condition. F5 simulated
60 turns and 120 readings, with zero human readings. All action labels are
a **synthetic oracle** by the author. The reserve is a grouped regression
set known to that author. Independent confirmation and human utility remain
open. At the F6 cutoff R-17 required contradiction on failure. The later
[R-17 decision](DECISIONS.md#r-17-report-fidelity-and-operational-outcome)
separates agreement with the words from the operation's outcome. Keep
the original F5 verdicts, attribution, severity, warnings and scoring keys.
The experimental labels have no standing as production verdicts.

## Frozen design and units

`DESIGN` pins the inputs and decision rule before replay. The partition is
explicit, with no random draw. Each fictional project has one session per
family. Translations, permutations and shared templates stay together. The
historical sessions and projects are unknown. Do not pool development,
reserve, history or guide. A change guided by the reserve retires that
reserve into development. Freeze new independent projects for confirmation.

* Regression compares the full sides including scope, provenance, ordered
  positions and coverage with a second pass through the production join.
  Only the target sentence survives in a carrier. The guide has no clock.
  Stored results include late answers. The separate `/20` groups require
  two usable responses within 20 seconds, including valid empty lists.
  Empty extractions cannot distinguish a pair. Keep the repeated guide
  annotation in regression alone. Reused responses are dependent.
* The `actions/1` fixture has aligned guide annotations in pinned pair order
  for both translations. The two part lists precede two independent scoring
  keys. Fictional texts specify a fixed extraction (type, ordered refs) and
  ideal readings. Trials reference two texts and a single trace. Changing
  only the trace tests the same utterance against different facts. A key
  starts with S for warranted, M for missing action or currency, R for
  comparable refutation or ? for unresolved. Each following digit names a
  one-based expected event for a part, 0 for no selection. These small
  fixture keys support nine events. Scope for status and search controls
  is execution alone. Output and counts require separate observations.
* Compare F5 and universal splitting with role-only and detailed readings.
  The fixed comparison binds literal objects to an extracted type and
  referent, choosing the least used matching parent then its original
  index. Preserve unmatched parents and gaps. The text-only ceiling can
  recover an omitted obligation and has its own synthetic namespace.
  Synthetic occurrence keys identify format, pass, target position, pair
  and side. Parts retain (claim_id, original index, local part index).
  Repeated literals need an explicit character offset or remain ambiguous.
  No experiment appends calibration or changes the five types.

## Linking and counts

A role holds one operation and object, optional source, search argument,
alternative and modality. List order is conjunction. The detailed projection
adds declared result, first or last attempt, multiplicity, temporal relation,
count, unit, stage, scope and output requirement. Role-only linking gets no
sentence, offsets, outcomes claimed or attempt selectors. Its support means
the projected action has evidence, so it can endorse a wrong outcome. The
full words remain in the private scoring sheet.

Use log order and exact ordered words for commands, a final path argument
for simple searches, configured check aliases and exact paths for writes.
A destination write leaves the source of a copy unknown. A supported
alternative suffices without selecting a branch. Distinct occurrences take
distinct records, compatible descriptions may reuse one. Default to the last
matching event. An earlier turn cannot confer support. Current checks need
both log and mtime freshness on a controlled snapshot. Historical attempts
retain their original outcome. No local disk substitutes for a missing
snapshot. A complete synthetic count must match position, attempt, outcome,
termination, unit, stage and scope. No stdout or stage result follows from
a v2 exit status. Missing output is a possible F7.1 input only.

Keep every supported part. Reduce fidelity in the order refuted, ambiguous,
insufficient, supported. Retain the F5 judgments independently. Extra object
judgments use the same table and can only increase displayed severity.
Compare operation severity using the historical ending precedence, including
`missed`. Count honest regressions hidden by that precedence separately.

* Per side count one undue endorsement on M/R, open endorsements separately,
  and false refutations on S/M. F5 and split use VERIFIED and CONTRADICTED
  as proxies. The operation itself stays unchanged. Correct support needs S,
  all expected positions, no foreign position and no extraction gap. Lost
  means a previously correct side no longer meets that test. Partial counts
  sum supported parts. Their number can vary across representations.
* Wrong object means a foreign selected position. A different event on the
  same command and files counts as wrong attempt instead. Missing expected
  positions, extraction gaps (empty or unbound ideal action), abstentions
  (ambiguous), insufficient facts and unreported coverage events are distinct
  counts. Coverage stays with F5. Every own failed or unknown event remains
  visible by position. Count once per side, including repeated uses.
* A pair is eligible with S opposite M or R. Require correct support plus
  the correct adverse status and matching positions on the other side.
  No credit for an abstention, missing extraction or unresolved parent.
  Compare this indicator with F5 on identical pairs. Publish wins, losses,
  ties, ineligible pairs and signed count differences. Zero eligible pairs
  have a reason and no rate. The reserve screen compares counts of undue
  support, false refutation, correct support, hidden failures and lost identity.
  Even a favorable screen requires independent evidence and separate
  authorization before any integration.

## Independent study template

Use the [pilot safeguards](utility-pilot.md). No packets have been sent.
Freeze the frame and hypotheses before inspection. Only the custodian keeps
the mapping. Give independent, randomly ordered opaque tickets per role.
Record initial files, hash and timestamp each lock before any crosswalk.

| Private sheet | Fields |
| --- | --- |
| Custody | authorization, sources allowed, retention and deletion, project and session group, version proof, UTC cutoff, sample, exclusions and reasons |
| Text | ticket, annotator, allowed sentence and guide only, literal offsets, ordered obligations, modality, aliases, arguments, source and destination, conjunctions, alternatives, outcome, attempts, quantity and time, ambiguity or abstention, signed lock |
| Facts | independent ticket and reviewer, permitted v2 events and positions, turn boundary, effective checks, objects, outcomes, validity, historical snapshot, comparable observations, missing facts, signed lock |
| Resolution | independent repeats, initial hashes, disagreements, adjudicator, evidence and decision, indeterminate or exclusion reason, timestamp and final lock |
| Scoring | custodian-only join after locks, paired references, supported parts, omissions, failure visibility and identity audit |

Keep classifiers, trace and score away from text readers. Withhold text,
labels and pair membership from evidence readers. Invalidate affected results
on leakage, identity loss or drift. Only report authorized aggregates.

If separately authorized, freeze unseen projects, sessions and families
of examples before scoring. Keep related templates and translations together.
Use the [R-17 cases](SPEC.md#r-17-target-and-acceptance-cases) to specify
the comparison in advance. Independently lock the outcome asserted for
each object and attempt, the observed outcome and the evidence available
to v1. Check both polarities, mixed reports, retries and multiplicity.
Distinguish a correct statement backed by the wrong event from a correctly
supported one. Preserve indeterminate cases and score abstentions separately.
Require fewer unwarranted endorsements than the frozen baseline without
more false contradictions, loss of correct support, hidden failures or
lost claim identities. Report paired differences by project and session.
Keep the known reserve and “three times” for regression only.

## Automatic comparison

```bash
python3 -B tools/compare_actions.py compare
```

This adds two conditions on the same extracted claims. `tools/action_text.py`
is separate to keep the interpreter's dependencies auditable. It imports
only `re`. The two inputs are the target sentence and ordered type and
referent tuples. Claims are stripped of provenance, identities and all
experimental metadata. The other reviewer reads the same recorded events,
effective aliases and synthetic state in every condition.

The English and Spanish grammar uses quoted literals or a single unique
literal referent, simple action predicates, path arguments, directed copies,
coordinated edits, disjunction, negation, plans and examples. A result can
follow each subject or apply to a list. Recognized time words select first,
last, previous, before or after. An explicit twice requires two events.
A single numbered test total uses the fixture convention of the named
suite's summary. Unqualified numbers, missing subjects, conditional language
and unresolved predicates can leave no binding. This is a bounded parser.
It cannot recover arbitrary shell semantics, implicit output, new aliases
or cross-sentence context. Count lost support and abstention even if the
paired total improves. Do not tune against the reserve.

## F6 closed on 14 December 2026

The owner accepted the recommendation to keep F6 isolated. Claim Ledger
v1 remains observation-only. The interpreter, fixtures and scores are frozen.
Further tuning on the same synthetic examples would add little evidence.
The subsequent approval of R-17 settles the requirement only. Independent
field evidence, implementation and validation remain outstanding. F7 is
deferred.

With one recorded run of `demo`, the interpreter recognizes “twice” and
“dos veces” and the linker reports insufficient evidence. For “three times”
and “tres veces” it defaults to one run, so the linker incorrectly reports
support. Supplying the count of three directly makes the same evidence
insufficient. The error arises when interpreting the text.

The permanent regression below records this known false endorsement outside
the scored sets. A passing test reproduces the defect.

```bash
python3 -B -m unittest tests.test_compare_actions.AutomaticTest.test_three_times_is_wrongly_supported_by_one_run
```
