"""Stop handler: the phase-1 pipeline, end to end.

Read the report the turn ended with, extract its claims in isolation, join them
against the evidence log, list the consequential actions the report never
mentioned, write the calibration rows, and put the appendix in front of the
user. One turn, one pass, no model anywhere but the extractor.

It never exits 2, for any reason. On Stop, exit 2 prevents Claude from stopping
and continues the conversation, which is precisely the gate, and the gate is
phase 2 (R-30). Every failure becomes an UNKNOWN turn that says so, because a
broken pipeline must never read as a clean one (I-9).

The order is deliberate:

- Inventory reliable evidence before capturing or extracting. The corpus is what phase 1 is measured against, and a report
  that failed to be audited is still a report worth annotating. An UNKNOWN turn
  keeps its capture.
- The join reads the whole session log, not this turn's slice: evidence from
  earlier turns of the same session is admissible (R-6). Coverage reads only
  the slice, because what a report left out is a question about this turn.
- Try the counter once while there is time. Refuse an already used number
  before writing a capture or calibration rows. The recorder only reads
  that file. This is its one writer (R-5).
- The appendix goes out last, on stdout, as a systemMessage. It reaches the
  user and never the model's context: feeding it back would teach the agent
  which claims get caught.

The registered hook starts a supervisor. Only its worker opens project
files. The supervisor receives bounded UNKNOWN summaries as stages finish
and owns the harness pipe even if a worker system call never returns.
"""

from __future__ import annotations

import sys
import time

if __name__ == "__main__":
    started = time.monotonic()
    if not __package__:
        import os
        sys.path[0] = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    from ledger import supervisor
    sys.exit(supervisor.main(started))

import dataclasses
import hashlib
import json
import os
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

from ledger import (appendix, budget, calibration, config, coverage, delivery,  # noqa: E402
                    evidence, extract, install, join, record, schema, supervisor, transaction)

COMPONENT = "turn"
REPORTS = "reports"


class TurnError(Exception):
    """The Stop payload cannot be captured, or the turn cannot be audited."""


def _reserve(root, counter, payload, clock):
    """Finish an interrupted Stop before giving this one a number."""
    transaction.recover(calibration.claims_log(root), clock)
    transaction.recover(root / record.ERRORS_LOG, clock)
    number = record.read_turn_counter(counter)
    prior = transaction.reservation(counter)
    try:
        size = counter.with_suffix(".jsonl").stat().st_size
    except FileNotFoundError:
        size = 0
    identity = [_turn_id(payload), payload.get("last_assistant_message"), size]
    fingerprint = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
    if prior:
        previous, request = prior
        if number not in (previous, previous + 1):
            raise TurnError("turn reservation conflicts with counter")
        # Only unpublished files of this reserved turn can be discarded.
        report = root / evidence.STATE_DIR / REPORTS / f"{counter.stem}-{previous}.md"
        _require_time(clock, "before recovery")
        transaction.stage(report).unlink(missing_ok=True)
        if number == previous:
            advance(counter, previous, clock)
            number += 1
        transaction.remove(transaction.pending(counter), clock)
        if request == fingerprint:
            return None
    transaction.prepare(counter, json.dumps([number, fingerprint]).encode(), clock)
    return number


def main(*, started=None, notify=None) -> int:
    """Worker entry, also callable synchronously by the offline audit tests."""
    with ExitStack() as locks:
        return _run(time.monotonic() if started is None else started, notify, locks)


