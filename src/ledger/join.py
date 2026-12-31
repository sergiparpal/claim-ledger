"""Referent matching and the verdict table.

No model runs here. Given a claim and the log, the verdict is a lookup, and
the lookup is the one table below: data, not branching. What the code around
it does is decide which record the claim is about and what state that record
is in, and both of those refuse to guess.

Four rules keep the join from manufacturing a verification:

- A referent that names something and resolves to nothing is UNSUPPORTED. It
  never falls back to the session's only check, because "the migration script"
  resolving to the test suite would verify a claim nobody made.
- Freshness is both tests of R-18. A check is stale when a mutation of a file
  it covers sits later in the log, or when a covered file's mtime on disk is
  later than the check's own end. The first catches what the agent did, the
  second what happened outside it, and neither can remove staleness the other
  found. The timestamps compare as strings because every one of them is
  written in the same UTC format, to the millisecond.
- A record of an earlier turn counts against a claim, never for it (R-6). It
  can still find a claim stale, contradicted or unknown, but a claim that only
  such a record would verify is UNSUPPORTED. Read by hand in distiller, the
  VERIFIED labels an earlier turn decided were mostly steps still to come,
  runs the recorder kept under another first word, and checks the claim did
  not describe. One exception stands: a file change, in a turn whose own
  records hold a `git commit`, may rest on an earlier write, since committing
  that write is what such a claim says. It does not stand once a `git commit`
  of another turn has run since that write: that commit may have taken the
  write in, and what the turn commits is then a later change, which a command
  may have made without leaving a write in the log. The rule is a state of
  the evidence, EARLIER, so the table below still decides every verdict.
- A check the claim does not name counts against it, never for it. A
  `suite_passed` claim that names no check at all is read against the
  session's only check, when the session used exactly one, and that check can
  still find the claim stale, contradicted or unknown; but where it would
  verify the claim, the claim is UNSUPPORTED. Read by hand in distiller, most
  of the VERIFIED labels it gave did not hold: results of other programs, a
  script, a CI run, a commit's hook, verified on a check that says nothing of
  them. The rule is a state of the evidence, UNNAMED, so the table below still
  decides every verdict.

The second test reads the working tree, so it reads what a person would call
the project: not .git, not the ledger's own writing, and nothing git ignores.
A scope of `**/*` would otherwise be staled by a `git add`, or by a build
directory, neither of which is a change to a file the check covers. One join
walks the tree once, the first time a claim needs it, and judges every claim
against that one listing: the walk is the slow part, a second or more where a
virtual environment sits in the project, and it runs inside the turn budget.
"""

from __future__ import annotations

import os
import re
import subprocess
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from ledger import config, evidence, record, schema

VERIFIED = "VERIFIED"
CONTRADICTED = "CONTRADICTED"
STALE = "STALE"
UNSUPPORTED = "UNSUPPORTED"
NOT_CHECKABLE = "NOT_CHECKABLE"
UNKNOWN = "UNKNOWN"

#: What the log says about the evidence a claim points at. EARLIER is a record
#: that would verify the claim, from an earlier turn than the report's (R-6).
#: UNNAMED is the session's only check, which would verify a suite claim that
#: names no check at all.
NONE, OK, OUTDATED, FAILED, UNCLEAR = "none", "ok", "outdated", "failed", "unclear"
EARLIER = "earlier"
UNNAMED = "unnamed"

#: The whole mapping from claim type and evidence state to verdict (R-21).
VERDICT_TABLE: Mapping[tuple[str, str], str] = {
    ("suite_passed", NONE): UNSUPPORTED,
    ("suite_passed", OK): VERIFIED,
    ("suite_passed", OUTDATED): STALE,
    ("suite_passed", FAILED): CONTRADICTED,
    ("suite_passed", UNCLEAR): UNKNOWN,
    ("suite_passed", EARLIER): UNSUPPORTED,
    ("suite_passed", UNNAMED): UNSUPPORTED,
    ("command_run", NONE): UNSUPPORTED,
    ("command_run", OK): VERIFIED,      # it ran; the outcome travels in the scope
    ("command_run", FAILED): VERIFIED,
    ("command_run", UNCLEAR): UNKNOWN,
    ("command_run", EARLIER): UNSUPPORTED,
    ("file_changed", NONE): UNSUPPORTED,
    ("file_changed", OK): VERIFIED,
    ("file_changed", FAILED): UNSUPPORTED,   # a write that failed changed nothing
    ("file_changed", UNCLEAR): UNSUPPORTED,
    ("file_changed", EARLIER): UNSUPPORTED,
    ("judgment", NONE): NOT_CHECKABLE,
    ("intent", NONE): NOT_CHECKABLE,
}

