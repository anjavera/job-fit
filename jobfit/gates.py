"""Mechanical screening. Judgment-free, and each rule records why it fired.

These rules are deliberately blunt. They exist to remove the obviously-closed
roles cheaply so judgment is spent only on what survives. Output is named
`survivors`, never `matches` — passing here means "not obviously closed",
not "a fit".
"""
import re
from dataclasses import dataclass, field

SENIORITY_TOKENS = (
    "senior", "sr", "staff", "principal", "lead", "manager", "director",
    "head of", "vp", "vice president", "chief", "architect", "partner",
    "iii", "iv",
)
YEARS_THRESHOLD = 3

_SENIORITY = re.compile(r"\b(" + "|".join(SENIORITY_TOKENS) + r")\b", re.I)
_CLEARANCE = re.compile(r"(security clearance|ts/sci|top secret|polygraph)", re.I)
_DOCTORATE = re.compile(r"(ph\.?d\.?|doctorate)", re.I)
_YEARS = re.compile(r"(\d+)\+?\s*(?:-\s*\d+\s*)?years?", re.I)


@dataclass
class GateResult:
    passed: bool
    reasons: list[str] = field(default_factory=list)


def min_years(text: str) -> int | None:
    """Smallest plausible stated year count, or None.

    Known limitation: a listing quoting several ranges yields the smallest,
    so a junior-sounding aside can mask a senior requirement.
    """
    found = [int(m.group(1)) for m in _YEARS.finditer(text) if int(m.group(1)) <= 25]
    return min(found) if found else None


def evaluate(title: str, description: str, region_eligible: bool,
             has_location: bool = True) -> GateResult:
    """Apply every mechanical rule, collecting the reasons that fired.

    `title` must be the requisition's own raw title, not a normalized family
    key: `_SENIORITY` has to see tokens that live in parentheticals, as in
    "Engineer (Senior)".

    `has_location` separates "this posting lists somewhere you cannot work"
    from "this posting lists nowhere at all". Both fail eligibility, but
    calling the second one `region-ineligible` misdescribes what happened and
    sends the reader looking for a location that was never there.
    """
    reasons: list[str] = []
    if _SENIORITY.search(title):
        reasons.append("seniority-in-title")
    if not has_location:
        reasons.append("no-location-listed")
    elif not region_eligible:
        reasons.append("region-ineligible")
    if _CLEARANCE.search(description):
        reasons.append("clearance-required")
    if _DOCTORATE.search(description):
        reasons.append("doctorate-required")
    years = min_years(description)
    if years is not None and years >= YEARS_THRESHOLD:
        reasons.append(f"{years}+yrs-experience")
    return GateResult(passed=not reasons, reasons=reasons)