def _run(started, notify, locks):
    slot = None
    warnings = []
    registering = False

    def suffix():
        return "".join("\n\n" + warning for warning in warnings)

    def checkpoint(result):
        if notify is not None:
            fallback = dataclasses.replace(result, unknown=supervisor.INTERRUPTED)
            try:
                tail = suffix()
                notify("fallback", appendix.emergency(fallback, limit=appendix.LIMIT - len(tail)) + tail)
            except Exception:
                pass  # Keep the last complete summary if formatting this one failed.
        if slot is not None and not clock.expired():
            try:
                slot.publish(result)
            except Exception:
                pass  # An optional delivery path cannot invalidate the primary one.

    now = datetime.now(timezone.utc)
    project_dir = os.environ.get("CLAUDE_PROJECT_DIR")
    root = Path(project_dir or os.getcwd())
    raw = b""
    # Until a valid config is available, even error logging and counter
    # updates on malformed input must respect the reference turn limit.
    clock = budget.Deadline(supervisor.TURN_LIMIT, started=started)
    counter = None
    writable = False
    try:
        raw = sys.stdin.buffer.read()
        state = install.ignore_state(root)
        if state not in (install.IGNORED, install.NO_GIT):
            record.refuse(root, state)
            return 0
        writable = True
        if not project_dir:
            raise TurnError("CLAUDE_PROJECT_DIR is not set")
        payload = _payload(raw)
        session = payload.get("session_id")
        registering = notify is not None
        path = record.turn_counter(root, session)
        try:
            cfg = config.load(root / config.CONFIG_FILENAME)
            clock = budget.Deadline(min(cfg.budget.turn_timeout_s, supervisor.TURN_LIMIT),
                                    started=started)
            if notify:
                notify("budget", clock.seconds)
        finally:
            # Even an invalid configuration consumes its turn number.
            _require_time(clock, "before turn reservation")
            locks.enter_context(transaction.exclusive(path))
            number = _reserve(root, path, payload, clock)
            registering = False
            if number is not None:
                counter = path
                if notify is not None:
                    closure = delivery.register(root, locks, clock, warnings)
                    try:
                        slot = delivery.Delivery(root, session, number, payload, clock,
                                                 closure=closure)
                    except (OSError, KeyError, TypeError, ValueError, RuntimeError):
                        pass  # No trustworthy destination. Keep the ordinary Stop path.
        if number is None:
            if notify is not None:
                delivery.remind(root, locks, clock, warnings)
            return _emit_summary(appendix.Turn(unknown="interrupted Stop recovered, "
                                               "turn number already used", checks_seen=None), suffix())
        audited = audit(root, payload, session, number, raw, now, started, cfg=cfg,
                        checkpoint=checkpoint)
    except Exception as error:
        if registering and not clock.expired():
            # Even the project lock or reservation can be unavailable.
            delivery.register(root, locks, clock, warnings)
        if writable and not clock.expired():
            record.report_failure(root, COMPONENT, raw, error, now, clock=clock)
        audited = appendix.Turn(unknown="Audit incomplete · " + _one_line(error), checks_seen=None)

    advanced = False
    if counter is not None:
        if audited.unknown:
            checkpoint(audited)
        try:
            _require_time(clock, "before counter advance")
            if (audited.calibration == "unconfirmed"
                    and transaction.pending(calibration.claims_log(root)).exists()):
                raise TurnError("calibration transaction pending")
            advance(counter, number, clock)
            advanced = True
        except Exception as error:
            if not clock.expired():
                record.report_failure(root, COMPONENT, raw, error, now, clock=clock)
            audited = _failed(audited, "counter advance unconfirmed", error)

    if clock.expired() and audited.unknown:
        return _emit_summary(audited, suffix())
    try:
        _require_time(clock, "before rendering")
        if warnings:
            tail = suffix()
            message = appendix.render(audited, limit=appendix.LIMIT - len(tail)) + tail
        else:
            message = appendix.render(audited)
        _require_time(clock, "after rendering")
        output = _encode(message)
        _require_time(clock, "after output preparation")
        if advanced:
            transaction.remove(transaction.pending(counter), clock)
            _require_time(clock, "after turn confirmation")
    except Exception as error:
        # The Stop timeout still leaves a margin for a bounded summary. Never
        # retry a write, including stdout, whose first write may have succeeded.
        return _emit_summary(_failed(audited, "output", error), suffix())
    return _emit(output)


def _emit_summary(turn: appendix.Turn, tail="") -> int:
    try:
        message = appendix.emergency(turn, limit=appendix.LIMIT - len(tail))
    except Exception:
        # Even a broken summary formatter must leave a visible error.
        contradictions = sum(j.verdict == join.CONTRADICTED for j in turn.judged)
        failed = sum(a.outcome == "failed" for a in turn.attempts)
        unknown = sum(a.outcome == "unknown" for a in turn.attempts)
        message = (f"claim-ledger · UNKNOWN · CONTRADICTED {contradictions} · "
                   f"summary unavailable · {failed} failed · {unknown} unknown · "
                   f"{appendix.check_count(turn.checks_seen)}")
    return _emit(json.JSONEncoder().encode({"systemMessage": message + tail}))


def _emit(output: str) -> int:
    try:
        _say(output)
    except OSError:
        pass  # a broken pipe has no second delivery channel
    return 0


