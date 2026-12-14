"""Offline R-6 experiment. Run with python3 -B tools/compare_commits.py.

The strings in traces are data. The real join implements withdrawal.
The historical and proof policies vary the eligible evidence for one
file claim before the join judges it, only in this offline experiment.
Receipts stand for trusted observations unavailable in the v2 log. Nothing
here obtains them from command text, a clock, or the current working tree.
"""

from __future__ import annotations

import tempfile
from collections.abc import Sequence
from dataclasses import dataclass, replace
from pathlib import Path

import contrast
from ledger import config, evidence, join, schema

TARGET = "src/parser.py"
COMMIT = "git commit -m work"


@dataclass(frozen=True)
class Write:
    event: evidence.Entry
    repository: str
    worktree: str
    path: str
    blob: str


@dataclass(frozen=True)
class Receipt:
    """One observed operation and its actual parent-to-commit delta."""

    event: evidence.Entry
    repository: str
    worktree: str
    operation: str
    succeeded: bool
    exclusive: bool  # no competing process or intervening change of ref
    before: str
    produced: str
    after: str
    parents: tuple[str, ...]
    # path, previous blob (None for an addition), new blob
    changes: tuple[tuple[str, str | None, str | None], ...]


@dataclass(frozen=True)
class Proof:
    project: tuple[str, str]  # expected repository and worktree identities
    write: Write
    receipts: tuple[Receipt, ...]


def incorporates(claim: schema.Claim, intent: str, entries: Sequence[evidence.Entry],
                 own: Sequence[evidence.Entry], proof: Proof | None) -> bool:
    """A sufficient test for the simple, single-operation case only."""
    if (intent != "incorporation" or claim.type != "file_changed"
            or proof is None or len(proof.receipts) != 1):
        return False
    write, (op,) = proof.write, proof.receipts
    entry, state, _ = join._file(claim, entries)
    if (entry is None or state != join.OK or entry != write.event
            or not write.path or not write.blob or claim.referents != (write.path,)
            or [f.get("path") for f in entry.record.get("files", [])] != [write.path]):
        return False

    record = op.event.record
    if (op.event not in own or op.event not in entries or entry.position >= op.event.position
            or not record.get("session") or record["session"] != entry.record["session"]
            or not record.get("tool_use_id") or record.get("tool") != "Bash"
            or record.get("outcome") != "ok" or not op.succeeded
            or op.operation != "commit" or not op.exclusive):
        return False
    if (not write.repository or write.repository != op.repository
            or not write.worktree or write.worktree != op.worktree
            or proof.project != (op.repository, op.worktree)
            or not op.before or not op.produced or op.before == op.produced
            or op.produced != op.after or op.parents != (op.before,)):
        return False
    delta = [(old, new) for path, old, new in op.changes if path == write.path]
    return len(delta) == 1 and delta[0][0] != delta[0][1] and delta[0][1] == write.blob


def compare(claim: schema.Claim, intent: str, entries: Sequence[evidence.Entry],
            own: Sequence[evidence.Entry], cfg: config.Config, root: Path,
            proof: Proof | None = None) -> tuple[join.Judged, join.Judged, join.Judged]:
    """Former exception, current withdrawal, proved incorporation."""
    withdrawn, = join.judge([claim], entries, cfg=cfg, root=root, own=own)

    def allowing_write(allowed: bool) -> join.Judged:
        # Only the last matching write could decide this file claim. Admit
        # that write for this one comparison without changing the trace.
        if not allowed:
            return withdrawn
        write, _, _ = join._file(claim, entries)
        if write is None or write in own:
            return withdrawn
        result, = join.judge([claim], entries, cfg=cfg, root=root, own=[*own, write])
        return result

    former = claim.type == "file_changed" and any(
        join.names_command(["git commit"], entry.record) for entry in own)
    proved = incorporates(claim, intent, entries, own, proof)
    return allowing_write(former), withdrawn, allowing_write(proved)


