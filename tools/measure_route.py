#!/usr/bin/env python3
"""Measure the extraction route: how long it takes, and whether it answers alike.

    python3 tools/measure_route.py run [--root PROJECT] [--config ROUTE.toml] [--passes N]
                                       [--prompt PROMPT.md] [--deadline S]
                                       [--same-reports RUN.jsonl] [--corpus CORPUS.jsonl]
                                       OUT.jsonl
    python3 tools/measure_route.py watch --probe REPORT [--root PROJECT] [--config ROUTE.toml]
                                         [--prompt PROMPT.md] [--every S] [--slow X]
                                         [--hours H] OUTDIR
    python3 tools/measure_route.py summary [--root PROJECT] RUN.jsonl [RUN.jsonl ...]
    python3 tools/measure_route.py fixture [--root PROJECT] [--config ROUTE.toml]
                                           [--prompt PROMPT.md] [--runs N]
    python3 tools/measure_route.py contrast [--root PROJECT] [--config ROUTE.toml]
                                            [--prompt PROMPT.md] [--deadline S] [--passes N]
                                            [--pairs PAIRS.json] [--lang LANG]
                                            [--carriers N --corpus CORPUS.jsonl]
                                            [--between-turns] OUT.jsonl

`run` sends the request the Stop hook sends, built by the same code from
PROJECT/claim-ledger.toml, for every report PROJECT has captured under
`max_report_chars`: each one --passes times (default 2), every pass in its own
shuffled order, with the fixed report of docs/provider-measurements.md every
tenth call. One call at a time, a second apart, as turns come. The deadline is
a wall clock of --deadline seconds (default 150) rather than the route's own,
because a call abandoned at the deadline says nothing about how long it would
have taken; the client's single retry stays, as in the hook. --same-reports
takes the reports of an earlier run instead of what PROJECT holds now, so that
two runs compare report for report and, with the same --seed, call for call.
The default seed is the one the runs of 17 October 2026 used. --corpus asks
only about the reports a corpus annotates, and keeps each answer for
tools/measure_recall.py to score; SPEC § Corpus capture runs each candidate
over it three times, with --passes 3.

The route measured is the [extractor] table of PROJECT/claim-ledger.toml, or
of --config, a copy of that file with another route in it, so that a
candidate is measured without touching the file the project's turns read.
--prompt does the same for the prompt: a candidate file, with a version line
of its own, is measured while the hook goes on sending the one it has.
Every row of a run names the route that answered it, the prompt's version
and hash among it.

`watch` sends one --probe report every --every seconds (default 300) and starts
`run` when the route turns slow: two probes in a row at --slow times (default
2) what the fast run of 17 October 2026 predicts for their answer, or one past
the route's own deadline. A new deadline entry in PROJECT's errors.log brings
the next probe forward. It stops after the run, or after --hours (default 24)
without one, writing probes.jsonl and run.jsonl into OUTDIR.

`summary` prints what docs/provider-measurements.md reports for a run: the
tail, the share inside each deadline, the time per output token, where the
time went, and how far the answers agree, within a run and across runs. With
--root it also times the reports whose turns passed the deadline in the hook.

`fixture` asks about the fixed report --runs times (default 3) and prints each
answer beside the one recorded on 23 September 2026.

`contrast` asks the route to type the contrast set's sentences, each side of
each pair in tests/fixtures/contrast/pairs.json as a report of its own, in
English and in Spanish: every distinct sentence once a pass, --passes times
(default 3, as SPEC § Corpus capture runs a candidate), every pass in its own
shuffled order, one call at a time, with no fixed report among them. Its rows
keep each claim whole, and `tools/contrast.py --run OUT.jsonl` judges them
against the pairs' traces. OUT.jsonl must not exist yet. --lang asks in one
language only.

With --carriers N, `contrast` asks about the same sentences inside longer
reports, as the route meets a sentence in daily use: N reports PROJECT captured
and --corpus annotates, one drawn by --seed from each part of them by length,
among those of ten sentences or more. A carrier takes every sentence as a
paragraph of its own at one place, so that the two sides of a pair differ in
nothing else, and each pass asks about every sentence in every carrier. A row
keeps the claims the route took from that sentence and, of the rest of the
report, how many claims it gave and none of its text. --between-turns makes
each call only while PROJECT has no turn under way, since the route shares its
key and its endpoint with PROJECT's Stop hook.

`run` and `watch` also count, for each answer, the checkable claims whose
referents the join could match at all, judged against PROJECT's configuration
(`usable`): a path relative to the project, a command whose first word runs, a
suite the configuration declares. Recall, matched by sentence and type, cannot
see a claim that names nothing a log could hold, which stays UNSUPPORTED
whatever the log says; `summary` reports the share (SPEC § Corpus capture).

Each call is timed in stages, DNS, TCP, TLS, first byte and whole body, by a
POST made as urllib makes it, since urllib times none of them. The key comes
from the variable `[extractor] key_env` names, as for the hook; see
docs/OPERATING.md for where it lives.

Nothing kept or printed names a claim of a captured report unless --corpus
asks for it, since an annotator who has seen the extractor's list confirms it.
A run keeps timings, sizes, a digest of each answer, and counts; with --corpus
it also keeps each answer as sentence numbers and types, and still no span.
The corpus has been annotated by a model since 23 October 2026, and the few
reports a person annotates by hand, the anchor, are annotated before such a
run. `fixture` prints claims, and `contrast` keeps them, because their reports
are test fixtures, not part of the corpus.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import http.client
import json
import os
import random
import re
import secrets
import shutil
import socket
import ssl
import statistics
import sys
import time
from collections import Counter, defaultdict
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "src"), str(REPO / "tools"), str(REPO)]

import annotate  # noqa: E402
import contrast  # noqa: E402
import measurement  # noqa: E402
from ledger import budget, config, evidence, extract, join, schema, sentences, turn  # noqa: E402
from tests.test_extract import CAPTURED_REPORT  # noqa: E402  the fixed report

FIXED = "fixed-442"
RECORDING = REPO / "tests" / "fixtures" / "extractor" / "openrouter-deepseek-v4.1-flash.json"
SEED = 20261017
FIXED_EVERY = 10
PAUSE_S = 1.0
# The fast run of 17 October 2026 (docs/provider-measurements.md): an answer of
# n output tokens took about FAST_S + FAST_PER_TOKEN_S * n seconds.
FAST_S, FAST_PER_TOKEN_S = 0.65, 0.0047
LIMITS = (12, 15, 20, 25, 30, 45, 60, 90)
CHECKABLE = ("command_run", "file_changed", "suite_passed")
BUILTINS = frozenset({"cd", "export", "source", ".", "set", "unset", "exec", "eval", "test", "["})
ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*=\S*")    # VAR=value before the command
EXTENSION = re.compile(r"\.[A-Za-z0-9]{1,8}$")

#: What `call` hands its POST, and what it gets back: status, body, stages.
Post = Callable[[extract.Request, float], tuple[int, bytes, dict]]


def staged_post(request: extract.Request, timeout_s: float) -> tuple[int, bytes, dict]:
    """The POST extract.https_transport makes, with each stage of it timed."""
    key = os.environ.get(request.key_env)
    if not key:
        raise extract.ExtractError(f"{request.key_env} is not set")
    url = urlsplit(request.url)
    host, port = url.hostname, url.port or 443
    headers = {"content-type": "application/json", "anthropic-version": extract.API_VERSION,
               "Connection": "close",
               "User-Agent": f"Python-urllib/{sys.version_info[0]}.{sys.version_info[1]}"}
    headers["x-api-key" if request.auth == "x-api-key" else "authorization"] = (
        key if request.auth == "x-api-key" else f"Bearer {key}")
    stages = {}
    try:
        mark = time.monotonic()
        address = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)[0][4][:2]
        stages["dns"], mark = time.monotonic() - mark, time.monotonic()
        raw = socket.create_connection(address, timeout=timeout_s)
        stages["tcp"], mark = time.monotonic() - mark, time.monotonic()
        context = ssl.create_default_context()
        context.set_alpn_protocols(["http/1.1"])
        connection = http.client.HTTPSConnection(host, port, timeout=timeout_s)
        connection.sock = context.wrap_socket(raw, server_hostname=host)
        stages["tls"], mark = time.monotonic() - mark, time.monotonic()
        connection.request("POST", url.path, body=json.dumps(request.body).encode("utf-8"),
                           headers=headers)
        reply = connection.getresponse()
        stages["first_byte"] = time.monotonic() - mark
        body = reply.read()
        stages["api"] = time.monotonic() - mark
        connection.close()
    except (OSError, http.client.HTTPException) as e:
        raise extract.ExtractError(f"the model call did not complete: {e}") from e
    return reply.status, body, {stage: round(seconds, 3) for stage, seconds in stages.items()}


def call(text: str, *, settings, prompt: extract.Prompt, deadline: float,
         post: Post = staged_post, cfg: config.Config | None = None,
         root: Path = Path("."), commands: frozenset[str] = frozenset(),
         keep_answer: bool = False, keep_claims: bool = False,
         context="plain", slot=None, clock=time.monotonic) -> dict:
    """One extraction, made as the hook makes it but under `deadline`, and what it cost.

    The row holds no span: a digest of the answer stands in for it, so that two
    answers can be compared without anyone reading either. The digest covers the
    answer as the ledger reads it, its claims and its defects, so two answers
    that differ only in the type a dropped span was given count as one. Given
    the project's configuration, the row also counts the checkable claims the
    join could match (`usable`), by type, and names none of them. With
    keep_answer it holds the answer too, as the number and type of each claim's
    sentence beside how many sentences the report was cut into, which is what
    recall is scored from. keep_claims, for a report that is a test fixture and
    nothing else, holds each claim whole, its span, type and referents, and each
    defect with its reason.
    """
    # A worker may outlive its budget. Replace immutable snapshots in sequence
    # order so a late worker cannot append to the row or supply a retry's answer.
    attempts = []
    replica = secrets.token_hex(32)

    def transport(request: extract.Request, timeout_s: float) -> extract.Response:
        index = len(attempts)
        attempt = dict(attempt=index + 1, id=measurement.digest([replica, index + 1]),
                       wire=measurement.wire_digest(request), budget_s=timeout_s)
        attempts.append((dict(attempt, result="abandoned"), None))
        mark = clock()
        try:
            status, body, stages = post(request, timeout_s)
        except extract.ExtractError:
            attempts[index] = (dict(attempt, result="error", wall=clock() - mark), None)
            raise
        response = extract.Response(status, body)
        trace = dict(attempt, result="response", wall=clock() - mark, status=status,
                     response=hashlib.sha256(body).hexdigest(), stages=stages)
        attempts[index] = (trace, (response, request.prefilled))
        return response

    row: dict = {"chars": len(text), "started": _now(), **(slot or {})}
    started = clock()
    result = None
    try:
        result = extract.extract(text, prompt=prompt, transport=transport,
                                 settings=dataclasses.replace(settings, timeout_s=deadline))
        row["outcome"] = "usable"
    except extract.ExtractError as e:
        row["outcome"] = "over_deadline" if isinstance(e.__cause__, budget.Overrun) else "failed"
        row["error"] = "transport_or_envelope"
    except schema.SchemaError:
        row.update(outcome="unusable", error="invalid_extraction")
    row["wall"] = clock() - started
    snapshot = attempts.copy()
    row["attempts"] = len(snapshot)
    row["trace"] = [trace for trace, _ in snapshot]
    selected = snapshot[-1][1] if snapshot else None
    if row["outcome"] == "over_deadline":
        selected = None
        if snapshot:
            last = row["trace"][-1]
            row["trace"][-1] = {k: last[k] for k in ("attempt", "id", "wire", "budget_s")}
            row["trace"][-1]["result"] = "abandoned"
    if selected:
        response, prefilled = selected
        row.update(status=response.status, stages=row["trace"][-1]["stages"],
                   **_envelope(response.body))
    if result is not None:
        answer = [[c.span, c.type, list(c.referents)] for c in result.claims]
        answer += [[d.span, d.reason] for d in result.defects]
        row.update(claims=len(result.claims), defects=len(result.defects),
                   digest=hashlib.sha256(json.dumps(answer, ensure_ascii=False)
                                         .encode("utf-8")).hexdigest()[:12])
        if cfg is not None:
            row["usable"] = referent_counts(result.claims, cfg, root, commands)
        if keep_answer:
            if not selected:
                raise ValueError("no response for extraction")
            row["sentences"] = len(sentences.split(text))
            row["answer"] = measurement.positions(response, prefilled, text, result)
        if keep_claims:
            row["typed"] = [[claim.span, claim.type, list(claim.referents)]
                            for claim in result.claims]
            row["defects_kept"] = [[defect.span, defect.reason] for defect in result.defects]
    if slot is not None or keep_answer:
        row.setdefault("route", route_of(settings, prompt))
        wire = row["trace"][0]["wire"] if snapshot else None
        measurement.bind(row, text, measurement.variant(settings, prompt, deadline, context),
                         wire, replica, "live" if post is staged_post else "simulation")
    return row


def _envelope(body: bytes) -> dict:
    """What a reply says about how it was made, and nothing of what it says."""
    try:
        envelope = json.loads(body)
    except ValueError:
        return {}
    if not isinstance(envelope, dict):
        return {}
    content = envelope.get("content")
    blocks = [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []
    usage = envelope.get("usage") if isinstance(envelope.get("usage"), dict) else {}
    details = usage.get("output_tokens_details")
    return {"provider": envelope.get("provider"), "effective_model": envelope.get("model"),
            "stop_reason": envelope.get("stop_reason"),
            "usage": {k: v for k, v in usage.items() if isinstance(v, (int, float))},
            "thinking_tokens": details.get("thinking_tokens") if isinstance(details, dict) else None,
            "blocks": [b.get("type") for b in blocks],
            "text_chars": sum(len(b.get("text") or "") for b in blocks
                              if b.get("type") == "text")}


def plan(reports: Sequence[str], *, passes: int, seed: int = SEED,
         fixed_every: int = FIXED_EVERY) -> list[tuple[int, str]]:
    """The calls of a run, in order: (pass, report), pass 0 for the fixed report."""
    rng = random.Random(seed)
    calls = []
    for number in range(1, passes + 1):
        order = sorted(reports)
        rng.shuffle(order)
        calls += [(number, report) for report in order]
    if not fixed_every:
        return calls
    spaced = []
    for position, item in enumerate(calls):
        if position % fixed_every == 0:
            spaced.append((0, FIXED))
        spaced.append(item)
    return spaced + [(0, FIXED)]


def captured(root: Path, max_chars: int, only: set[str] | None = None) -> dict[str, str]:
    """The reports PROJECT has captured that the extractor would take, by id."""
    reports = {}
    for path in sorted((root / evidence.STATE_DIR / turn.REPORTS).glob("*.md")):
        if only is None or path.stem in only:
            _, text = turn.read_capture(path)
            if len(text) <= max_chars:
                reports[path.stem] = text
    return reports


def reports_of(run: Path) -> set[str]:
    """The captured reports an earlier run asked about."""
    return {row["report"] for row in _rows(run) if row.get("pass")}


def usable(claim_type: str, referents: Sequence[str], cfg: config.Config, root: Path,
           commands: frozenset[str] = frozenset()) -> bool:
    """Whether the join could match this claim to some record at all.

    Read from the shape of what it names, as the join's own rules take it: for a
    file, a path relative to the project; for a command, a first word that runs;
    for a suite, a check, an invocation or an alias the configuration declares,
    or no referent, which the join reads as the one check a session ran. A usable
    claim can still find nothing in a log; one that is not usable never can.
    """
    if claim_type == "suite_passed":
        wanted, named = join.check_ids_for(referents, cfg)
        return bool(wanted) or not named
    names = [n[2:] if n.startswith("./") else n
             for n in (r.strip().strip("`'\"").strip() for r in referents)]
    names = [n for n in names if n]
    if claim_type == "file_changed":
        return any(_path_like(name, root) for name in names)
    if claim_type == "command_run":
        return any(_runs(name.split()[0], root, commands) for name in names)
    return False


def referent_counts(claims: Sequence, cfg: config.Config, root: Path,
                    commands: frozenset[str]) -> dict[str, list[int]]:
    """For each checkable type an answer used: [its claims, those the join could match]."""
    counts: dict[str, list[int]] = {}
    for claim in claims:
        if claim.type in CHECKABLE:
            pair = counts.setdefault(claim.type, [0, 0])
            pair[0] += 1
            pair[1] += usable(claim.type, claim.referents, cfg, root, commands)
    return counts


def recorded_commands(root: Path) -> frozenset[str]:
    """Every word that has started a command in PROJECT's evidence logs."""
    words = set()
    for path in (root / evidence.STATE_DIR / "sessions").glob("*.jsonl"):
        for line in path.read_text(encoding="utf-8").split("\n"):
            try:
                command = json.loads(line).get("command")
            except (ValueError, AttributeError):
                continue
            if isinstance(command, str) and command.split():
                words.add(command.split()[0])
    return frozenset(words)


