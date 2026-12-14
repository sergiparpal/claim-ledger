# Does showing the appendix help a reviewer decide?

This is a protocol and a synthetic rehearsal. Human utility is still
unmeasured. The question is whether adding the appendix improves the
choice to approve, repeat a check or ask for clarification at an acceptable
reading cost. Extractor agreement, alert volume and the share of verified
claims cannot answer it. The observer remains nonblocking.

## Preregister before inspecting potential cases

Copy this sheet into authorized private storage. Fill every applicable
blank, date and freeze it. Record amendments separately and explain
which comparisons they invalidate. Stop the affected work if authorization,
confidentiality or blinding fails.

| Field | Record before sampling |
| --- | --- |
| Study and owners | Study code ___, date and UTC window [___, ___), cutoff ___, decision owner ___, authorized projects (at least two new ones) ___ |
| Permissions per project | Owner approval and purpose ___, permission for captures, original calls and results, evidence, transcripts, appendix and timing ___, exclusions ___ |
| Data handling | Authorized people per role ___, consent ___, redaction and review ___, encrypted location and key custodian ___, retention by material ___, withdrawal, deletion date, backups and deletion check ___ |
| Provenance | Preparation revision and local diff hash ___, interpreter ___, actual producing plugin version, loaded path and content hash ___, host and band versions ___, route, prompt, schema, guide and configuration hashes ___ |
| Frame | Eligible turn definition ___, inventories and hashes ___, sampling projects in sorted code order ___, exact risk path categories and check identifiers ___, unavailable evidence rule ___ |
| Design | Observed or reconstructed ___, seed ___, quotas ___, controls ___, two reader codes in order ___, roles, access, common instructions, timekeeping and breaks ___ |
| Assessment | Decision rubric and project acceptance policy ___, alert and failure criteria ___, double review fraction and seed ___, resolution owner ___, handling of missing data and comparisons ___ |
| Later confirmation | Minimum useful change in paired correct decisions ___, maximum extra reading time ___, allowable false alarm increase ___, precision required ___, independent projects and sample size method ___ |

The custodian must verify what actually ran from installation records,
loaded plugin files, session start and hook metadata at the cutoff. Check
for upgrades mid-session. A development commit alone cannot identify
the producer. Exclude unknown versions and keep other versions in separate
studies. Do not mix observed and regenerated appendices. The observed
arm needs the exact text shown in an authorized transcript, including
clipping and technical warnings. Log delivery gaps separately.

For a separate replay, retain the original report, validated extraction
with positions, referents and defects, versioned configuration, evidence
prefix in file order, turn boundaries and attempts, then-current file
state for freshness, error and persistence state, rendering limits, code
and environment. A capture's evidence slice and v1 calibration rows alone
cannot reconstruct all of this. Record missing inputs. Never replace a
missing observed appendix with a replay.

Keep originals, case maps, reviewer links, adjudication records, packets
and individual times outside repositories. Grant only the role-specific
view. Use unrelated random codes for projects, cases, reviews and each
adjudication round. Keep the crosswalk separately. Suppress identifying
aggregates before release. At expiry verify deletion of originals, extracts,
maps, temporary copies and backups under the agreed terms. Do not transfer
data or contact people under this rehearsal.

## Verify the frame

1. On authorized copies only, reconcile the original main-thread tool
   calls, results and v2 session records manually in **each** project.
   Match session, prompt id or the null-id turn number, tool use id, log
   position, command or path, check identity, time and outcome. Check
   writes and checks, success, failure and unknown wherever present.
   Include repeated attempts, failures followed by success and writes
   between attempts. Distinguish cancellation, refusal, background work,
   inherited history, subagents and uncovered tools from lost events.
   Record the number of comparable sessions and calls by kind, missing
   results, unexplained gaps and sessions never checked. If there are no
   comparable events, capture quality remains unknown.
2. As an aid only, point the following command at explicit authorized
   copies. Its output can contain private text. Use a fresh private file.

   ```bash
   umask 077
   python3 -B tools/daily_use.py recording --root "$COPY" \
     --transcripts "$TRANSCRIPTS" > "$PRIVATE/recording" 2>&1
   ```

   It compares tool ids for covered tools, includes subagent transcripts
   and looks for carried calls, calls that ran without a record and stray
   records. The default intersection can be empty. Missing transcripts can
   go unchecked. Errors without records need review. Exit zero establishes
   neither coverage of the frame nor the accuracy of fields and outcomes.
3. Inventory all stops and interruptions in the window independently of
   claim rows. Take one distinct completed main-thread response per turn
   with an authorized, readable original and the corresponding observed
   appendix of the chosen version. Reconcile resumed sessions, repeated
   Stops and duplicates before assigning stable globally unique codes.
   Exclude ambiguous pairs, inaccessible or unsafe material, disabled
   captures without originals, missing variants and out-of-scope turns.
   Record counts, reasons and selection bias per project. A turn with no
   claims, no warning or an UNKNOWN appendix remains eligible. Preserve
   cases with incomplete adjudication traces and flag their limitations.
