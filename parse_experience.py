"""Parse a single experience requirement, or find one in surrounding text."""

import re

UNITS = r"(?P<unit>years?|yrs?|months?|mos?)"
NUMBER = r"\d+(?:\.\d+)?"
RANGE = re.compile(
    rf"\b(?P<low>{NUMBER})\s*(?:-|–|\bto\b)\s*(?P<high>{NUMBER})\s*{UNITS}\b",
    re.IGNORECASE,
)
AMOUNT = re.compile(
    rf"(?P<up_to>\bup\s+to\s+)?\b(?P<value>{NUMBER})\s*"
    rf"(?P<plus>\+)?\s*{UNITS}(?P<unit_plus>\+)?(?![\w+])",
    re.IGNORECASE,
)
FRESHERS = re.compile(r"^freshers?[.!]?$", re.IGNORECASE)
UNKNOWN = (None, None, None)


def parse_experience(
    text: str | None,
) -> tuple[float | None, float | None, bool | None]:
    """Return minimum years, maximum years, and eligibility at 0–2 years.

    Pass the experience field or an isolated requirement sentence. A bare
    amount is a minimum. Multiple numeric clauses require human review.
    """
    if not text or not text.strip():
        return UNKNOWN
    if FRESHERS.fullmatch(text.strip()):
        return (0.0, 0.0, True)

    ranges = list(RANGE.finditer(text))
    amounts = list(AMOUNT.finditer(RANGE.sub(" ", text)))
    if len(ranges) + len(amounts) != 1:
        return UNKNOWN

    match = (ranges or amounts)[0]
    divisor = 12 if match["unit"].lower().startswith("m") else 1
    if ranges:
        minimum = float(match["low"]) / divisor
        maximum = float(match["high"]) / divisor
        if maximum < minimum:
            return UNKNOWN
    else:
        value = float(match["value"]) / divisor
        if match["up_to"] and (match["plus"] or match["unit_plus"]):
            return UNKNOWN
        minimum, maximum = (0.0, value) if match["up_to"] else (value, None)

    return (minimum, maximum, minimum <= 2)