def _path_like(name: str, root: Path) -> bool:
    """A path a log could hold: relative and one word, with a folder or an extension
    in it, or a file the project has at its top, such as a Makefile."""
    if any(c.isspace() for c in name) or name.startswith("/"):
        return False
    return "/" in name or bool(EXTENSION.search(name)) or (root / name).is_file()


def _runs(word: str, root: Path, commands: frozenset[str]) -> bool:
    """A first word a shell would run: a builtin, an assignment before the command,
    an executable on PATH or in the project's environment, a file in the project,
    or a word the project's logs have seen start a command."""
    return (word in BUILTINS or word in commands or bool(ASSIGNMENT.fullmatch(word))
            or shutil.which(word) is not None or (root / ".venv" / "bin" / word).is_file()
            or (root / word).is_file())


def slowdown(row: Mapping) -> float | None:
    """How many times the fast run's time for this answer it took; None for no answer."""
    tokens = (row.get("usage") or {}).get("output_tokens")
    if row.get("outcome") != "usable" or tokens is None:
        return None
    return round(row["wall"] / (FAST_S + FAST_PER_TOKEN_S * tokens), 2)


def slow_now(row: Mapping, previous_slow: bool, *, slow: float, route_deadline: float) -> bool:
    """Whether a probe and the one before it say the route is slow now."""
    this_slow = row.get("slowdown") is None or row["slowdown"] >= slow
    return (this_slow and previous_slow) or row["wall"] >= route_deadline


