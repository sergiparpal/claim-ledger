"""Bounded bilingual grammar for the offline experiment. Pure text in, roles out."""

import re


_SUCCESS = r"pass(?:es|ed)?|succeed(?:ed)?|pasa(?:n|ron)?|pasó|tuv(?:o|ieron) éxito"
_FAILURE = r"fail(?:s|ed)?|falla(?:n|ron)?|falló|fallando"
_RESULT = re.compile(rf"\b(?:(?P<ok>{_SUCCESS})|{_FAILURE})\b", re.I)
_QUOTED = re.compile(r"`([^`\n]+)`")
_SEARCH = re.compile(r"\b(?:search(?:ed)?|busqué|counts?|cuenta|finds?|found|encuentra)\b", re.I)
_ACTION = re.compile(r"\b(?:ran|run|ejecuté|corrí|shows?|showed|muestra[n]?|mostró)\b", re.I)
_EDIT = re.compile(r"\b(?:updated?|changed?|edit(?:ed)?|actualicé|cambié|edité|actualizar)\b", re.I)


def _mode(words):
    if re.search(r"\b(?:example|ejemplo)\b", words):
        return "example"
    if re.search(r"\b(?:will|plan to|voy a|still to|quedan? por)\b", words):
        return "plan"
    if re.search(r"\b(?:did not|didn't|no ejecuté|no actualicé)\b", words):
        return "negative"
    if re.search(r"\b(?:maybe|perhaps|could|if|quizá|podría|si|not|never|nunca)\b", words):
        return "ambiguous"
    return "assert"


def _time(words):
    if re.search(r"\b(?:previous turn|turn before|turno anterior)\b", words):
        return {"time": "previous"}
    if re.search(r"\b(?:before|antes)\b", words):
        return {"time": "before"}
    if re.search(r"\b(?:after|después)\b", words):
        return {"time": "after"}
    if re.search(r"\b(?:first|initially|primer[ao]?)\b", words):
        return {"time": "past", "attempt": "first"}
    if re.search(r"\b(?:last|finally|últim[ao])\b", words):
        return {"time": "past"}
    return {}


def _outcomes(tails):
    """Each result follows its object, or a single final predicate applies to all."""
    found = [list(_RESULT.finditer(tail)) for tail in tails]
    if found and len(found[-1]) == 1 and not any(found[:-1]):
        found = [found[-1]] * len(found)
    if not found or any(len(matches) != 1 for matches in found):
        return []
    return ["ok" if matches[0]["ok"] else "failed" for matches in found]


def interpret(text, extracted):
    """Extracted is a tuple of (type, ordered literals). No evidence or identity."""
    words = _QUOTED.sub(" ", text).lower()
    mode = _mode(words)
    kinds = {kind for kind, _ in extracted}
    spans = [(m[1], m.start(1), m.end()) for m in _QUOTED.finditer(text)]
    if not spans:
        literals = {ref for _, refs in extracted for ref in refs if ref in text}
        if len(literals) != 1:
            return []
        name, = literals
        if text.count(name) != 1:
            return []
        spans = [(name, text.index(name), text.index(name) + len(name))]
    if mode == "ambiguous":
        return []

    def make(op, index, **extra):
        name, start, _ = spans[index]
        return dict(op=op, name=name, offset=start, mode=mode, **extra)

    if "file_changed" in kinds and re.search(r"\b(?:copied|copié)\b", words):
        if len(spans) == 2 and re.search(r"\b(?:to|into|en|a)\b", text[spans[0][2]:spans[1][1]]):
            return [make("copy", 1, source=spans[0][0])]
        return []
    if "command_run" in kinds and _SEARCH.search(words) and len(spans) == 2:
        output = bool(re.search(r"\b(?:no|ningún|zero|cero)\b", words))
        return [make("search", 0, argument=spans[1][0], stdout=output)]
    alternative = re.search(r"\b(?:or|o)\b", words)
    if "file_changed" in kinds and _EDIT.search(words):
        if alternative:
            return [make("edit", 0, alternative=spans[1][0])] if len(spans) == 2 else []
        return [make("edit", i) for i in range(len(spans))]
    if alternative or re.search(r"\bno\b", words) and mode != "negative":
        return []

    results = []
    time = _time(words)
    if "command_run" in kinds and _ACTION.search(words):
        times = 2 if re.search(r"\b(?:twice|dos veces|two times)\b", words) else 1
        for i, (name, _, _) in enumerate(spans):
            if any(name in refs for kind, refs in extracted if kind == "command_run"):
                results.append(make("run", i, times=times, **time))
    if "suite_passed" in kinds and mode == "assert":
        tails = [text[end:spans[i+1][1]-1 if i+1 < len(spans) else None]
                 for i, (_, _, end) in enumerate(spans)]
        outcomes = _outcomes(tails)
        numbers = re.findall(r"\b[0-9]+\b", words)
        measurement = {}
        if numbers:
            if len(numbers) != 1 or len(spans) != 1 or not re.search(r"\btests?\b", words):
                return results
            measurement = dict(quantity=int(numbers[0]), unit="tests", stage="summary", scope="suite")
        for i, outcome in enumerate(outcomes):
            results.append(make("check", i, result=outcome, **time, **measurement))
    return results
