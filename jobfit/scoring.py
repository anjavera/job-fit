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


def weighted(dimensions: dict[str, int]) -> int:
    """Collapse the four dimensions into a single 0-100 score."""
    return round(sum(WEIGHTS[d] * dimensions[d] for d in DIMENSIONS))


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
        if not (entry.get("why") or "").strip():
            raise ScoreError(f"{name}: 'why' is empty")
        if weighted(dims) < APPLY_THRESHOLD and not (entry.get("path") or "").strip():
            raise ScoreError(
                f"{name}: scores below {APPLY_THRESHOLD} and has no 'path'. "
                "A score without a next step is the failure this tool exists "
                "to avoid."
            )