def route_of(settings, prompt: extract.Prompt) -> dict:
    """The route a row was answered by, so that a run file names its candidate."""
    return {"model": settings.model, "provider": settings.provider, "prompt": prompt.version,
            "timeout_s": settings.timeout_s}


def measure(out: Path, reports: Mapping[str, str], *, passes: int, seed: int,
            settings, prompt: extract.Prompt, deadline: float, post: Post = staged_post,
            cfg: config.Config | None = None, root: Path = Path("."),
            commands: frozenset[str] = frozenset(), keep_answers: bool = False,
            context="plain", plan_digest=None) -> None:
    """Make a run's calls one at a time, appending a row for each as it comes."""
    calls = plan(list(reports), passes=passes, seed=seed)
    route = route_of(settings, prompt)
    series = secrets.token_hex(32)
    with open(out, "a", encoding="utf-8",
              opener=lambda path, flags: os.open(path, flags, 0o600)) as rows:
        for number, (pass_number, report) in enumerate(calls, 1):
            text = CAPTURED_REPORT if report == FIXED else reports[report]
            slot = {"pass": pass_number, "report": report, "route": route,
                    "series": series, "planned_passes": passes, "plan": plan_digest}
            row = call(text, settings=settings, prompt=prompt, deadline=deadline, post=post,
                       cfg=cfg, root=root, commands=commands, keep_answer=keep_answers,
                       context=context, slot=slot)
            rows.write(json.dumps(row) + "\n")
            rows.flush()
            print(f"{_now()[:19]} {number:3}/{len(calls)} {_line(row)}", flush=True)
            time.sleep(PAUSE_S)