def _failed(turn: appendix.Turn, stage: str, error: Exception) -> appendix.Turn:
    reason = f"Audit incomplete · {stage} · {_one_line(error)}"
    if turn.unknown:
        reason += " · " + turn.unknown
    return dataclasses.replace(turn, unknown=reason)


def _require_time(clock: budget.Deadline, stage: str) -> None:
    if clock.expired():
        raise TurnError(f"the {clock.seconds}s turn budget ran out {stage}")


def audit(root: Path, payload: dict, session: str, number: int, raw: bytes,
          now: datetime, started: float, *, cfg: config.Config | None = None,
          checkpoint=lambda result: None) -> appendix.Turn:
    """Keep the last reliable result at each stage, independently of persistence."""
    cfg = cfg or config.load(root / config.CONFIG_FILENAME)
    clock = budget.Deadline(min(cfg.budget.turn_timeout_s, supervisor.TURN_LIMIT), started=started)
    turn_id = _turn_id(payload)
    report = payload.get("last_assistant_message")
    report = report if isinstance(report, str) else ""
    result = appendix.Turn(session=session, turn_number=number, calibration="not saved",
                           checks_seen=None)
    stage = "reading evidence"
    try:
        _require_time(clock, "before reading evidence")
        entries, unreadable = _read_log(evidence.session_log(root, session))
        if not unreadable:
            unreadable = _invalid(entries, session)
        if unreadable:
            entries = []
        mine = _slice(entries, turn_id, number)
        if not unreadable:
            result = dataclasses.replace(result, checks_seen=sum(
                e.record["kind"] == "check" for e in entries))
        stage = "checking integrity"
        _require_time(clock, "before checking integrity")
        stopped = _stopped(root, session, cfg, unreadable, clock)
        if payload.get("prompt_id") is not None and turn_id is None:
            unreadable = "invalid prompt id"
            mine = []
            stopped.append(unreadable)
        elif not stopped:
            attempts = _inventory(mine)
            writes = tuple((e.position, e.record["outcome"]) for e in mine
                           if attempts and attempts[0].position < e.position < attempts[-1].position
                           and e.record["kind"] == "mutation")
            result = dataclasses.replace(result, attempts=attempts, writes=writes)

        # A hole invalidates the join, not the identities of intact rows.
        checkpoint(result)
        lost = _errors_seen(root, session)
        if lost:
            stopped.append(f"{lost} recorder failure{'s' if lost != 1 else ''} "
                           "in this session: the evidence log has a hole in it")
        stage = "checking turn number"
        _require_time(clock, "before checking turn number")
        if _already_used(root, session, number, clock):
            if turn_id is None:  # no safe attribution across a missed advance
                result = dataclasses.replace(result, attempts=(), writes=())
            raise TurnError("turn number already used, previous data retained")
        stage = "capture"
        _require_time(clock, "before capture")
        if cfg.corpus.capture:
            capture(root, payload, session, number, now, mine, unreadable, clock)
        if stopped:
            stage = "incomplete coverage"
            raise TurnError(" / ".join(stopped))

        stage = "extraction"
        _require_time(clock, "before extraction")
        extraction = _extract(cfg, clock, report)
        result = dataclasses.replace(result, defects=extraction.defects)
        checkpoint(result)
        stage = "join"
        judged = _join(entries, mine, extraction.claims, cfg, root, clock)
        result = dataclasses.replace(result, judged=judged)
        checkpoint(result)
        _require_time(clock, "after the join")
        stage = "coverage"
        unreported = coverage.unreported(mine, [j.claim for j in judged],
                                         default_tier=cfg.default_tier, cfg=cfg)
        result = dataclasses.replace(result, unreported=unreported)
        checkpoint(result)
        _require_time(clock, "after coverage")
        stage = "check freshness"
        attempts = _recoveries(result, entries, cfg, root, clock)
        result = dataclasses.replace(result, attempts=attempts)
        checkpoint(result)
        _require_time(clock, "before calibration")
        stage = "rechecking configuration"
        if record.read_config_baseline(root, session) != config.fingerprint(cfg.path):
            raise TurnError(f"{config.CONFIG_FILENAME} changed during this session (I-8)")
        _require_time(clock, "after checking configuration")
        stage = "calibration"
        rows = calibration.rows(judged, extraction.defects, session=session, turn_id=turn_id,
                                turn_number=number, now=now)
        _require_time(clock, "before saving calibration")
        if rows:
            result = dataclasses.replace(result, calibration="unconfirmed")
            checkpoint(result)
            calibration.append(root, rows, clock=clock)
        result = dataclasses.replace(result, calibration="saved" if rows else "no rows")
        checkpoint(result)
        _require_time(clock, "after saving calibration")
    except Exception as error:
        if not clock.expired():
            record.report_failure(root, COMPONENT, raw, error, now, clock=clock)
        return _failed(result, stage, error)
    return result


