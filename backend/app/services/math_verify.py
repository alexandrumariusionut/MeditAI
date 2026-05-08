import re
from dataclasses import dataclass
from enum import Enum

from sympy import sympify
from sympy.core.sympify import SympifyError


class VerifyStatus(str, Enum):
    PASS = "pass"
    FAIL = "fail"
    UNABLE = "unable_to_verify"


@dataclass
class VerifyResult:
    status: VerifyStatus
    details: str = ""


# Matches pure arithmetic: "2 + 3 = 5", "12 * 4 = 48", etc.
_EQUATION_RE = re.compile(r"(?<![a-zA-Z])((?:\d+\s*[\+\-\*/]\s*)*\d+)\s*=\s*((?:\d+\s*[\+\-\*/]\s*)*\d+)")


def verify_math(text: str) -> VerifyResult:
    """Extract arithmetic equations from text and verify them with SymPy.

    Only verifies pure numeric arithmetic. Skips algebraic expressions with variables.
    """
    # Strip LaTeX delimiters
    clean = re.sub(r"\$\$?", "", text)
    matches = _EQUATION_RE.findall(clean)
    if not matches:
        return VerifyResult(status=VerifyStatus.UNABLE, details="No equations found")

    verified_any = False
    for lhs_raw, rhs_raw in matches:
        lhs_str = lhs_raw.strip()
        rhs_str = rhs_raw.strip()

        # Skip if surrounding context contains variables (e.g., "2x + 1 = 9")
        # Check chars before lhs in the clean text for letters
        start_idx = clean.find(lhs_str)
        context_start = max(0, start_idx - 5)
        context_end = min(len(clean), start_idx + len(lhs_str) + len(rhs_str) + 5)
        context = clean[context_start:context_end]
        if re.search(r"[a-zA-Z]", context):
            continue

        try:
            lhs = sympify(lhs_str)
            rhs = sympify(rhs_str)
        except (SympifyError, TypeError):
            continue

        # Skip if sympy parsed it as containing symbols (variables)
        if lhs.free_symbols or rhs.free_symbols:
            continue

        verified_any = True
        if lhs != rhs:
            return VerifyResult(
                status=VerifyStatus.FAIL,
                details=f"Incorrect: {lhs_str} ≠ {rhs_str} (got {lhs} vs {rhs})",
            )

    if not verified_any:
        return VerifyResult(status=VerifyStatus.UNABLE, details="No pure arithmetic found")

    return VerifyResult(status=VerifyStatus.PASS)