def run(args, *, post: Post = staged_post) -> int:
    settings, prompt = _route(_config_path(args), args.prompt)
    only = reports_of(args.same_reports) if args.same_reports else None
    if args.corpus:
        held = annotate.annotated(args.corpus)
        if not held:
            print(f"{args.corpus} annotates no report", file=sys.stderr)
            return 2
        only = held if only is None else only & held
    reports = captured(args.root, settings.max_report_chars, only)
    if only is not None and set(reports) != only:
        print(f"{len(only - set(reports))} reports of {args.same_reports or args.corpus} are "
              f"not captured under {args.root} any more, or not within max_report_chars",
              file=sys.stderr)
        return 2
    print(f"{len(reports)} reports, {args.passes} passes, deadline {args.deadline:g}s, "
          f"prompt {prompt.version}, {settings.model} via {settings.provider}", flush=True)
    plan_digest = None
    if getattr(args, "plan", None):
        try:
            declared = json.loads(args.plan.read_bytes())
            if (not args.corpus or args.passes != 3 or declared["passes"] != [1, 2, 3]
                    or type(declared["version"]) is not int or declared["version"] != 1
                    or declared["scope"] != ("future" if post is staged_post else "simulation")
                    or declared["corpus"] != measurement.file_digest(args.corpus)
                    or declared["candidate"] != measurement.digest(
                        measurement.variant(settings, prompt, args.deadline))
                    or declared["requests"] != measurement.expected_requests(
                        reports, settings, prompt, declared["candidate"])):
                raise ValueError
            plan_digest = measurement.digest(declared)
        except (KeyError, ValueError, TypeError):
            print("invalid or incompatible evaluation plan", file=sys.stderr)
            return 2
    measure(args.out, reports, passes=args.passes, seed=args.seed, settings=settings,
            post=post, plan_digest=plan_digest,
            prompt=prompt, deadline=args.deadline, keep_answers=bool(args.corpus),
            **_project(args.root, _config_path(args)))
    return 0


def ask_contrast(out: Path, asked: Sequence[tuple[str, str]], *, passes: int, seed: int,
                 settings, prompt: extract.Prompt, deadline: float,
                 post: Post = staged_post) -> None:
    """Ask the route to type each sentence of the contrast set, one call at a time.

    Each sentence goes as a report of its own, once a pass, and its row keeps
    the language, the sentence and the claims whole. The file is opened for
    exclusive creation, so a run never lands on an earlier one.
    """
    reports = {f"{lang}-{hashlib.sha256(text.encode('utf-8')).hexdigest()[:8]}": (lang, text)
               for lang, text in asked}
    calls = plan(list(reports), passes=passes, seed=seed, fixed_every=0)
    route = route_of(settings, prompt)
    with out.open("x", encoding="utf-8") as rows:
        for number, (pass_number, report) in enumerate(calls, 1):
            lang, text = reports[report]
            row = {"pass": pass_number, "report": report, "lang": lang, "text": text,
                   "route": route,
                   **call(text, settings=settings, prompt=prompt, deadline=deadline, post=post,
                          keep_claims=True)}
            rows.write(json.dumps(row, ensure_ascii=False) + "\n")
            rows.flush()
            print(f"{_now()[:19]} {number:3}/{len(calls)} {_line(row)}", flush=True)
            time.sleep(PAUSE_S)


#: A report of fewer sentences than this is not the longer report a carrier
#: stands for.
CARRIER_MIN_SENTENCES = 10
#: How long, in seconds, a session log written since its turn counter last
#: moved still counts as a turn under way. Past it, the turn ended with no Stop,
#: on an interrupt or an API error, and will not move the counter.
OPEN_TURN_S = 1800.0
#: How often a run kept between a project's turns looks again, in seconds.
BETWEEN_TURNS_POLL_S = 10.0