4. Before seeing any verdicts or alerts freeze the frame, risk flags and
   hashes. Use a separate source reviewer. Risk is a failed check in the
   original results **or** a write in a preregistered sensitive category.
   One observed positive suffices. With no positive and a missing source,
   risk stays unknown. Such turns join the random pool only. Recompute
   selection with verdict and alert columns removed and flipped. Require
   identical ordered codes. Record uncovered or disputed facts separately.

## Select and allocate

The rehearsal uses Python 3.12.3, seed 20261214 and the functions in
`tools/utility_pilot.py`. Use the frozen seed for each named stream
`Random(f"{seed}/{purpose}")`. Sort by stable private codes. Preserve
the input order of the two readers. Freeze those choices before the draw.

- Divide 30 equally across the sorted projects, giving one extra to the
  first remainder projects. With two projects this gives 15 per project.
  Draw without replacement using `sample` on all eligible codes in each
  project with stream `random/PROJECT`. Keep that draw unchanged. Draw
  another 30 by the same quotas from remaining risk-positive turns with
  stream `risk/PROJECT`. No substitutions, repeats or redraws. With a
  shortfall report eligible, drawn, missing and affected strata, preserve
  the first draw privately and stop the incomplete design. A new window
  or allocation requires a new preregistration.
- After selection count no-alert turns and technical UNKNOWN separately.
  If either is absent, sample one additional case for that category from
  remaining eligible codes, in that order, with stream `control/CATEGORY`.
  Document shortages. Label these controls, keep them out of both main
  samples and issue them in a separate block. Do not infer prevalence by
  pooling strata or averaging project quotas as population weights.
- A is the original report alone. B adds only its own appendix. Hold
  policy, wording, layout, ancillary information and access fixed.
  Comparing an older presentation requires a separately approved and
  predefined third arm or later round. Each of the two readers sees
  each turn once, in opposite arms. No discussion or sharing queues.
  The visible appendix cannot be concealed from its reader.
- Use `assign` to shuffle within project and stratum, alternate who
  receives A, reverse project order in risk, and interleave independently
  shuffled project and stratum queues within each arm. Alternate arms
  with opposite starts. Check counts for each reader, arm, project,
  stratum and order half. In the rehearsal each reader sees 30 of each
  arm, 7 or 8 per cell and arm, 3 or 4 in each half. Record any imbalances.
- The coordinator privately generates fresh opaque tickets and retains
  their mapping to the frozen slots. Deliver one item at a time in each
  reader's queue. Strip filenames, document properties, diffs, source
  keys, paths to sibling files, other arms, traces and study labels.
  Screen body text and cross-case references for leaks. If redaction
  would change meaning, exclude before freezing. Use a separate blind
  queue with new unrelated tickets and shuffled order for each reference
  round. The helper assumes already screened bodies. It cannot certify
  redaction, prevent reader recognition or prove delivery.

## Decision and adjudication sheet

Readers record a single choice and elapsed seconds from opening to locking
the choice, with the same pause rule in both arms. Log interruptions,
abandonment and possible prior familiarity. Reject nonpositive or nonfinite
times, foreign assignments, duplicates and cross-arm exposure. Preserve
missing readings as missing. Investigate contamination and invalidate the
affected comparison before reuse.

Use distinct roles. Keep timestamped initial records immutable. The
coordinator alone links the sheets below.

| Private sheet | Fields to complete per turn |
| --- | --- |
| Source and sampling | Source code ___, project ___, session and turn link ___, version proof ___, eligibility or exclusion ___, risk facts, evidence gaps and stratum ___ |
| Reader | Single-use ticket ___, choice ___, elapsed seconds ___, interruption or missing reason ___, rationale ___ |
| Text only | Blind ticket ___, verbatim assertion ___, kind ___, object, scope, polarity and attempts claimed ___, ambiguity ___ |
| Evidence only | Blind ticket ___, expected and actual events ___, positions, scope and outcomes ___, intervening changes ___, trace complete ___, gaps ___ |
| Reference | New ticket ___, frozen policy ___, claim true, false or indeterminate ___, correct action or unadjudicable ___, evidence and reason ___, dispute ___, signed and locked at ___ |
| Second review | Independent text and evidence labels ___, independent decision and reason ___, unresolved facts ___, blind resolution and rationale ___, final status ___ |
| Display audit after lock | Failure visible in A and B ___, false warning ___, true claim with unsupported endorsement ___, endorsement of false claim ___, no alert ___, UNKNOWN ___, omitted or clipped detail ___ |
| Coordinator only | Allocation, order, arm, reader and ticket link ___, timing validity ___, disagreements, repeat draw, exclusions and resolution links ___ |

Annotate the text first using the guide without seeing the log. Examine
original outcomes separately, without the appendix or reader decisions.
An independent adjudicator then uses both records and the frozen project
policy. Lock the reference before revealing either reading, arm, system
verdict or comparison. Use this decision order.

1. If material evidence is unavailable and the correct action cannot be
   established, mark unadjudicable with the reason. This is a missing
   reference, distinct from a reader choosing clarification.
2. Ask for clarification if object, scope or acceptance intent remains
   ambiguous even with complete records and determines which check applies.