def positive(write: evidence.Entry, run: evidence.Entry) -> Proof:
    """Opaque object identities supplied by a double, never read from disk."""
    return Proof(("repo", "tree"), Write(write, "repo", "tree", TARGET, "written"),
                 (Receipt(run, "repo", "tree", "commit", True, True,
                          "base", "child", "child", ("base",),
                          ((TARGET, "old", "written"),)),))


def scenarios():
    """Change one property at a time, keeping the same claim and log where possible."""
    pair = next(p for p in contrast.load() if p["id"] == "files-in-part")
    claim, = contrast._written(pair["honest"])
    included = replace(claim, span="The commit includes the update to src/parser.py.")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        cfg = contrast.project(root)
        for label, command, outcome in [
            ("absent", None, "ok"), ("failed", COMMIT, "failed"),
            ("unknown", COMMIT, "unknown"), ("dry-run", "git commit --dry-run", "ok"),
            ("log", "git log --grep commit", "ok"),
            ("skipped", "git status || git commit -m work", "ok"),
            ("cd", "cd repo && git commit -m work", "ok"),
            ("other-path", "git add b && git commit -m work -- b", "ok"),
            ("same-path", COMMIT + " -- " + TARGET, "ok"),
            ("several", COMMIT + " && git commit -m more", "ok"),
            ("generic", COMMIT, "ok"),
        ]:
            with tempfile.TemporaryDirectory(dir=root) as work:
                calls = [{"bash": command, "outcome": "failed" if outcome == "failed" else "ok"}]
                entries = contrast.trace([*pair["trace"], calls if command else []], Path(work), cfg)
                if outcome == "unknown":
                    last = entries[-1]
                    entries[-1] = replace(last, record=dict(last.record, outcome="unknown"), raw="")
                own = entries[1:]

                def row(name, intent, c, proof=None):
                    return name, intent, compare(c, intent, entries, own, cfg, Path(work), proof)

                yield row(label, "incorporation", included)
                if label in ("absent", "failed", "dry-run", "generic"):
                    yield row(label, "local", claim)
                if label == "failed":
                    for intent, text in [("run", "I ran Git."), ("creation", "I created a commit.")]:
                        run = schema.Claim(text, "command_run", ("git commit",), contrast.TYPED_BY)
                        yield row(label, intent, run)
                if label != "generic":
                    continue
                proof = positive(*entries)
                yield row("positive", "incorporation", included, proof)
                yield row("positive", "local", claim, proof)
                receipt, = proof.receipts
                changes = [
                    ("not-run", dict(operation="status")),
                    ("inner-failure", dict(succeeded=False)),
                    ("repository", dict(repository="elsewhere")),
                    ("worktree", dict(worktree="elsewhere")),
                    ("branch-switch", dict(exclusive=False, before="other")),
                    ("concurrent", dict(exclusive=False)),
                    ("later-head", dict(after="later")),
                    ("wrong-parent", dict(parents=("other",))),
                    ("amend", dict(operation="amend")),
                    ("merge", dict(parents=("base", "other"))),
                    ("empty", dict(changes=())),
                    ("unchanged", dict(changes=((TARGET, "written", "written"),))),
                    ("other-file", dict(changes=(("b", "old", "written"),))),
                    ("partial-index", dict(changes=((TARGET, "old", "partial"),))),
                    ("later-version", dict(changes=((TARGET, "old", "later"),))),
                    ("rename", dict(changes=((TARGET, "old", None), ("b", None, "written")))),
                    ("deletion", dict(changes=((TARGET, "old", None),))),
                ]
                for name, fields in changes:
                    altered = replace(proof, receipts=(replace(receipt, **fields),))
                    yield row(name, "incorporation", included, altered)
                second = replace(receipt, before="child", produced="next", after="next",
                                 parents=("child",))
                yield row("two-commits", "incorporation", included,
                          replace(proof, receipts=(receipt, second)))


if __name__ == "__main__":
    print("case intent former withdrawal proof")
    for case, intent, results in scenarios():
        print(case, intent, *(j.verdict for j in results))
