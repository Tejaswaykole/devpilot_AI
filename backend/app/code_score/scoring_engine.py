from datetime import datetime, timezone
import json
import re
import uuid
from fastapi import HTTPException, status

from app.code_score.models import (
    CodeScoreFinding,
    CodeScoreReport,
    CodeScoreRequest,
    DimensionScore,
    DimensionStatus,
    EvaluationMode,
    Severity,
)
from app.code_score.rules import ANALYZER_VERSIONS, DIMENSION_CONFIG, RULESET_VERSION, SEVERITY_DEDUCTIONS
from app.core.config import settings
from app.services.code_intelligence import analyze_source_file
from app.services.context_engine import build_context_package, is_excluded_path
from app.services.groq_client import groq_client
from app.services.storage import storage_service

_SECRET_RE = re.compile(r'(?:api_key|secret|password|token)\s*=\s*["\'][^"\']{8,}["\']', re.IGNORECASE)
_EVAL_RE = re.compile(r'\b(?:eval|exec)\s*\(')


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _collect_files(owner_id: str, project_id: str, access_token: str | None) -> list[dict]:
    storage_service.get_project(owner_id, project_id, access_token=access_token)
    tree = storage_service.get_project_tree(owner_id, project_id, access_token=access_token)
    out: list[dict] = []

    def _walk(nodes: list) -> None:
        for n in nodes:
            if not n.is_folder and not is_excluded_path(n.path):
                f = storage_service.get_file(owner_id, project_id, n.id, access_token=access_token)
                out.append({"id": f.id, "path": f.path, "name": f.name, "content": f.content})
            if n.children:
                _walk(n.children)

    _walk(tree)
    return out