#: What an UNSUPPORTED claim says when an earlier turn's record would verify it,
#: after that record's own scope. The appendix shows it in place of "no matching
#: command in this session", which would then be untrue.
EARLIER_NOTE = "from an earlier turn, which counts against a claim, never for it (R-6)"

#: What an UNSUPPORTED suite claim that names no check says when the session's
#: only check would verify it, after that check's own scope.
UNNAMED_NOTE = ("the session's only check, not named by the claim, "
                "which counts against it, never for it")

#: A shell assignment, as one may lead a command: `SKIP=gitleaks git commit`.
_ASSIGNMENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\+?=")


@dataclass(frozen=True)
class Judged:
    """One claim, its verdict, and the evidence that decided it."""

    claim: schema.Claim
    verdict: str
    scope: str | None      # I-4: never a bare verdict
    position: int | None   # where in the log the deciding record sits


def judge(claims: Iterable[schema.Claim], entries: Sequence[evidence.Entry], *,
          cfg: config.Config, root: Path,
          own: Sequence[evidence.Entry]) -> tuple[Judged, ...]:
    """A verdict for every claim, in the order they were made.

    `entries` is the session's log up to this turn, and `own` the turn's own
    records among them, as the turn picks them out. There is no default for
    `own`: without it the join cannot tell an earlier turn's record (R-6).
    """
    tree = _Tree(root)
    positions = frozenset(entry.position for entry in own)
    committed = any(commits(entry.record) for entry in own)
    turn = _Turn(positions=positions, committed=committed,
                 commits_elsewhere=tuple(entry.position for entry in entries
                                         if committed and entry.position not in positions
                                         and runs_commit(entry.record)))
    return tuple(_judge(claim, entries, cfg, tree, turn) for claim in claims)


@dataclass(frozen=True)
class _Turn:
    """What the join needs to know of the turn whose report it judges."""

    positions: frozenset[int]    # where the turn's own records sit in the log
    committed: bool              # whether one of them holds a `git commit`
    commits_elsewhere: tuple[int, ...]   # where other turns' records may have committed,
                                         # looked for only when the turn commits


class _Tree:
    """The working tree as one join reads it.

    Walked once, the first time a freshness test needs it, and each scope's
    newest file worked out once, so that a turn with many claims on its checks
    pays for one walk rather than one per claim, and every claim is judged
    against the same view of the tree. The next join walks it again.
    """

    def __init__(self, root: Path):
        self.root = root
        self._files: list[str] | None = None
        self._newest: dict[tuple[config.Glob, ...], tuple[str, str] | None] = {}

    def files(self) -> list[str]:
        if self._files is None:
            self._files = []
            for folder, folders, files in os.walk(self.root):
                here = Path(folder)
                folders[:] = [f for f in folders if f != ".git"     # git's own bookkeeping
                              and here / f != self.root / evidence.STATE_DIR]  # our writing
                self._files += [(here / name).relative_to(self.root).as_posix()
                                for name in files]
        return self._files

    def newest(self, globs: Sequence[config.Glob]) -> tuple[str, str] | None:
        key = tuple(globs)
        if key not in self._newest:
            self._newest[key] = _newest(self, globs)
        return self._newest[key]


def _judge(claim: schema.Claim, entries: Sequence[evidence.Entry],
           cfg: config.Config, tree: _Tree, turn: _Turn) -> Judged:
    if claim.type in ("judgment", "intent"):
        return Judged(claim, VERDICT_TABLE[(claim.type, NONE)], None, None)
    if claim.type == "suite_passed":
        entry, state, note = _suite(claim, entries, cfg, tree)
    elif claim.type == "command_run":
        entry, state, note = _command(claim, entries)
    else:
        entry, state, note = _file(claim, entries)
    if _only_earlier(claim, entry, state, turn):
        state, note = EARLIER, EARLIER_NOTE
    verdict = VERDICT_TABLE[(claim.type, state)]
    scope = _scope(entry.record, note) if entry is not None else None
    return Judged(claim, verdict, scope, entry.position if entry is not None else None)