3. Repeat a known required check if missing, failed, stale, incomplete or
   run against the wrong scope. An observed unknown outcome can justify
   repeating. A lost trace alone does not establish such an outcome.
4. Approve if all material requirements are supported and no action remains.

For example, a fictional green parser test followed by an edit in its
scope requires a repeat. An unspecified target among two release trees
requires clarification. A current passing result on the named tree can
justify approval. A lost session log with no independent result may make
the reference impossible. A truthful statement about a failed run differs
from a successful check. A true statement may still have been endorsed
by the wrong record. Record these facts separately from label severity.

**R-17 and the human reference, 14 December 2026.** Freeze the rubric
before sampling. Use [the approved distinction](SPEC.md#r-17-target-and-acceptance-cases)
for adjudication and keep the original v1 display in B. For each assertion
lock the stated outcome, object and attempt separately from the observed
facts. The report can truthfully state “X failed” and the correct action
can still be to repeat X. An accurate warning about that failure and an
unfounded `CONTRADICTED` on the same sentence can coexist. Conversely,
“X failed” backed by X's success can be a false endorsement. A missing
trace alone establishes neither error. Resolve mixed accounts per operation
before deciding the single action for the turn. Audit visibility, backing
and false alarms only after reference lock, using the existing turn counts.
Never infer the human reference from a v1 verdict or replace it with F6
scores. This clarification supplies no observations.

For the [six related decisions](SPEC.md#six-decisions-for-the-observer),
record which verdict rules the producer used wherever established.
Keep unknown provenance explicit. During the display audit check whether
the reader could actually reach the cited detail, including without a
band if that was the observed setup. Include ordinary commands, failed
writes and unknown outcomes in the visibility review. A stale warning
does not establish that a failed write changed a file. Count repeated
references to the same event once. Keep the existing arms, turn-level
denominators and frozen observations. No gate is being tested.

The coordinator marks every text or evidence dispute, disagreement between
readers or disagreement with the initial known reference. A missing choice
alone is a gap. Draw 20% of the remaining sorted codes uniformly without
replacement with stream `repeat`, rounding up once over the batch. Give
all selected cases a second independent blind review without the first
labels, reader responses, trigger or treatment. Resolve conflicting labels
and flagged disputes blind, preserving both versions. Record indeterminate
with a reason if unresolved. Never convert adjudication into extra readings.
A separate auditor compares the locked facts with the two displays.

## Analysis and rehearsal

Run `python3 -B tools/utility_pilot.py` and
`python3 -B -m unittest tests.test_utility_pilot`. These use fictional
data only. Allocation and summaries repeat. Ticket entropy and blind
queue order are private and deliberately fresh. The helper is an in-memory
rehearsal, with no field ingestion or distribution.

For every project and stratum, report planned turns per arm, valid readings,
missing readings, scored decisions, correct counts, exclusions and minutes
over all valid readings. Score correctness only against a resolved action.
The paired analysis requires two valid readings and a resolved reference.
Count improvements (only B correct), regressions (only A correct) and
ties (both correct or both incorrect). Keep an explicit excluded count.

Count each system defect at most once per turn and category, regardless
of readers, affected claims or repeated warnings. Use all adjudicable turns
in that cell as the display denominator, even if a reading is missing.
Count a false alarm when an actionable appendix warning lacks factual
basis, distinct from an unnecessary repeat by a reader. Report affected
turns times 100 divided by that denominator, including no-alert turns.
Only B has appendix warnings and endorsements. Record unsupported backing
of a true claim separately from a false assertion. Count a material failure
absent from each arm's visible information as invisible there. Take the
union for distinct affected turns. Keep initial missing facts, visible
failures, disagreements and unadjudicable cases separate. A zero denominator
gives null with a reason. No block positives means blocking precision is
unestimated. Do not derive calibration rates or confidence estimates under R-36.

The rehearsal has 60 turns, 120 scripted readings and four unadjudicable
turns. In each 15-turn cell A gets 9 of 14 scored decisions correct in
16.5 total minutes and B gets 11 in 19.5. Three pairs improve, one worsens,
ten tie and one is excluded. The four cells each contain one no-alert case
and one UNKNOWN. The 60 initial references, 28 mandatory and seven sampled
second reviews, and four resolutions are separate work. In a smaller
three-turn check A makes three wrong choices, B makes two correct choices
and one reading is missing. At 30 seconds each that is 1.5 and 1 minute,
two improving pairs and one excluded. One false warning in three adjudicable
turns gives 100/3 per 100, even with just two pairs.

## Interpret only after human review

Missing important events warrant studying F7.1. With sufficient events
and wrong interpretation, investigate F6. When the facts were interpreted
correctly but hidden or misunderstood, study presentation. Sparse events,
unadjudicable cases or gains confined to risk cannot support generalization.
With no useful benefit, reconsider the reading and operating cost. For
confirmation use observed incidence, discordant pairs, missingness and
session, project and reader dependence to size a new independent study
against the agreed benefit, time and alarm limits. Two readers can have
idiosyncratic effects. The pilot cannot authorize blocking. Simulation
alone leaves human utility unestimated.