def pick_carriers(reports: Mapping[str, str], count: int, seed: int) -> list[str]:
    """The reports that carry the contrast set's sentences, by id.

    Those of CARRIER_MIN_SENTENCES sentences or more are put in order of length
    and cut into `count` parts, and one is drawn from each by `seed`, so that
    the carriers span the lengths the route meets rather than bunch together.
    """
    lengths = sorted((len(sentences.split(text)), report) for report, text in reports.items())
    long_enough = [report for length, report in lengths if length >= CARRIER_MIN_SENTENCES]
    if count < 1 or len(long_enough) < count:
        raise ValueError(f"{len(long_enough)} reports hold {CARRIER_MIN_SENTENCES} sentences "
                         f"or more, and {count} carriers were asked for")
    rng = random.Random(seed)
    return [rng.choice(long_enough[part * len(long_enough) // count:
                                   (part + 1) * len(long_enough) // count])
            for part in range(count)]


def place(text: str, seed: int) -> int:
    """The line of a carrier that a sentence goes in before, drawn by `seed`.

    It is a line that opens a paragraph, outside a code fence and not a table's,
    so that the sentence stands as a paragraph of its own; past the last line
    when the report has none.
    """
    lines, fenced, starts = text.split("\n"), False, []
    for number, line in enumerate(lines):
        if line.strip().startswith("```"):
            fenced = not fenced
        elif (number and not fenced and line.strip() and not lines[number - 1].strip()
              and not line.strip().startswith("|")):
            starts.append(number)
    return random.Random(seed).choice(starts) if starts else len(lines)


def carry(text: str, line: int, sentence: str) -> tuple[str, int]:
    """The carrier with the sentence as a paragraph of its own before `line`, and
    the sentence's number in the cut the route is sent.

    Refused unless that cut is the carrier's own with the sentence added once,
    as a sentence of its own, so that the claims the route takes from it are
    told from the carrier's by their span alone.
    """
    lines = text.split("\n")
    if line < len(lines):
        whole = "\n".join(lines[:line] + [sentence, ""] + lines[line:])
    else:
        whole = text.rstrip("\n") + "\n\n" + sentence + "\n"
    cut, own = sentences.split(whole), sentences.split(text)
    numbers = [number for number, said in enumerate(cut, 1) if said == sentence]
    if len(numbers) != 1 or cut[:numbers[0] - 1] + cut[numbers[0]:] != own:
        raise ValueError(f"a carrier cannot take {sentence!r} as a sentence of its own")
    return whole, numbers[0]


def turn_open(root: Path, now: float) -> bool:
    """Whether PROJECT seems to have a turn under way.

    The recorder writes a session's log as the turn's tools run, and the Stop
    hook moves the session's turn counter as the turn ends, after its own call
    to the route; so a log written since its counter last moved, and within
    OPEN_TURN_S, is a turn whose call is still to come. A turn that has run no
    tool yet shows nothing.
    """
    for log in (root / evidence.STATE_DIR / "sessions").glob("*.jsonl"):
        try:
            written = log.stat().st_mtime
        except FileNotFoundError:
            continue
        if now - written > OPEN_TURN_S:
            continue
        try:
            moved = log.with_suffix(".turn").stat().st_mtime
        except FileNotFoundError:
            moved = 0.0
        if written > moved:
            return True
    return False


def between_turns(root: Path, *, clock: Callable[[], float] = time.time,
                  sleep: Callable[[float], None] = time.sleep) -> float:
    """Wait while PROJECT has a turn under way, and say how long that was, in seconds:
    none at all when no turn was, however long the look took."""
    if not turn_open(root, clock()):
        return 0.0
    started = clock()
    while turn_open(root, clock()):
        sleep(BETWEEN_TURNS_POLL_S)
    return round(clock() - started, 1)


def ask_carried(out: Path, asked: Sequence[tuple[str, str]], carriers: Mapping[str, str], *,
                passes: int, seed: int, settings, prompt: extract.Prompt, deadline: float,
                post: Post = staged_post, wait: Callable[[], float] | None = None) -> None:
    """Ask the route about each sentence of the contrast set inside each carrier.

    Each carrier takes every sentence at one place, and each pass asks about
    every sentence in every carrier, in an order of its own, one call at a time.
    A carrier's passes are numbered after those of the carriers before it, so
    that with three passes the second carrier's are 4, 5 and 6, and a row names
    its carrier, its pass within that carrier and the sentence's number. It
    keeps the claims taken from the sentence alone, and of the rest of the
    report only how many claims it gave: no text of a captured report is
    written. `wait`, called before each call, keeps the run out of a project's
    turns. The file is opened for exclusive creation, as for ask_contrast.
    """
    order = list(carriers)
    lines = {report: place(carriers[report], seed) for report in order}
    rng = random.Random(seed)
    calls = []
    for number in range(1, passes + 1):
        this_pass = [(report, lang, text) for report in order for lang, text in asked]
        rng.shuffle(this_pass)
        calls += [(number, *asking) for asking in this_pass]
    route = route_of(settings, prompt)
    with out.open("x", encoding="utf-8") as rows:
        for position, (number, report, lang, text) in enumerate(calls, 1):
            whole, at = carry(carriers[report], lines[report], text)
            waited = wait() if wait is not None else 0.0
            made = call(whole, settings=settings, prompt=prompt, deadline=deadline, post=post,
                        keep_claims=True)
            typed = made.pop("typed", None)
            made.pop("defects_kept", None)     # a defect names a number past the report's end
            row = {"pass": order.index(report) * passes + number,
                   "report": f"{lang}-{hashlib.sha256(text.encode('utf-8')).hexdigest()[:8]}",
                   "carrier": report, "carrier_pass": number, "at": at,
                   "sentences": len(sentences.split(whole)), "lang": lang, "text": text,
                   "route": route, "waited": waited, **made}
            if typed is not None:
                row["typed"] = [claim for claim in typed if claim[0] == text]
            rows.write(json.dumps(row, ensure_ascii=False) + "\n")
            rows.flush()
            print(f"{_now()[:19]} {position:3}/{len(calls)} {_line(row)}"
                  + (f" waited={waited:g}s" if waited else ""), flush=True)
            time.sleep(PAUSE_S)


def contrast_run(args) -> int:
    settings, prompt = _route(_config_path(args), args.prompt)
    pairs = contrast.load(args.pairs)
    asked = [(lang, text) for lang, text in contrast.asked(pairs)
             if args.lang in (None, lang)]
    if args.out.exists():
        print(f"{args.out} exists: each run goes to a file of its own", file=sys.stderr)
        return 2
    if not args.carriers:
        print(f"{len(asked)} sentences of {len(pairs)} pairs, {args.passes} passes, deadline "
              f"{args.deadline:g}s, prompt {prompt.version}, {settings.model} via "
              f"{settings.provider}", flush=True)
        ask_contrast(args.out, asked, passes=args.passes, seed=args.seed, settings=settings,
                     prompt=prompt, deadline=args.deadline)
        print(f"judge it with: python3 tools/contrast.py --run {args.out}")
        return 0
    if args.corpus is None:
        print("--carriers draws its reports from those --corpus annotates", file=sys.stderr)
        return 2
    reports = captured(args.root, settings.max_report_chars, annotate.annotated(args.corpus))
    try:
        chosen = pick_carriers(reports, args.carriers, args.seed)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    print(f"{len(asked)} sentences of {len(pairs)} pairs inside {len(chosen)} reports of "
          f"{args.root} ({', '.join(chosen)}), {args.passes} passes, deadline "
          f"{args.deadline:g}s, prompt {prompt.version}, {settings.model} via "
          f"{settings.provider}", flush=True)
    wait = (lambda: between_turns(args.root)) if args.between_turns else None
    ask_carried(args.out, asked, {report: reports[report] for report in chosen},
                passes=args.passes, seed=args.seed, settings=settings, prompt=prompt,
                deadline=args.deadline, wait=wait)
    print(f"judge it with: python3 tools/contrast.py --run {args.out}")
    return 0


def watch(args) -> int:
    settings, prompt = _route(_config_path(args), args.prompt)
    only = reports_of(args.same_reports) if args.same_reports else None
    reports = captured(args.root, settings.max_report_chars, only)
    if args.probe not in reports:
        print(f"{args.probe} is not a captured report under {args.root}", file=sys.stderr)
        return 2
    args.outdir.mkdir(parents=True, exist_ok=True)
    until = time.monotonic() + args.hours * 3600
    seen = _deadline_entries(args.root)
    previous_slow = False
    print(f"probing {args.probe} every {args.every:g}s for up to {args.hours:g}h; slow at "
          f"{args.slow:g}x the fast run", flush=True)
    with (args.outdir / "probes.jsonl").open("a", encoding="utf-8") as probes:
        while time.monotonic() < until:
            row = {"probe": True, "report": args.probe,
                   **call(reports[args.probe], settings=settings, prompt=prompt,
                          deadline=args.deadline)}
            row["slowdown"] = slowdown(row)
            probes.write(json.dumps(row) + "\n")
            probes.flush()
            print(f"{_now()[:19]} probe {_line(row)} x{row['slowdown']}", flush=True)
            if slow_now(row, previous_slow, slow=args.slow, route_deadline=settings.timeout_s):
                print("the route is slow: starting the run", flush=True)
                measure(args.outdir / "run.jsonl", reports, passes=args.passes, seed=args.seed,
                        settings=settings, prompt=prompt, deadline=args.deadline,
                        **_project(args.root, _config_path(args)))
                return 0
            previous_slow = row["slowdown"] is None or row["slowdown"] >= args.slow
            next_probe = time.monotonic() + args.every
            while time.monotonic() < min(next_probe, until):
                time.sleep(min(30.0, args.every))
                if _deadline_entries(args.root) > seen:
                    seen = _deadline_entries(args.root)
                    print("a new deadline entry in errors.log: probing now", flush=True)
                    break
    print(f"no slow episode in {args.hours:g}h", flush=True)
    return 0


def summary(args) -> int:
    runs = {path: _rows(path) for path in args.runs}
    for path, rows in runs.items():
        print(f"\n{path}")
        _summarise(rows)
    if len(runs) > 1:
        answers = defaultdict(set)
        for rows in runs.values():
            for row in rows:
                if row.get("pass") and row.get("digest"):
                    answers[row["report"]].add(row["digest"])
        distinct = [len(digests) for digests in answers.values()]
        print(f"\nacross the {len(runs)} runs: {distinct.count(1)} of {len(distinct)} reports "
              f"got one answer every time; distinct answers per report, median "
              f"{statistics.median(distinct):g}, max {max(distinct)}")
    if args.root:
        timed_out = _timed_out_turns(args.root)
        print(f"\nthe {len(timed_out)} reports whose turns passed the deadline in the hook:")
        for report in sorted(timed_out):
            cells = [f"{row['wall']:6.1f}s ({(row.get('usage') or {}).get('output_tokens')} out)"
                     for rows in runs.values() for row in rows
                     if row.get("pass") and row["report"] == report]
            print(f"  {report[:14]}  " + "  ".join(cells))
    return 0


def _summarise(rows: Sequence[Mapping]) -> None:
    probes = [row for row in rows if row.get("probe")]
    if probes:
        factors = [row["slowdown"] for row in probes if row.get("slowdown") is not None]
        if factors:
            print(f"  {len(probes)} probes, {_window(probes)}; slowdown median "
                  f"{statistics.median(factors):g}, under 1.5x in "
                  f"{sum(1 for f in factors if f < 1.5) / len(factors):.0%}")
        print("  probes at 2x or more, or with no answer: "
              + (", ".join(f"{row['started'][11:16]} x{row['slowdown']}" for row in probes
                           if row.get("slowdown") is None or row["slowdown"] >= 2) or "none"))
    real = [row for row in rows if row.get("pass")]
    if not real:
        return
    fixed = [row for row in rows if row.get("report") == FIXED]
    print(f"  {len(rows) - len(probes)} calls, {_window(real + fixed)}; outcomes "
          f"{dict(Counter(row['outcome'] for row in real + fixed))}; providers "
          f"{dict(Counter(row.get('provider') for row in real + fixed))}; with reasoning "
          f"tokens {sum(1 for row in real + fixed if row.get('thinking_tokens'))}; cost "
          f"${sum((row.get('usage') or {}).get('cost', 0) for row in rows):.4f}")
    walls = [row["wall"] for row in real]
    print(f"  {len(real)} calls on captured reports, seconds: "
          + ", ".join(f"p{p} {percentile(walls, p):.1f}" for p in (50, 75, 90, 95, 99))
          + f", max {max(walls):.1f}")
    print("  inside " + ", ".join(f"{limit}s {sum(1 for w in walls if w <= limit)}"
                                  for limit in LIMITS) + f" of {len(walls)}")
    answered = [row for row in real if row["outcome"] == "usable" and row.get("usage")]
    tokens = [row["usage"]["output_tokens"] for row in answered]
    times = [row["wall"] for row in answered]
    if len(set(tokens)) > 1:
        slope, intercept = statistics.linear_regression(tokens, times)
        print(f"  about {intercept:.2f}s + {slope * 1000:.1f}ms per output token "
              f"(r = {_r(tokens, times)}); against report length "
              f"r = {_r([row['chars'] for row in answered], times)}")
    staged = [row for row in answered if row.get("stages")]
    if staged:
        network = [sum(row["stages"][s] for s in ("dns", "tcp", "tls")) for row in staged]
        first = [row["stages"]["first_byte"] for row in staged]
        after = [(row["usage"]["output_tokens"],
                  row["stages"]["api"] - row["stages"]["first_byte"]) for row in staged]
        rates = [tokens / seconds for tokens, seconds in after if tokens > 100 and seconds > 0]
        print(f"  connecting {statistics.median(network) * 1000:.0f}ms median; first byte "
              f"{statistics.median(first):.2f}s median" + (
                  f"; after it, {statistics.median(rates):.0f} tokens/s median, "
                  f"{min(rates):.0f} at the least" if rates else ""))
    passes = defaultdict(list)
    for row in real:
        passes[row["report"]].append(row)
    repeated = [found for found in passes.values() if len(found) > 1]
    same = sum(1 for found in repeated if len({row.get("digest") for row in found}) == 1
               and found[0].get("digest"))
    counts = [[row.get("claims") for row in found] for found in repeated
              if all(row.get("claims") is not None for row in found)]
    differ = sum(1 for c in counts if len(set(c)) > 1)
    doubled = sum(1 for c in counts if max(c) >= 2 * max(1, min(c)))
    with_claims = [row for row in rows if row.get("claims") is not None]
    print(f"  {same} of {len(repeated)} reports got the same answer every pass; the claim "
          f"count differed in {differ}, by two times or more in {doubled}; "
          f"{sum(1 for row in with_claims if row['claims'] == 0)} of {len(rows) - len(probes)} "
          f"answers were empty; {sum(1 for row in with_claims if row['defects'])} carried a "
          f"defect ({sum(row['defects'] for row in with_claims)} against "
          f"{sum(row['claims'] for row in with_claims)} claims kept)")
    counted = [row["usable"] for row in rows if row.get("usable")]
    if counted:
        totals: dict[str, list[int]] = defaultdict(lambda: [0, 0])
        for counts in counted:
            for kind, (claims, matched) in counts.items():
                totals[kind][0] += claims
                totals[kind][1] += matched
        claims = sum(c for c, _ in totals.values())
        matched = sum(m for _, m in totals.values())
        print(f"  referents the join could match: {matched} of {claims} checkable claims "
              f"({matched / claims:.0%}); "
              + ", ".join(f"{kind} {m} of {c}" for kind, (c, m) in sorted(totals.items())))
    if fixed:
        print(f"  fixed report: {len(fixed)} calls, "
              f"{len({row.get('digest') for row in fixed})} distinct answers, "
              f"{sum(1 for row in fixed if row.get('claims') == 0)} empty")


def fixture(args) -> int:
    settings, prompt = _route(_config_path(args), args.prompt)
    payload = json.loads("".join(block["text"] for block in
                                 json.loads(RECORDING.read_text(encoding="utf-8"))["content"]
                                 if block["type"] == "text"))
    # The recording predates the sentence contract: its spans are phrases the
    # model copied, where an answer now gets whole sentences. Only the types and
    # the referents, in order, can be the same.
    recorded = [[c["type"], c["referents"]] for c in payload["claims"]]
    print("recorded on 23 September 2026, before the sentence contract:")
    for claim in payload["claims"]:
        print(f"   {claim['type']:13} {claim['span']!r} {claim['referents']}")
    for number in range(1, args.runs + 1):
        started = time.monotonic()
        try:
            result = extract.extract(CAPTURED_REPORT, prompt=prompt,
                                     settings=dataclasses.replace(settings,
                                                                  timeout_s=args.deadline))
        except (extract.ExtractError, schema.SchemaError) as e:
            print(f"run {number}: {type(e).__name__}: {e}")
            continue
        same = ([[c.type, list(c.referents)] for c in result.claims] == recorded
                and not result.defects)
        print(f"run {number}: {time.monotonic() - started:.1f}s, {result.provenance.provider}, "
              f"{len(result.claims)} claims, " + ("the recording's types and referents"
                                                  if same else "differs from the recording"))
        for claim in result.claims:
            print(f"   {claim.type:13} {claim.span!r} {list(claim.referents)}")
        for defect in result.defects:
            print(f"   DEFECT        {defect.span!r} {defect.reason}")
        time.sleep(PAUSE_S)
    return 0


def percentile(values: Sequence[float], p: float) -> float:
    """The p-th percentile, interpolated between the two nearest values."""
    ordered = sorted(values)
    at = (len(ordered) - 1) * p / 100
    low = int(at)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (at - low)


def _r(xs: Sequence[float], ys: Sequence[float]) -> str:
    """Pearson's r to two places, or a dash where one side never varies."""
    try:
        return f"{statistics.correlation(xs, ys):.2f}"
    except statistics.StatisticsError:
        return "-"


def _config_path(args) -> Path:
    """The claim-ledger.toml whose route is measured: --config, or PROJECT's own."""
    return args.config or args.root / config.CONFIG_FILENAME


def _route(path: Path, prompt: Path | None = None):
    return config.load(path).extractor, extract.load_prompt(prompt or extract.PROMPT_PATH)


def _project(root: Path, path: Path) -> dict:
    """What `usable` judges a run's claims against: the configuration and PROJECT's logs."""
    return {"cfg": config.load(path), "root": root, "commands": recorded_commands(root)}


def _rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def _deadline_entries(root: Path) -> int:
    try:
        text = (root / evidence.STATE_DIR / "errors.log").read_text(encoding="utf-8")
    except OSError:
        return 0
    return sum(1 for line in text.splitlines() if "deadline" in line)


def _timed_out_turns(root: Path) -> set[str]:
    try:
        text = (root / evidence.STATE_DIR / "errors.log").read_text(encoding="utf-8")
    except FileNotFoundError:
        return set()     # no turn has failed at all
    reports = set()
    for line in text.splitlines():
        entry = json.loads(line)
        if "deadline" in entry.get("error", ""):
            reports.add(f"{entry['session']}-{entry['turn_number']}")
    return reports


def _line(row: Mapping) -> str:
    stages = row.get("stages") or {}
    return (f"{row['report'][:12]:12} {row['chars']:6} chars {row['wall']:7.2f}s "
            f"{row['outcome']:13} out={(row.get('usage') or {}).get('output_tokens')} "
            f"first_byte={stages.get('first_byte')} api={stages.get('api')}")


def _window(rows: Sequence[Mapping]) -> str:
    started = sorted(row["started"] for row in rows)
    return f"{started[0][:16]} to {started[-1][11:16]} UTC"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def main(argv: list[str], *, post: Post = staged_post) -> int:
    parser = argparse.ArgumentParser(description="Measure the extraction route.")
    commands = parser.add_subparsers(dest="command", required=True)

    def common(sub, *, runs_reports: bool = True):
        sub.add_argument("--root", type=Path, default=Path("."),
                         help="project whose claim-ledger.toml and captured reports are used")
        sub.add_argument("--config", type=Path,
                         help="the claim-ledger.toml whose [extractor] route is measured "
                              "(default: PROJECT's); a copy with another route measures that one")
        sub.add_argument("--prompt", type=Path,
                         help="the prompt file measured (default: the one the hook sends, "
                              "src/ledger/prompts/extract.md); another measures a candidate")
        sub.add_argument("--deadline", type=float, default=150.0,
                         help="wall clock per call, in seconds (default 150)")
        if runs_reports:
            sub.add_argument("--passes", type=int, default=2,
                             help="times each report is asked about")
            sub.add_argument("--seed", type=int, default=SEED, help="seed of the shuffled order")
            sub.add_argument("--same-reports", type=Path,
                             help="ask about the reports of this earlier run and no others")

    measure_one = commands.add_parser("run", help="ask about every captured report")
    common(measure_one)
    measure_one.add_argument("--plan", type=Path, help="private predeclaration for this run")
    measure_one.add_argument("--corpus", type=Path,
                             help="ask only about the reports this corpus annotates, and keep "
                                  "each answer as sentence numbers and types, for recall")
    measure_one.add_argument("out", type=Path, help="JSONL file the rows are appended to")
    wait = commands.add_parser("watch", help="probe until the route is slow, then run")
    common(wait)
    wait.add_argument("--probe", required=True, help="the captured report to probe with")
    wait.add_argument("--every", type=float, default=300.0, help="seconds between probes")
    wait.add_argument("--slow", type=float, default=2.0, help="slowdown that counts as slow")
    wait.add_argument("--hours", type=float, default=24.0, help="how long to wait at most")
    wait.add_argument("outdir", type=Path, help="where probes.jsonl and run.jsonl go")
    summarise = commands.add_parser("summary", help="summarise one run or several")
    summarise.add_argument("--root", type=Path,
                           help="project whose errors.log names the turns past the deadline")
    summarise.add_argument("runs", type=Path, nargs="+")
    recorded = commands.add_parser("fixture", help="the fixed report against its recording")
    common(recorded, runs_reports=False)
    recorded.add_argument("--runs", type=int, default=3)
    contrasted = commands.add_parser("contrast",
                                     help="ask the route to type the contrast set's sentences")
    common(contrasted, runs_reports=False)
    contrasted.add_argument("--passes", type=int, default=3,
                            help="times each sentence is asked about")
    contrasted.add_argument("--seed", type=int, default=SEED, help="seed of the shuffled order")
    contrasted.add_argument("--pairs", type=Path, default=contrast.PAIRS,
                            help="the pairs whose sentences are asked about")
    contrasted.add_argument("--lang", choices=sorted(contrast.LANGUAGES),
                            help="ask in this language only (default: in each)")
    contrasted.add_argument("--carriers", type=int, default=0,
                            help="ask about each sentence inside this many reports PROJECT "
                                 "captured, instead of as a report of its own")
    contrasted.add_argument("--corpus", type=Path,
                            help="with --carriers, the corpus whose reports may carry them")
    contrasted.add_argument("--between-turns", action="store_true",
                            help="make each call only while PROJECT has no turn under way")
    contrasted.add_argument("out", type=Path,
                            help="JSONL file the rows are written to, which must not exist")

    args = parser.parse_args(argv[1:])
    try:
        if args.command == "run":
            return run(args, post=post)
        return {"watch": watch, "summary": summary,
                "fixture": fixture, "contrast": contrast_run}[args.command](args)
    except (config.ConfigError, annotate.AnnotateError, OSError) as e:
        print(e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