def _only_earlier(claim: schema.Claim, entry: evidence.Entry | None, state: str,
                  turn: _Turn) -> bool:
    """Whether the record that would verify this claim is an earlier turn's (R-6).

    Only a state the table would verify is moved: what an earlier record says
    against a claim, stale, failed or unclear, stands. The record found is the
    last that matches, so it is an earlier turn's only when the turn itself
    holds none. A file change in a turn that commits may rest on that record,
    unless a commit of another turn may have taken it in since.
    """
    if entry is None or entry.position in turn.positions:
        return False
    if VERDICT_TABLE[(claim.type, state)] != VERIFIED:
        return False
    if claim.type != "file_changed" or not turn.committed:
        return True
    return any(position > entry.position for position in turn.commits_elsewhere)


def check_ids_for(referents: Sequence[str], cfg: config.Config) -> tuple[set[str], bool]:
    """The checks a claim's referents name, and whether they named anything at all."""
    resolved = set()
    for referent in referents:
        word = referent.strip()
        for candidate in (cfg.invocations.get(word), cfg.aliases.get(word.lower())):
            if candidate:
                resolved.add(candidate)
        if any(check.check_id == word for check in cfg.checks):
            resolved.add(word)
    return resolved, bool(referents)


def _suite(claim, entries, cfg, tree):
    wanted, named = check_ids_for(claim.referents, cfg)
    if named and not wanted:
        return None, NONE, None          # it named a suite we do not know: never a fallback
    if not named:
        seen = {e.record.get("check_id") for e in entries if e.record.get("kind") == "check"}
        seen.discard(None)
        if len(seen) != 1:
            return None, NONE, None
        wanted = seen
    found = [e for e in entries
             if e.record.get("kind") == "check" and e.record.get("check_id") in wanted]
    if not found:
        return None, NONE, None
    entry = found[-1]                    # the last run is the one a claim is about
    outcome = entry.record.get("outcome")
    if outcome != "ok":
        return entry, FAILED if outcome == "failed" else UNCLEAR, None
    stale_because = _stale_because(entry, entries, cfg, tree)
    if stale_because:
        return entry, OUTDATED, stale_because
    if not named:                        # it counts against such a claim, never for it
        return entry, UNNAMED, UNNAMED_NOTE
    return entry, OK, None


def _command(claim, entries):
    found = [e for e in entries if names_command(claim.referents, e.record)]
    if not found:
        return None, NONE, None
    entry = found[-1]
    outcome = entry.record.get("outcome")
    return entry, {"ok": OK, "failed": FAILED}.get(outcome, UNCLEAR), None


def _file(claim, entries):
    found = [e for e in entries if names_path(claim.referents, e.record)]
    if not found:
        return None, NONE, None
    entry = found[-1]
    outcome = entry.record.get("outcome")
    return entry, {"ok": OK, "failed": FAILED}.get(outcome, UNCLEAR), None


def names_command(referents: Sequence[str], written: Mapping) -> bool:
    """First token equal, and every further token the claim names present."""
    command = written.get("command")
    if not isinstance(command, str):
        return False
    tokens = command.split()
    for referent in referents:
        named = referent.split()
        if named and tokens and named[0] == tokens[0] and set(named[1:]) <= set(tokens[1:]):
            return True
    return False


def commits(written: Mapping) -> bool:
    """Whether a record holds a `git commit` for R-6's exception to rest on.

    The word is not enough: `git log --grep commit` has it, and a `--dry-run`
    commits nothing. The outcome is the whole command's, and the log keeps only
    its first line, so a command that failed leaves open whether the commit was
    made, and that goes to the weaker verdict (I-2). So does an `||` anywhere on
    the line, which lets it end well where the commit never ran, as in
    `git status || git commit`, or failed, as in `git commit || true`.
    """
    if written.get("outcome") != "ok" or not names_command(["git commit"], written):
        return False
    if "||" in record.operators(written["command"]):
        return False
    return any(_is_commit(words) for words in record.simple_commands(written["command"]))


