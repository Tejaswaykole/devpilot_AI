from app.code_score.models import Severity

RULESET_VERSION = "1.0.0-configurable"
ANALYZER_VERSIONS = {
    "python_ast": "3.14-stdlib",
    "static_rules": RULESET_VERSION,
}

# Configurable weights for the 7 evaluation dimensions (sum = 100.0).
# Applicable evaluated dimensions are normalized to 100 when N/A or unavailable.
DIMENSION_CONFIG: list[dict] = [
    {"id": "code_quality", "name": "Code Quality", "max_score": 20.0},
    {"id": "security", "name": "Security", "max_score": 20.0},
    {"id": "efficiency", "name": "Efficiency", "max_score": 15.0},
    {"id": "testing", "name": "Testing", "max_score": 15.0},
    {"id": "accessibility", "name": "Accessibility", "max_score": 10.0},
    {"id": "google_services", "name": "Google Services", "max_score": 10.0},
    {"id": "problem_alignment", "name": "Problem Statement Alignment", "max_score": 10.0},
]

SEVERITY_DEDUCTIONS: dict[Severity, float] = {
    Severity.CRITICAL: 8.0,
    Severity.HIGH: 5.0,
    Severity.MEDIUM: 2.5,
    Severity.LOW: 1.0,
}
