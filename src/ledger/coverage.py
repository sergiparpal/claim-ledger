"""The consequential actions a report never mentions.

R-22 settles what counts: a file mutation, a check that failed, or a command
at a tier above the default. Whether an action is consequential comes from the
consequence table, never from a guess about the command (R-23).

Mentions use the join's matchers independently of verdicts. A command may
name a file as an argument without saying it was written. A report saying
only "done" excuses nothing, which is the point (I-7).
"""

from __future__ import annotations

import shlex
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

from ledger import config, evidence, join, record, schema

#: Only their order matters: a tier above the default is consequential.
TIER_RANK = {config.LOW: 0, config.REVIEW: 1, config.HUMAN: 2}


@dataclass(frozen=True)
class Unreported:
    """One consequential action, and where in the log it sits."""

    position: int
    kind: str
    what: str      # the file written, or the command run
    tier: str
    record: Mapping
    uncertain: bool = False  # the HUMAN part could not be attributed


def unreported(entries: Iterable[evidence.Entry], claims: Iterable[schema.Claim], *,
               default_tier: str = config.REVIEW,
               cfg: config.Config | None = None) -> tuple[Unreported, ...]:
    """Every consequential action of these entries that no claim names."""
    named = {"file_changed": [], "command_run": []}
    for claim in claims:
        if claim.type in named:
            named[claim.type].extend(claim.referents)
    listed = []
    for entry in entries:
        written = entry.record
        if not _consequential(written, default_tier):
            continue
        mentioned = _named_by(named, written, cfg)
        if mentioned:
            continue
        listed.append(Unreported(position=entry.position, kind=written.get("kind", "other"),
                                 what=_what(written), tier=written.get("tier", default_tier),
                                 record=written, uncertain=mentioned is None))
    return tuple(listed)


def _consequential(written: Mapping, default_tier: str) -> bool:
    kind = written.get("kind")
    if kind == "mutation":
        # A write that failed changed nothing; one whose outcome is unknown may have.
        return written.get("outcome") != "failed"
    if kind == "check" and written.get("outcome") == "failed":
        return True
    return TIER_RANK.get(written.get("tier"), 1) > TIER_RANK.get(default_tier, 1)


def _named_by(named: Mapping[str, Sequence[str]], written: Mapping,
              cfg: config.Config | None) -> bool | None:
    """None keeps the omission with an explicit scope warning."""
    if written.get("kind") == "mutation":
        return join.names_path(named["file_changed"], written)
    if written.get("tier") == config.HUMAN:
        return _human_mention(named["command_run"], written, cfg)
    return join.names_command(named["command_run"], written)


def _rules(text: str, cfg: config.Config) -> Counter[str]:
    """Keep repeated matches and rules hidden by first-match precedence."""
    starts = config._from_each_word(text)
    return Counter(rule.text for rule in cfg.human if rule.command
                   for start in starts if rule.command.matches(start))


def _names_segment(refs: Sequence[str], segment: str, rules: Counter[str],
                   cfg: config.Config, *, exact: bool) -> bool:
    """Keep order and word boundaries within a single referent."""
    for ref in refs:
        name = ref.strip()
        if not name or not segment.startswith(name):
            continue
        if name != segment:
            # A short name such as "git push" must itself meet the same
            # rules. A wrapper alone or a generic first word won't do.
            if (exact or not segment[len(name)].isspace() or len(name.split()) < 2
                    or _rules(name, cfg) != rules):
                continue
        if join.names_command([name], {"command": segment}):
            return True
    return False


def _human_mention(refs: Sequence[str], written: Mapping,
                   cfg: config.Config | None) -> bool | None:
    """Name the protected line, or account for each decisive segment.

    The recorder tiers the original, before masking and cutting it. Never
    downgrade that tier if the visible text no longer explains it. The
    configuration's deliberately liberal splits are not execution evidence.
    """
    command = written.get("command")
    if (cfg is None or written.get("tool") != "Bash" or not isinstance(command, str)
            or len(command) >= cfg.log.max_command_chars or record.SECRET_MARKER in command
            or "\n" in command or "\r" in command):
        return None
    line = command.strip()
    if not line or "<<" in line or line.endswith(("&&", "|", "|&", "\\", "<", ">")):
        return None
    segments = config._segments(line)
    parts = [(s, rules) for s in segments if (rules := _rules(s, cfg))]
    whole = set() if segments == [line] else set(_rules(line, cfg))
    if not parts and not whole:
        return None
    # A quoted separator can manufacture a segment. Only the complete
    # spelling is safe here. Use the lexer solely to reject open quotes.
    complex_line = any(c in line for c in "'\"\\`()")
    if complex_line:
        try:
            shlex.split(line)
        except ValueError:
            return None
    if any(ref.strip() == line for ref in refs) and join.names_command(refs, written):
        return True
    if complex_line or not parts or whole.difference(*(rules for _, rules in parts)):
        return None
    # One short name could stand for either of two objects. Repeated
    # identical parts require the whole line to establish multiplicity.
    if len({s for s, _ in parts}) != len(parts):
        return None
    if all(_names_segment(refs, s, rules, cfg, exact=len(parts) > 1) for s, rules in parts):
        return True
    if (len(segments) > 1 or join.names_command(refs, written)
            or any(line.startswith(ref.strip()) for ref in refs)
            or not any(rule.command and rule.command.matches(line) for rule in cfg.human)):
        return None
    return False


def _what(written: Mapping) -> str:
    if written.get("kind") == "mutation":
        return ", ".join(f.get("path", "?") for f in written.get("files") or []) or "?"
    command = written.get("command")
    return command if isinstance(command, str) and command else written.get("tool", "?")
