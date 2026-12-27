from __future__ import annotations

_SEPARATORS = " -_./"


def fuzzy_score(term: str, text: str) -> float | None:
    index = text.find(term)
    if index != -1:
        at_word_start = index == 0 or text[index - 1] in _SEPARATORS
        return 100.0 + (20.0 if at_word_start else 0.0) - index * 0.05

    score = 0.0
    position = 0
    previous = -2
    for character in term:
        found = text.find(character, position)
        if found == -1:
            return None
        if found == previous + 1:
            score += 4.0
        elif found == 0 or text[found - 1] in _SEPARATORS:
            score += 6.0
        score -= (found - position) * 0.05
        previous = found
        position = found + 1
    return score


def rank_text(terms: list[str], primary: str, secondary: str) -> float | None:
    total = 0.0
    for term in terms:
        wide = fuzzy_score(term, secondary)
        if wide is None:
            return None
        narrow = fuzzy_score(term, primary)
        total += wide + (narrow + 15.0 if narrow is not None else 0.0)
    return total