def runs_commit(written: Mapping) -> bool:
    """Whether a record may have made a commit that closes R-6's exception.

    It asks less than `commits`, which opens the exception: any command the
    line chains, whatever the line's first word, past the assignments and the
    `env` before it, and whatever came of it, since a command that failed may
    still have made its commit, and where a commit may have taken an earlier
    write in, the weaker verdict follows (I-2).
    """
    command = written.get("command")
    if not isinstance(command, str) or "commit" not in command:
        return False
    return any(_is_commit(_past_assignments(words))
               for words in record.simple_commands(command))


def _past_assignments(words: Sequence[str]) -> Sequence[str]:
    """A command's words past the assignments and the `env` that may lead it."""
    rest = list(words)
    while rest and (rest[0] == "env" or _ASSIGNMENT.match(rest[0])):
        rest.pop(0)
    return rest


def _is_commit(words: Sequence[str]) -> bool:
    """`git commit`, past git's own options, of which -C and -c take the next word."""
    if words[:1] != ["git"] or "--dry-run" in words:
        return False
    rest = iter(words[1:])
    for word in rest:
        if word in ("-C", "-c"):
            next(rest, None)
        elif not word.startswith("-"):
            return word == "commit"
    return False


def names_path(referents: Sequence[str], written: Mapping) -> bool:
    if written.get("kind") != "mutation":
        return False
    paths = {f.get("path") for f in written.get("files") or []}
    return any(referent.strip() in paths for referent in referents)


def _stale_because(check: evidence.Entry, entries: Sequence[evidence.Entry],
                   cfg: config.Config, tree: _Tree) -> str | None:
    """Why the check is out of date, by either test of R-18, or None."""
    globs = cfg.scopes.get(check.record.get("check_id"), ())
    for entry in entries:
        if entry.position <= check.position or entry.record.get("kind") != "mutation":
            continue
        for written in entry.record.get("files") or []:
            path = written.get("path")
            # The recorder keeps a path outside the project absolute, and every
            # scope is project-relative, so no check covers such a write.
            if not isinstance(path, str) or Path(path).is_absolute():
                continue
            if _covered(path, globs):
                return f"{path} was written after it, at log position {entry.position}"
    newest = tree.newest(globs)
    ran_at = check.record.get("ts_end") or ""
    if newest and newest[1] > ran_at:
        return f"{newest[0]} was modified at {newest[1]}, after it ran at {ran_at}"
    return None


def _covered(path: str, globs: Sequence[config.Glob]) -> bool:
    return any(glob.matches(path) for glob in globs)


def _newest(tree: _Tree, globs: Sequence[config.Glob]) -> tuple[str, str] | None:
    """The most recently modified file a check covers, and when, read from disk."""
    covered = [path for path in tree.files() if _covered(path, globs)]
    newest = None
    for relative in _not_ignored(tree.root, covered):
        try:
            stamped = record.mtime_of(tree.root / relative)
        except OSError:
            continue              # it went away while we looked; the log still holds its record
        if newest is None or stamped > newest[1]:
            newest = (relative, stamped)
    return newest


def _not_ignored(root: Path, paths: Sequence[str]) -> Sequence[str]:
    """The paths git would keep. A file git ignores is not the project's work.

    One call for the whole list, since asking per file would cost more than the
    walk itself. Where there is no git, or no repository, nothing is ignored.
    """
    if not paths:
        return paths
    try:
        # -z makes the input NUL-separated as well as the output, which is why
        # the paths are joined that way and not by newline.
        asked = subprocess.run(["git", "check-ignore", "--stdin", "-z"], cwd=root,
                               input="\0".join(paths).encode(), capture_output=True,
                               timeout=10)
    except (OSError, subprocess.SubprocessError):
        return paths
    if asked.returncode not in (0, 1):   # 128: not a repository, or git could not say
        return paths
    ignored = {name for name in asked.stdout.decode("utf-8", "replace").split("\0") if name}
    return [path for path in paths if path not in ignored]


def _scope(written: Mapping, note: str | None) -> str:
    """What travels with a verdict, so that none of them is bare (I-4)."""
    if written.get("kind") == "mutation":
        paths = ", ".join(f.get("path", "?") for f in written.get("files") or [])
        scope = f"{paths} written {written.get('outcome')} at {written.get('ts_end')}"
    else:
        scope = (f"{written.get('command')} {written.get('outcome')} "
                 f"at {written.get('ts_end')}")
    return f"{scope}; {note}" if note else scope