class CodeScoreEngine:
    def __init__(self) -> None:
        self._history: dict[str, list[CodeScoreReport]] = {}

    def reset(self) -> None:
        self._history.clear()

    def list_history(self, owner_id: str, project_id: str) -> list[CodeScoreReport]:
        return [r for r in self._history.get(project_id, []) if r.owner_id == owner_id]

    def evaluate_static(
        self,
        owner_id: str,
        payload: CodeScoreRequest,
        access_token: str | None = None,
    ) -> CodeScoreReport:
        files = _collect_files(owner_id, payload.project_id, access_token)
        findings: list[CodeScoreFinding] = []
        seen_keys: set[tuple] = set()

        def _add(f: CodeScoreFinding) -> None:
            key = (f.dimension, f.file_path, f.line, f.rule_id)
            if key not in seen_keys:
                seen_keys.add(key)
                findings.append(f)

        has_html = any(f["name"].lower().endswith((".html", ".htm", ".tsx", ".jsx")) for f in files)
        has_tests = any("test" in f["path"].lower() for f in files)
        has_google = any("google" in f["content"].lower() or "googleapis" in f["content"].lower() for f in files)

        for f in files:
            path = f["path"]
            content = f["content"]
            lines = content.splitlines()

            if path.lower().endswith(".py"):
                analysis = analyze_source_file(path, content, "python")
                for syn in analysis.syntax_issues:
                    _add(
                        CodeScoreFinding(
                            rule_id="PY_SYNTAX",
                            dimension="code_quality",
                            severity=Severity.CRITICAL,
                            file_path=path,
                            line=syn.line,
                            message=f"Python SyntaxError: {syn.message}",
                            recommendation="Fix the syntax error so the module can be parsed.",
                        )
                    )

            for idx, line in enumerate(lines, start=1):
                if _SECRET_RE.search(line):
                    _add(
                        CodeScoreFinding(
                            rule_id="SEC_HARDCODED_SECRET",
                            dimension="security",
                            severity=Severity.CRITICAL,
                            file_path=path,
                            line=idx,
                            message="Potential hardcoded secret or credential detected.",
                            recommendation="Move secrets to environment variables (.env).",
                        )
                    )
                if _EVAL_RE.search(line):
                    _add(
                        CodeScoreFinding(
                            rule_id="SEC_DYNAMIC_EXEC",
                            dimension="security",
                            severity=Severity.HIGH,
                            file_path=path,
                            line=idx,
                            message="Use of eval()/exec() detected.",
                            recommendation="Avoid dynamic code execution on untrusted input.",
                        )
                    )
                if "TODO" in line or "FIXME" in line:
                    _add(
                        CodeScoreFinding(
                            rule_id="QUAL_TODO",
                            dimension="code_quality",
                            severity=Severity.LOW,
                            file_path=path,
                            line=idx,
                            message="Unresolved TODO/FIXME comment.",
                            recommendation="Resolve or track the pending work item.",
                        )
                    )
                if has_html and "<img" in line.lower() and "alt=" not in line.lower():
                    _add(
                        CodeScoreFinding(
                            rule_id="A11Y_IMG_ALT",
                            dimension="accessibility",
                            severity=Severity.MEDIUM,
                            file_path=path,
                            line=idx,
                            message="<img> tag missing alt attribute.",
                            recommendation="Add a descriptive alt attribute for screen readers.",
                        )
                    )

        if not has_tests and files:
            _add(
                CodeScoreFinding(
                    rule_id="TEST_MISSING",
                    dimension="testing",
                    severity=Severity.HIGH,
                    file_path=files[0]["path"],
                    line=1,
                    message="No test files discovered in the project.",
                    recommendation="Add unit tests under a tests/ directory.",
                )
            )

        dimensions: list[DimensionScore] = []
        total_earned = 0.0
        total_possible = 0.0

        for cfg in DIMENSION_CONFIG:
            dim_id = cfg["id"]
            max_s = cfg["max_score"]
            dim_findings = [x for x in findings if x.dimension == dim_id]

            if dim_id == "accessibility" and not has_html:
                dimensions.append(
                    DimensionScore(
                        id=dim_id,
                        name=cfg["name"],
                        status=DimensionStatus.NOT_APPLICABLE,
                        score=0.0,
                        max_score=max_s,
                    )
                )
                continue
            if dim_id == "google_services" and not has_google:
                dimensions.append(
                    DimensionScore(
                        id=dim_id,
                        name=cfg["name"],
                        status=DimensionStatus.NOT_APPLICABLE,
                        score=0.0,
                        max_score=max_s,
                    )
                )
                continue
            if dim_id == "problem_alignment" and not (payload.problem_statement and payload.problem_statement.strip()):
                dimensions.append(
                    DimensionScore(
                        id=dim_id,
                        name=cfg["name"],
                        status=DimensionStatus.UNAVAILABLE,
                        score=0.0,
                        max_score=max_s,
                    )
                )
                continue

            deduction = sum(SEVERITY_DEDUCTIONS[x.severity] for x in dim_findings)
            score = max(0.0, round(max_s - deduction, 2))
            total_earned += score
            total_possible += max_s
            dimensions.append(
                DimensionScore(
                    id=dim_id,
                    name=cfg["name"],
                    status=DimensionStatus.EVALUATED,
                    score=score,
                    max_score=max_s,
                    findings_count=len(dim_findings),
                    positive_observations=["No issues detected"] if not dim_findings else [],
                )
            )

        overall = round((total_earned / total_possible) * 100.0, 1) if total_possible > 0 else 0.0
        report = CodeScoreReport(
            evaluation_id=str(uuid.uuid4()),
            project_id=payload.project_id,
            owner_id=owner_id,
            mode=EvaluationMode.STATIC,
            overall_score=overall,
            ruleset_version=RULESET_VERSION,
            analyzer_versions=ANALYZER_VERSIONS,
            model_name=None,
            dimensions=dimensions,
            findings=findings,
            created_at=_now(),
        )
        self._history.setdefault(payload.project_id, []).insert(0, report)
        return report

    async def evaluate_ai_assisted(
        self,
        owner_id: str,
        payload: CodeScoreRequest,
        access_token: str | None = None,
    ) -> CodeScoreReport:
        static_baseline = self.evaluate_static(owner_id, payload, access_token=access_token)
        ctx = build_context_package(
            owner_id=owner_id,
            project_id=payload.project_id,
            query=payload.problem_statement or "Evaluate code quality, security, efficiency, and architecture",
            access_token=access_token,
        )
        system_prompt = (
            "You are DevPilot AI Code Evaluator. Return ONLY valid JSON: "
            '{"overall_score": 0-100, "findings": [{"rule_id": "AI_...", "dimension": "code_quality|security|efficiency|testing|accessibility|google_services|problem_alignment", '
            '"severity": "critical|high|medium|low", "file_path": "...", "line": 1, "message": "...", "recommendation": "...", "confidence": "high|medium|low"}]}. '
            f"Never invent files.\n\n{ctx.context_text}"
        )
        res = await groq_client.chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": "Evaluate this project."},
            ]
        )
        try:
            raw = res["content"].strip()
            s, e = raw.find("{"), raw.rfind("}")
            if s != -1 and e != -1 and e > s:
                raw = raw[s : e + 1]
            parsed = json.loads(raw)
            ai_findings = [CodeScoreFinding(**f) for f in parsed.get("findings", [])]
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"AI evaluation returned invalid schema: {exc}",
            )

        # Recompute dimension scores and overall_score from static baseline + AI findings
        # so the overall score always matches the displayed sub-scores.
        dimensions: list[DimensionScore] = []
        total_earned = 0.0
        total_possible = 0.0
        for dim in static_baseline.dimensions:
            if dim.status != DimensionStatus.EVALUATED:
                dimensions.append(dim.model_copy())
                continue
            dim_ai_findings = [f for f in ai_findings if f.dimension == dim.id]
            ai_deduction = sum(SEVERITY_DEDUCTIONS[f.severity] for f in dim_ai_findings)
            new_score = max(0.0, round(dim.score - ai_deduction, 2))
            total_earned += new_score
            total_possible += dim.max_score
            dimensions.append(
                dim.model_copy(
                    update={
                        "score": new_score,
                        "findings_count": dim.findings_count + len(dim_ai_findings),
                        "positive_observations": (
                            ["No issues detected"]
                            if (dim.findings_count + len(dim_ai_findings)) == 0
                            else []
                        ),
                    }
                )
            )

        overall = round((total_earned / total_possible) * 100.0, 1) if total_possible > 0 else 0.0

        report = CodeScoreReport(
            evaluation_id=str(uuid.uuid4()),
            project_id=payload.project_id,
            owner_id=owner_id,
            mode=EvaluationMode.AI_ASSISTED,
            overall_score=overall,
            ruleset_version=RULESET_VERSION,
            analyzer_versions=ANALYZER_VERSIONS,
            model_name=res.get("model", settings.groq_default_model),
            dimensions=dimensions,
            findings=ai_findings,
            created_at=_now(),
        )
        self._history.setdefault(payload.project_id, []).insert(0, report)
        return report


code_score_engine = CodeScoreEngine()