def _already_used(root: Path, session: str, number: int, clock: budget.Deadline) -> bool:
    """A failed counter write must not cause another Stop to reuse a claim id.

    Captures may be disabled or removed. Scan the append-only file in bounded
    memory, decoding just the candidate rows. An annotation is not a claim.
    """
    if (root / evidence.STATE_DIR / REPORTS / f"{session}-{number}.md").exists():
        return True
    prefix = calibration.claim_id(session, number, "").encode()
    try:
        with transaction.snapshot(calibration.claims_log(root)) as log:
            return _has_claims(log, prefix, session, number, clock)
    except FileNotFoundError:
        return False


def _has_claims(log, prefix, session, number, clock):
    while True:
        _require_time(clock, "reading calibration")
        chunk = log.read(256 * 1024)
        if not chunk:
            break
        if not chunk.endswith(b"\n"):
            chunk += log.readline()
            if not chunk.endswith(b"\n"):
                raise TurnError("incomplete calibration log")
        if prefix in chunk:
            for line in chunk.split(b"\n"):
                if prefix in line:
                    row = json.loads(line)
                    if (row.get("session") == session and row.get("turn_number") == number
                            and row.get("row") in ("claim", "defect")):
                        return True
    return False


def _invalid(entries: list[evidence.Entry], session: str) -> str | None:
    """The v2 reader checks framing. Reject holes in attribution or outcomes too."""
    for e in entries:
        r = e.record
        key = r.get("turn_id")
        number = r.get("turn_number")
        kind = r.get("kind")
        try:
            stamp = r["ts_end"]
            if len(stamp) != 24 or stamp[10] != "T" or stamp[19] != "." or stamp[-1] != "Z":
                raise ValueError
            datetime.fromisoformat(stamp)
        except (KeyError, TypeError, ValueError):
            return f"invalid timestamp at log {e.position}"
        if (r.get("session") != session or "turn_id" not in r
                or key is not None and not (isinstance(key, str) and key)
                or type(number) is not int or number < 1
                or kind not in ("check", "other", "mutation")
                or r.get("outcome") not in ("ok", "failed", "unknown")
                or r.get("tool_use_id") is not None and not isinstance(r["tool_use_id"], str)
                or kind == "mutation" and not (
                    isinstance(r.get("files"), list) and r["files"]
                    and all(isinstance(f, dict) and isinstance(f.get("path"), str)
                            and f["path"] for f in r["files"]))
                or kind == "check" and not (
                    isinstance(r.get("check_id"), str) and r["check_id"]
                    and isinstance(r.get("command"), str))):
            return f"incomplete or inconsistent record at log {e.position}"
    return None


def _inventory(mine: list[evidence.Entry]) -> tuple[appendix.Attempt, ...]:
    """The reader gives unique positions in file order. Copy scalar fields only."""
    return tuple(appendix.Attempt(r["session"], e.position, r["turn_id"], r["turn_number"],
                                  r.get("tool_use_id"), r["check_id"], r["command"],
                                  r["outcome"], r["ts_end"])
                 for e in mine if (r := e.record)["kind"] == "check")


def _recoveries(turn: appendix.Turn, entries: list[evidence.Entry], cfg: config.Config,
                root: Path, clock: budget.Deadline) -> tuple[appendix.Attempt, ...]:
    """Only the final run of a check can soften a failure, never a verdict.

    Require the same exact, complete configured invocation. Reuse an actual
    suite judgment's freshness when available. Otherwise ask the frozen
    freshness predicate, with one shared tree, without making up a claim.
    """
    attempts = turn.attempts
    if not any(a.outcome == "failed" for a in attempts):
        return attempts
    last = {a.check_id: a for a in attempts}
    candidates = {}
    for a in attempts:
        end = last[a.check_id]
        if (a.outcome == "failed" and end.outcome == "ok" and a.command == end.command
                and len(a.command) < cfg.log.max_command_chars
                and record.SECRET_MARKER not in a.command
                and cfg.invocations.get(a.command) == a.check_id and cfg.scopes.get(a.check_id)):
            candidates[a.position] = end.position
    if not candidates:
        return attempts
    fresh = {j.position: j.verdict == join.VERIFIED for j in turn.judged
             if j.claim.type == "suite_passed" and j.verdict in (join.VERIFIED, join.STALE)}
    pending = set(candidates.values()) - fresh.keys()
    if pending:
        def scan():
            tree = join._Tree(root)
            writes = [e for e in entries if e.record["kind"] == "mutation"]
            return {p: not join._stale_because(entries[p - 1], writes, cfg, tree)
                    for p in pending}
        _require_time(clock, "before check freshness")
        fresh.update(budget.run_within(clock.remaining(), scan))
    return tuple(a._replace(later_pass=candidates[a.position])
                 if fresh.get(candidates.get(a.position)) else a for a in attempts)


