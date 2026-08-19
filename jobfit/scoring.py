"""The fixed rubric, and validation of the model's scores.json.

Weights are not configurable. An opinionated rubric that can be tuned until
the numbers flatter the reader defeats the point of the tool.
"""

RUBRIC_VERSION = 1

WEIGHTS = {
    "hard_requirements": 0.40,
    "skill_overlap": 0.30,
    "credential_gap": 0.20,
    "logistics": 0.10,
}
DIMENSIONS = tuple(WEIGHTS)

BANDS = ((60, "Worth applying now"), (35, "Reach"), (15, "Long shot"))
APPLY_THRESHOLD = 60


class ScoreError(Exception):
    """scores.json did not satisfy the contract."""


def raw_weighted(dimensions: dict[str, int]) -> float:
    """The unrounded weighted sum.

    `validate` compares against this, never against `weighted`. Dimensions
    of {60, 60, 60, 55} weight to exactly 59.5: `round` returns 60 and the
    entry escapes the mandatory-`path` rule at the precise band edge that
    rule exists to protect. Round-half-up does not help -- 59.5 still
    becomes 60. Only the unrounded value does.
    """
    return sum(WEIGHTS[d] * dimensions[d] for d in DIMENSIONS)


def weighted(dimensions: dict[str, int]) -> int:
    """Collapse the four dimensions into a single 0-100 score, for display."""
    return round(raw_weighted(dimensions))


def band(score: int) -> str:
    for floor, name in BANDS:
        if score >= floor:
            return name
    return "Not viable now"


def validate(doc: dict) -> None:
    """Enforce the scoring contract, naming the offending family on failure."""
    if doc.get("rubric_version") != RUBRIC_VERSION:
        raise ScoreError(
            f"rubric_version is {doc.get('rubric_version')}, expected "
            f"{RUBRIC_VERSION}. Re-score rather than render a mixed report."
        )
    for entry in doc.get("scores", []):
        name = entry.get("family", "<unnamed family>")
        dims = entry.get("dimensions") or {}
        for dimension in DIMENSIONS:
            if dimension not in dims:
                raise ScoreError(f"{name}: missing dimension '{dimension}'")
            value = dims[dimension]
            # bool is an int subclass; True would silently weight as 1.
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise ScoreError(
                    f"{name}: dimension '{dimension}' is "
                    f"{type(value).__name__} {value!r}, expected a number 0-100"
                )
        if not (entry.get("why") or "").strip():
            raise ScoreError(f"{name}: 'why' is empty")
        if raw_weighted(dims) < APPLY_THRESHOLD and not (entry.get("path") or "").strip():
            raise ScoreError(
                f"{name}: scores below {APPLY_THRESHOLD} and has no 'path'. "
                "A score without a next step is the failure this tool exists "
                "to avoid."
            )
