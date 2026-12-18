"""Private, versioned identities shared by the recorder and the offline scorer."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

from ledger import extract, schema, sentences


def digest(value) -> str:
    """SHA-256 of canonical UTF-8 JSON. Arrays preserve order and multiplicity."""
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":"))
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def file_digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fingerprint(value) -> bool:
    return isinstance(value, str) and bool(re.fullmatch("[0-9a-f]{64}", value))


def instant(value) -> datetime:
    when = datetime.fromisoformat(value)
    if when.tzinfo is None:
        raise ValueError("missing timezone")
    return when


def request_id(candidate: str, text: str, wire: str) -> str:
    return digest([1, candidate, digest(text), digest(sentences.split(text)), wire])


def bind(row: dict, text: str, variant: dict, wire: str, replica: str, source: str) -> None:
    """Bind the kept result to this attempt series and this slot of the plan."""
    candidate = digest(variant)
    row["version"] = 1
    row["observation"] = {
        "variant": variant, "candidate": candidate, "text": digest(text),
        "cut": digest(sentences.split(text)), "wire": wire,
        "request": request_id(candidate, text, wire), "replica": replica, "source": source,
    }
    row["id"] = digest(row)


def validate(row: dict, text: str | None) -> None:
    obs = row["observation"]
    variant = obs["variant"]
    if (not all(fingerprint(obs[k]) for k in ("candidate", "text", "cut", "wire",
                                              "request", "replica"))
            or obs["source"] not in ("simulation", "live", "cache")
            or variant["route"] != row["route"] or digest(variant) != obs["candidate"]
            or digest([1, obs["candidate"], obs["text"], obs["cut"], obs["wire"]])
            != obs["request"]
            or row["id"] != digest({k: v for k, v in row.items() if k != "id"})):
        raise ValueError("inconsistent observation")
    instant(row["started"])
    if text is not None and (digest(text) != obs["text"]
                             or digest(sentences.split(text)) != obs["cut"]):
        raise ValueError("changed report")


def wire_digest(request) -> str:
    """Identify the POST observed at the transport, with no credential material."""
    body = json.dumps(request.body).encode("utf-8")
    return digest([1, "POST", request.url, request.auth, extract.API_VERSION,
                   hashlib.sha256(body).hexdigest(), request.prefilled])


def variant(settings, prompt, deadline, context="plain"):
    """Candidate-wide controls. Hash arbitrary parameters, retain known sampling controls."""
    params = dict(settings.parameters)
    sampling = {k: v for k, v in params.items() if k in
                ("temperature", "top_p", "top_k", "seed", "frequency_penalty",
                 "presence_penalty") and type(v) in (float, int)}
    for k, sub in (("thinking", "type"), ("reasoning", "effort")):
        if isinstance(params.get(k), dict) and params[k].get(sub) in (
                "enabled", "disabled", "none", "low", "medium", "high"):
            sampling[k] = {sub: params[k][sub]}
    return dict(route=dict(model=settings.model, provider=settings.provider,
                           prompt=prompt.version, timeout_s=settings.timeout_s),
                endpoint=digest([settings.base_url, extract.API_PATH, settings.auth,
                                 extract.API_VERSION]),
                guide=digest(prompt.text), schema=digest(schema.json_schema()),
                vocabulary=digest(schema.CLAIM_TYPES), context=digest(context),
                parameters=digest(params), sampling=sampling, max_tokens=extract.MAX_TOKENS,
                max_chars=settings.max_report_chars, shape=settings.answer_shape,
                deadline_s=deadline, retryable=sorted(extract.RETRYABLE), max_attempts=2)


def plan(reports, settings, prompt, deadline, corpus, anchor, *, scope, frozen_at,
         family, annotator, real, isolated, complete, unseen, context="plain"):
    """Prepare a private predeclaration offline, before making any calls."""
    candidate = digest(variant(settings, prompt, deadline, context))
    requests = expected_requests(reports, settings, prompt, candidate)
    guide = Path(__file__).resolve().parents[1] / "docs" / "ANNOTATING.md"
    return dict(version=1, scope=scope, frozen_at=frozen_at, passes=[1, 2, 3],
                real=real, isolated=isolated, complete=complete, unseen=unseen,
                model=settings.model, family=family, annotator=annotator,
                corpus=file_digest(corpus), anchor=file_digest(anchor), guide=file_digest(guide),
                candidate=candidate, requests=requests)


def expected_requests(reports, settings, prompt, candidate):
    requests = {}
    for key, text in reports.items():
        request = extract.build_request(text, vocabulary=schema.CLAIM_TYPES,
                                        settings=settings, prompt=prompt)
        requests[key] = request_id(candidate, text, wire_digest(request))
    return requests


def positions(response, prefilled, text, extraction):
    """Replay only the selected in-memory reply, retaining indices before validation."""
    payload, provider = extract._answer(response, prefilled=prefilled)
    count = len(sentences.split(text))
    answer = [[c["sentence"], c["type"]] for c in payload["claims"]
              if 1 <= c["sentence"] <= count]
    checked = schema.validate(payload, text, provenance=extraction.provenance)
    if provider != extraction.provenance.provider or extraction != checked:
        raise ValueError("unconfirmed positions")
    return answer


def recorded(row):
    """Check attempt order, identity and the independent source of a planned call."""
    obs = row["observation"]
    if not fingerprint(row.get("series")) or type(row.get("planned_passes")) is not int:
        return False
    if obs["source"] == "live":
        controls = obs["variant"]
        if (not all(fingerprint(controls.get(k)) for k in
                    ("endpoint", "guide", "schema", "vocabulary", "context", "parameters"))
                or controls.get("shape") not in ("json_schema", "prefill")
                or type(controls.get("max_tokens")) is not int or controls["max_tokens"] <= 0):
            return False
    traces = row["trace"]
    if type(row["attempts"]) is not int or not 1 <= len(traces) == row["attempts"] <= 2:
        raise ValueError("attempt count")
    if (type(obs["variant"]["deadline_s"]) not in (int, float)
            or obs["variant"]["deadline_s"] <= 0):
        raise ValueError("invalid measurement deadline")
    for n, trace in enumerate(traces, 1):
        if (trace["id"] != digest([obs["replica"], n]) or trace["wire"] != obs["wire"]
                or trace["attempt"] != n or type(trace["attempt"]) is not int
                or trace["result"] not in ("response", "error", "abandoned")
                or type(trace["budget_s"]) not in (int, float) or trace["budget_s"] <= 0
                or trace["budget_s"] > obs["variant"]["deadline_s"]):
            raise ValueError("attempt identity")
        if trace["result"] == "response":
            if not fingerprint(trace["response"]) or type(trace["status"]) is not int:
                raise ValueError("invalid response")
            if n < len(traces) and trace["status"] not in obs["variant"]["retryable"]:
                raise ValueError("unexpected retry")
        if trace["result"] != "abandoned":
            if type(trace["wall"]) not in (int, float) or not 0 <= trace["wall"] <= row["wall"]:
                raise ValueError("attempt time")
    if row["outcome"] == "usable" and (traces[-1].get("status") != 200
                                      or traces[-1]["result"] != "response"):
        raise ValueError("missing successful attempt")
    return True