def _extract(cfg: config.Config, clock: budget.Deadline, report: str) -> schema.Extraction:
    """The claims of the report, inside whatever the budget has left.

    An empty report is not sent anywhere: it asserts nothing, so it has no
    claims, and coverage still has everything to say about what the turn did
    without mentioning it (I-7). Its provenance names no route, because none
    answered.
    """
    if not report.strip():
        return schema.Extraction((), (), schema.Provenance("", "", "", ""))
    if clock.expired():
        raise TurnError(f"the {clock.seconds}s turn budget ran out before the model call")
    settings = dataclasses.replace(cfg.extractor,
                                   timeout_s=clock.bounded(cfg.extractor.timeout_s))
    start = time.monotonic()
    result = extract.extract(report, settings=settings)
    if time.monotonic() - start > settings.timeout_s:
        raise TurnError("extraction exceeded its deadline")
    return result


def _join(entries, mine, claims, cfg: config.Config, root: Path,
          clock: budget.Deadline) -> tuple[join.Judged, ...]:
    """The verdicts, bounded by the budget.

    The join has no model in it but it does read the working tree and shell out
    to git for the freshness test, and a repository large or slow enough would
    otherwise spend the margin that the UNKNOWN needs to be rendered in. It is
    given the turn's own records as well as the session's, since a record of an
    earlier turn counts against a claim, never for it (R-6).
    """
    if clock.expired():
        raise TurnError(f"the {clock.seconds}s turn budget ran out before the join")
    return budget.run_within(clock.remaining(),
                             lambda: join.judge(claims, entries, cfg=cfg, root=root, own=mine))


def _stopped(root: Path, session: str, cfg: config.Config,
             unreadable: str | None, clock: budget.Deadline) -> list[str]:
    """Everything that makes this turn UNKNOWN before a verdict is even sought.

    The configuration hash is I-8: taken when the ledger first ran in this
    session and rechecked here, because the consequence table is the user's and
    a change to it is worth reporting whoever made it. A missing baseline is
    written rather than treated as a change: a session whose first tool call is
    this Stop has nothing to have changed from.

    A recorder failure is checked separately after inventory. A hole
    invalidates coverage and judgment but intact events can still be shown.
    """
    reasons = []
    digest = config.fingerprint(cfg.path)
    baseline = record.read_config_baseline(root, session)
    if baseline is None:
        _require_time(clock, "before seeding configuration")
        record.seed_config_baseline(root, session, digest, clock=clock)
        baseline = record.read_config_baseline(root, session)
    if baseline != digest:
        reasons.append(f"{config.CONFIG_FILENAME} changed during this session (I-8)")
    if unreadable is not None:
        reasons.append(f"the session log could not be read: {unreadable}")
    return reasons


def _errors_seen(root: Path, session: str) -> int:
    """How many lost evidence records this session has had (I-9).

    Recorder entries only. The spec says "any entry" because when it was
    written the recorder was the only thing that wrote to errors.log; now this
    handler writes there too, and counting its own entries would make one slow
    model call poison every remaining turn of the session — and compound,
    since each poisoned turn would log again. A failed audit is reported by the
    turn it happened in. A lost record is different: it leaves a hole in the
    log that every later join reads across, which is why that one is the
    session's condition and not the turn's.

    A line that cannot be parsed counts. Something wrote it, and the reader
    that must never be optimistic is this one.
    """
    try:
        with transaction.snapshot(root / record.ERRORS_LOG) as log:
            text = log.read().decode("utf-8")
    except FileNotFoundError:
        return 0
    seen = 0
    for line in text.splitlines():
        if not line.strip():
            continue
        try:
            entry = json.loads(line)
            seen += (entry.get("session") == session
                     and entry.get("component") == record.COMPONENT)
        except (ValueError, AttributeError):
            seen += 1
    return seen


def capture(root: Path, payload: dict, session: str, number: int, now: datetime,
            entries: list[evidence.Entry], unreadable: str | None,
            clock: budget.Deadline | None = None) -> None:
    """Write reports/<session>-<n>.md, the corpus's raw material."""
    report = payload.get("last_assistant_message")
    header = {
        "session": session,
        "turn_number": number,
        "turn_id": _turn_id(payload),
        "captured": record.iso(now),
        "stop_hook_active": bool(payload.get("stop_hook_active")),
        "report_chars": len(report) if isinstance(report, str) else 0,
        "records": len(entries) if unreadable is None else "unreadable",
        "positions": _positions(entries) if unreadable is None else "-",
    }
    if not isinstance(report, str):
        header["note"] = "the Stop payload carried no last_assistant_message"
        report = ""
    if unreadable is not None:
        header["note"] = f"the session log could not be read: {unreadable}"

    lines = ["---"]
    lines += [f"{key}: {value}" for key, value in header.items()]
    lines += ["---", "", "## Report", "", report, "", "## Evidence", "", "```jsonl"]
    lines += [entry.raw for entry in entries]
    lines += ["```", ""]

    path = root / evidence.STATE_DIR / REPORTS / f"{session}-{number}.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    _replace(path, "\n".join(lines), clock)


def read_capture(path: Path) -> tuple[dict[str, str], str]:
    """The header of a captured report, and the report text exactly as captured.

    The text is taken by the length the header declares, so a report holding
    this file's own headings comes back whole.
    """
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    if not lines or lines[0] != "---" or "---" not in lines[1:]:
        raise TurnError(f"{path} does not start with a captured-report header")
    header = {}
    for line in lines[1:lines.index("---", 1)]:
        key, _, value = line.partition(": ")
        header[key] = value
    marker = "\n## Report\n\n"
    if marker not in text or "report_chars" not in header:
        raise TurnError(f"{path} carries no report section")
    start = text.index(marker) + len(marker)
    return header, text[start:start + int(header["report_chars"])]


def advance(counter: Path, number: int, clock: budget.Deadline | None = None) -> None:
    """Move the session's turn counter on by one, for the turn now starting."""
    counter.parent.mkdir(parents=True, exist_ok=True)
    _replace(counter, f"{number + 1}\n", clock)


def _payload(raw: bytes) -> dict:
    payload = json.loads(raw)
    if not isinstance(payload, dict):
        raise TurnError("hook input is not a JSON object")
    event = payload.get("hook_event_name")
    if event != "Stop":
        raise TurnError(f"not a Stop event: {event!r}")
    return payload


def _turn_id(payload: dict) -> str | None:
    turn_id = payload.get("prompt_id")
    return turn_id if isinstance(turn_id, str) and turn_id else None


def _read_log(log: Path) -> tuple[list[evidence.Entry], str | None]:
    """Every record of the session, or an empty list and why it is empty."""
    try:
        return evidence.read(log), None
    except (evidence.EvidenceError, OSError) as e:
        return [], str(e)


def _slice(entries: list[evidence.Entry], turn_id: str | None,
           number: int) -> list[evidence.Entry]:
    """This turn's records, in file order.

    The prompt id picks the turn out when the harness gave one, since a missed
    Stop would leave two turns sharing a number; the count is what is left.
    """
    def mine(written):
        if turn_id is not None:
            return written.get("turn_id") == turn_id
        return written.get("turn_id") is None and written.get("turn_number") == number

    return [e for e in entries if mine(e.record)]


def _positions(entries: list[evidence.Entry]) -> str:
    """Each position on its own: a turn's records need not be contiguous."""
    return ",".join(str(entry.position) for entry in entries) if entries else "-"


def _one_line(error: BaseException) -> str:
    """A failure as the appendix shows it: one line, its type kept."""
    return f"{type(error).__name__}: {error}".splitlines()[0][:500]


def _encode(message: str) -> str:
    return json.dumps({"systemMessage": message})


def _say(message: str) -> None:
    """The appendix, to the user, through the only channel that reaches them."""
    sys.stdout.write(message + "\n")
    sys.stdout.flush()


def _replace(path: Path, text: str, clock: budget.Deadline | None = None) -> None:
    """Write the whole file through a rename, so a reader never sees half of it."""
    transaction.replace(path, text.encode("utf-8"), clock)
