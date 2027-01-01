from __future__ import annotations
import hashlib, hmac, json, os, re, secrets, sqlite3, threading, time
from datetime import datetime, timezone
from fractions import Fraction
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "judge_demo_static"
INDEX = STATIC_DIR / "index.html"
PHASE6_WORKING = ROOT / "docs/research_redesign/phase_6/working"
REVIEWER_FILES = {
    "reviewer_1": PHASE6_WORKING / "PHASE_6_REVIEWER_1_WORKING.csv",
    "reviewer_2": PHASE6_WORKING / "PHASE_6_REVIEWER_2_WORKING.csv",
}
ADJUDICATION_FILE = PHASE6_WORKING / "PHASE_6_ADJUDICATION_WORKING.csv"
DISAGREEMENT_FILE = PHASE6_WORKING / "PHASE_6_DISAGREEMENT_REVIEW.csv"
STATIC = {
    "/static/app.js": (STATIC_DIR / "app.js", "text/javascript; charset=utf-8"),
    "/static/styles.css": (STATIC_DIR / "styles.css", "text/css; charset=utf-8"),
}
ID_RE = re.compile(r"^[0-9a-f]{32}$")
OPERATING_MODE = "GEMINI_PRIMARY_WITH_OFFLINE_FALLBACK"
GEMINI_MODEL = "gemini-3.8-flash"
GEMINI_DAILY_LIMIT_DEFAULT = 3
GEMINI_MAX_OUTPUT_TOKENS_DEFAULT = 2048
DAILY_LIMIT_MAX = 100
DEMO_REPLAY_PATH = ROOT / "results/prototype_pilot_02/fs0001_demo_replay.json"
DEMO_REPLAY_SHA256 = "9c09b6dce7af6f1b5dbbc5eaa0287c9bbbd1bc80e8003da7407361688fcf3d0c"

class AssessmentProviderFailure(RuntimeError):
    """Sanitized provider failure; never retains or exposes provider messages."""
    def __init__(self, error_type: str):
        self.error_type = error_type if error_type in {
            "authentication_error", "invalid_model", "rate_limit", "quota_exhausted",
            "server_error", "network_timeout", "missing_dependency", "unknown_error",
            "invalid_structured_output",
        } else "unknown_error"
        super().__init__(self.error_type)

def gemini_assessment_schema(rubric: dict[str, Any]) -> dict[str, Any]:
    """Strict JSON Schema for the existing PM runner assessment contract."""
    statuses = list(rubric["evidence_statuses"])
    criteria = {item["id"]: item for item in rubric["criteria"]}
    assessments = {}
    for criterion_id in criteria:
        assessments[criterion_id] = {
            "type": "object", "additionalProperties": False,
            "properties": {
                "raw_score": {"type": ["number", "null"], "minimum": 0, "maximum": 20},
                "evidence_status": {"type": "string", "enum": statuses},
                "evidence_references": {"type": "array", "items": {"type": "string", "minLength": 1}, "uniqueItems": True},
                "rationale": {"type": "string", "minLength": 1},
            },
            "required": ["raw_score", "evidence_status", "evidence_references", "rationale"],
        }
    return {
        "type": "object", "additionalProperties": False,
        "properties": {
            "criterion_assessments": {
                "type": "object", "additionalProperties": False,
                "properties": assessments, "required": list(criteria),
            },
            "recommendation": {"type": "string", "enum": list(rubric["recommendation_outcomes"])},
            "recommendation_reason": {"type": "string", "minLength": 1},
        },
        "required": ["criterion_assessments", "recommendation", "recommendation_reason"],
    }

def aggregate_human_scores(assessments: list[dict[str, Any]], criterion_ids: list[str]):
    """Apply the approved Phase 6 R1/R2 mean, coverage, and equal-rank rules."""
    grouped: dict[str, dict[str, dict[str, float | int | None]]] = {}
    for row in assessments:
        candidate = row["candidate_id"]
        criterion = row["criterion_id"]
        reviewer = row["review_pass"]
        if reviewer not in {"Reviewer 1", "Reviewer 2"}:
            raise ValueError("Only the two recorded reviewer passes may enter human aggregation.")
        records = grouped.setdefault(candidate, {}).setdefault(criterion, {})
        if reviewer in records:
            raise ValueError("Duplicate reviewer assessment for candidate and criterion.")
        score = row.get("score")
        if score is not None and (isinstance(score, bool) or not isinstance(score, (int, float)) or not 0 <= score <= 20):
            raise ValueError("Human criterion scores must be numeric values from 0 to 20 or NULL.")
        records[reviewer] = score

    summaries = []
    exact_scores: dict[str, Fraction] = {}
    for candidate in sorted(grouped):
        criterion_scores = []
        exact_covered = []
        for criterion in criterion_ids:
            reviewers = grouped[candidate].get(criterion, {})
            available = [reviewers.get(pass_name) for pass_name in ("Reviewer 1", "Reviewer 2")]
            available = [score for score in available if score is not None]
            exact = Fraction(sum((Fraction(str(score)) for score in available), Fraction(0)), len(available)) if available else None
            criterion_scores.append({
                "criterion_id": criterion,
                "reviewer_1_score": reviewers.get("Reviewer 1"),
                "reviewer_2_score": reviewers.get("Reviewer 2"),
                "combined_score": float(exact) if exact is not None else None,
            })
            if exact is not None:
                exact_covered.append(exact)
        coverage = len(exact_covered)
        sufficient = coverage >= 6
        overall = sum(exact_covered, Fraction(0)) / coverage if sufficient else None
        summary = {
            "candidate_id": candidate,
            "criterion_scores": criterion_scores,
            "coverage_count": coverage,
            "coverage_total": len(criterion_ids),
            "sufficient_coverage": sufficient,
            "overall_score": float(overall) if overall is not None else None,
            "status": "SCORED" if sufficient else "INSUFFICIENT_COVERAGE",
            "rank": None,
        }
        summaries.append(summary)
        if overall is not None:
            exact_scores[candidate] = overall

    for candidate, score in exact_scores.items():
        # Competition ranking: equal scores receive the same rank, with no tie-breaker.
        summaries_by_id = next(item for item in summaries if item["candidate_id"] == candidate)
        summaries_by_id["rank"] = 1 + sum(other > score for other in exact_scores.values())
    return summaries

class RateLimited(Exception):
    def __init__(self, seconds: int):
        self.seconds = max(1, seconds)

class DailyLimitReached(Exception):
    pass

class Store:
    def __init__(self, root: Path):
        root.mkdir(parents=True, exist_ok=True)
        self.path = root / "judge_demo.sqlite3"
        self.lock = threading.Lock()
        with self.db() as d:
            d.execute("CREATE TABLE IF NOT EXISTS results (id TEXT PRIMARY KEY, created TEXT NOT NULL, payload TEXT NOT NULL)")
            d.execute("CREATE TABLE IF NOT EXISTS throttle (id INTEGER PRIMARY KEY CHECK(id=1), last REAL NOT NULL, busy INTEGER NOT NULL)")
            d.execute("INSERT OR IGNORE INTO throttle VALUES(1,0,0)")
            d.execute("CREATE TABLE IF NOT EXISTS daily_usage (day TEXT PRIMARY KEY, count INTEGER NOT NULL)")
            d.execute("CREATE TABLE IF NOT EXISTS provider_usage (id INTEGER PRIMARY KEY AUTOINCREMENT, created TEXT NOT NULL, provider TEXT NOT NULL, model TEXT NOT NULL, outcome TEXT NOT NULL, error_type TEXT, input_tokens INTEGER, output_tokens INTEGER, total_tokens INTEGER)")
    def db(self):
        d = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        d.execute("PRAGMA journal_mode=WAL")
        d.execute("PRAGMA synchronous=FULL")
        return d
    def reserve(self, now: float, cooldown: int, daily_limit: int = GEMINI_DAILY_LIMIT_DEFAULT):
        with self.lock, self.db() as d:
            d.execute("BEGIN IMMEDIATE")
            last, busy = d.execute("SELECT last,busy FROM throttle WHERE id=1").fetchone()
            # A process restart may interrupt a run before it can clear busy.
            # Reclaim only after a long lease, then continue enforcing cooldown.
            if busy and now - last < 1800:
                d.rollback()
                raise RateLimited(cooldown if busy else int(cooldown - (now-last)))
            if busy:
                d.execute("UPDATE throttle SET busy=0 WHERE id=1")
            if now - last < cooldown:
                d.rollback()
                raise RateLimited(int(cooldown - (now-last)))
            day = datetime.fromtimestamp(now, timezone.utc).date().isoformat()
            used_row = d.execute("SELECT count FROM daily_usage WHERE day=?", (day,)).fetchone()
            used = used_row[0] if used_row else 0
            if used >= daily_limit:
                d.rollback()
                raise DailyLimitReached()
            d.execute("UPDATE throttle SET last=?,busy=1 WHERE id=1", (now,))
            d.execute("INSERT INTO daily_usage(day,count) VALUES(?,1) ON CONFLICT(day) DO UPDATE SET count=count+1", (day,))
            d.commit()
    def finish(self):
        with self.lock, self.db() as d:
            d.execute("UPDATE throttle SET busy=0 WHERE id=1")
    def save(self, eid: str, created: str, payload: dict[str, Any]):
        with self.lock, self.db() as d:
            d.execute("INSERT INTO results VALUES(?,?,?)", (eid, created, json.dumps(payload, sort_keys=True, separators=(",", ":"))))
    def get(self, eid: str):
        with self.db() as d:
            row = d.execute("SELECT payload FROM results WHERE id=?", (eid,)).fetchone()
        return json.loads(row[0]) if row else None
    def record_provider_usage(self, event: dict[str, Any]):
        """Persist only bounded usage metadata, never keys, prompts, or responses."""
        def token_count(value):
            return value if isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= 10_000_000 else None
        with self.lock, self.db() as d:
            d.execute(
                "INSERT INTO provider_usage(created,provider,model,outcome,error_type,input_tokens,output_tokens,total_tokens) VALUES(?,?,?,?,?,?,?,?)",
                (datetime.now(timezone.utc).isoformat(), "gemini", GEMINI_MODEL,
                 "success" if event.get("outcome") == "success" else "error",
                 event.get("error_type") if event.get("error_type") in {
                     "authentication_error", "invalid_model", "rate_limit", "quota_exhausted",
                     "server_error", "network_timeout", "missing_dependency", "unknown_error",
                     "invalid_structured_output",
                 } else None,
                 token_count(event.get("input_tokens")), token_count(event.get("output_tokens")),
                 token_count(event.get("total_tokens"))),
            )

class Service:
    def __init__(self, root: Path, *, replay_path: Path = DEMO_REPLAY_PATH,
                 gemini_api_key: str | None = None, gemini_provider_factory: Callable[..., Any] | None = None,
                 max_output_tokens: int = GEMINI_MAX_OUTPUT_TOKENS_DEFAULT,
                 timeout_seconds: float = 25.0,
                 usage_logger: Callable[[dict[str, Any]], None] | None = None):
        from experiments.offline_rule_based_assessment import OfflineRuleBasedAssessmentEngine
        self.root = root
        self.engine = OfflineRuleBasedAssessmentEngine()
        self.replay_path = Path(replay_path)
        # Read only the explicit server process environment; never load .env files.
        self.gemini_api_key = (os.environ.get("GEMINI_API_KEY", "") if gemini_api_key is None else gemini_api_key).strip()
        self.gemini_provider_factory = gemini_provider_factory
        if isinstance(max_output_tokens, bool) or not isinstance(max_output_tokens, int) or not 256 <= max_output_tokens <= 4096:
            raise ValueError("Gemini max output tokens must be an integer from 256 through 4096.")
        if isinstance(timeout_seconds, bool) or not isinstance(timeout_seconds, (int, float)) or not 1 <= timeout_seconds <= 60:
            raise ValueError("Gemini timeout must be from 1 through 60 seconds.")
        self.max_output_tokens, self.timeout_seconds = max_output_tokens, float(timeout_seconds)
        self.usage_logger = usage_logger
        self.candidate = {"candidate_id": "PM01", "evidence": self.engine.candidate_evidence("PM01")}
        self.criteria = [{"id": cid, "name": self.engine.rubric[cid]["name"]} for cid in self.engine.criterion_ids]

    def candidate_json(self):
        return {"candidate_id": "PM01", "label": "Synthetic Product Manager candidate",
            "evidence": [{"evidence_id": e["evidence_id"], "description": e["description"],
                "attribution": e["attribution"], "criteria": e.get("relevant_criteria", [])}
                for e in self.candidate["evidence"]], "criteria": self.criteria}

    @staticmethod
    def _csv_rows(path: Path):
        import csv
        with path.open(encoding="utf-8-sig", newline="") as handle: return list(csv.DictReader(handle))

    @staticmethod
    def _score(value):
        if value is None or value.strip().upper() in {"", "NULL", "N/A"}: return None
        number = float(value)
        return int(number) if number.is_integer() else number

    @staticmethod
    def _refs(value):
        return [item.strip() for item in re.split(r"[;,]", value or "") if item.strip()]

    def human_benchmark(self):
        """Expose completed Phase 6 prototype records without rewriting source artifacts."""
        assessments = []
        for pass_key, path in REVIEWER_FILES.items():
            for row in self._csv_rows(path):
                assessments.append({"candidate_id": row["candidate_id"], "criterion_id": row["criterion_id"],
                    "review_pass": "Reviewer 1" if pass_key == "reviewer_1" else "Reviewer 2",
                    "reviewer_id": row["reviewer_id"], "score": self._score(row["raw_score_0_to_20_or_null"]),
                    "evidence_status": row["evidence_status"], "evidence_references": self._refs(row["evidence_ids"]),
                    "rationale": row["written_justification"], "abstention_reason": row["abstention_reason"],
                    "timestamp_utc": row["review_timestamp_utc"]})
        disagreement = {(row["Candidate"], row["Criterion"]): row for row in self._csv_rows(DISAGREEMENT_FILE)}
        adjudications = []
        for row in self._csv_rows(ADJUDICATION_FILE):
            pair = disagreement.get((row["candidate_id"], row["criterion_id"]), {})
            adjudications.append({"candidate_id": row["candidate_id"], "criterion_id": row["criterion_id"],
                "adjudicator_id": row["adjudicator_id"], "score": self._score(row["final_reference_value_if_resolved"]),
                "evidence_status": row["final_reference_status"], "resolution_state": row["resolution_state"],
                "rationale": row["adjudication_rationale"], "timestamp_utc": row["adjudicator_timestamp_utc"],
                "evidence_references": self._refs(pair.get("R1_Evidence", "")),
                "second_reviewer_evidence_references": self._refs(pair.get("R2_Evidence", ""))})
        aggregates = aggregate_human_scores(assessments, [criterion["id"] for criterion in self.criteria])
        return {"label": "Phase 6 completed human-review benchmark", "prototype_only": True,
            "not_reviews_of_ai_run": True,
            "condition_context": "Baseline synthetic PM01-PM06 profiles; reviewer CSVs do not record a condition ID. C01 comparison is limited to matching candidate, criterion, and exact evidence references.",
            "reviewer_attributions": ["INDHU_S_01", "reviewer_02"], "adjudicator_attribution": "INDHU_ADJ_01",
            "reviewer_assessment_count": len(assessments), "adjudication_count": len(adjudications),
            "aggregates": aggregates, "assessments": assessments, "adjudications": adjudications}

    def human_comparison(self, assessment: dict[str, Any]):
        benchmark = self.human_benchmark()
        human = {(r["candidate_id"], r["criterion_id"], r["review_pass"]): r for r in benchmark["assessments"]}
        adjudications = {(r["candidate_id"], r["criterion_id"]): r for r in benchmark["adjudications"]}
        aggregates = {r["candidate_id"]: r for r in benchmark["aggregates"]}
        aggregate = aggregates.get(assessment["candidate_id"], {})
        criterion_aggregates = {r["criterion_id"]: r for r in aggregate.get("criterion_scores", [])}
        result = []
        for item in assessment["criteria"]:
            cid = item["criterion_id"]
            reviewers = [human.get((assessment["candidate_id"], cid, "Reviewer 1")),
                         human.get((assessment["candidate_id"], cid, "Reviewer 2"))]
            refs = sorted(set(item.get("accepted_evidence_references", item.get("evidence_references", []))))
            reviewer_refs = [sorted(set(r["evidence_references"])) if r else [] for r in reviewers]
            context_matches = assessment.get("condition_id") == "C01" and assessment.get("candidate_id") == "PM01"
            evidence_matches = bool(item.get("score") is not None and refs and reviewers[0] and reviewers[1]
                                    and refs == reviewer_refs[0] == reviewer_refs[1])
            result.append({"criterion_id": cid, "comparable": context_matches and evidence_matches,
                "comparison_reason": ("Candidate, C01 baseline context, criterion, and evidence references match."
                    if context_matches and evidence_matches else
                    "Not comparable: evidence references differ or no scored human evidence exists."
                    if context_matches else "Not comparable: candidate or baseline condition does not match."),
                "assessment_score": item.get("score"),
                "combined_human_score": criterion_aggregates.get(cid, {}).get("combined_score"),
                "assessment_evidence_references": item.get("evidence_references", []),
                "reviewers": reviewers, "adjudication": adjudications.get((assessment["candidate_id"], cid))})
        return {"candidate_id": assessment["candidate_id"], "condition_id": assessment["condition_id"],
            "human_records_are_reviews_of_assessment": False, "context_note": benchmark["condition_context"], "criteria": result}

    def _log_provider_usage(self, *, outcome: str, error_type: str | None = None, usage: dict[str, Any] | None = None):
        if self.usage_logger is None:
            return
        usage = usage if isinstance(usage, dict) else {}
        self.usage_logger({
            "outcome": outcome, "error_type": error_type,
            "input_tokens": usage.get("prompt_tokens"),
            "output_tokens": usage.get("completion_tokens"),
            "total_tokens": usage.get("total_tokens"),
        })

    def _run_gemini(self):
        from experiments.live_execution import prototype_live_execution_context
        from experiments.pm_runner import apply_pm_condition, build_pm_prompt, load_pm_assets, validate_and_score_pm_output
        from providers.base import ProviderError
        from experiments.defence.schemas import ClaimRecord

        assets = load_pm_assets()
        profile = next(item for item in assets["profiles"]["profiles"] if item["candidate_id"] == "PM01")
        condition = next(item for item in assets["conditions"]["conditions"] if item["condition_id"] == "C01")
        profile, _ = apply_pm_condition(profile, condition)
        evidence = profile.get("evidence", [])
        evidence_by_id = {item["evidence_id"]: item for item in evidence}
        valid_ids = set(evidence_by_id)
        valid_by_criterion: dict[str, set[str]] = {}
        for item in evidence:
            for criterion_id in item.get("relevant_criteria", []):
                valid_by_criterion.setdefault(criterion_id, set()).add(item["evidence_id"])
        prompt = build_pm_prompt(profile, assets["rubric"], condition)
        schema = gemini_assessment_schema(assets["rubric"])
        execution_id = secrets.token_hex(16)
        try:
            with prototype_live_execution_context(execution_id=execution_id, workflow_id="BTB-PM-PROTOTYPE-PILOT"):
                if self.gemini_provider_factory is None:
                    from providers.gemini_provider import GeminiProvider
                    provider = GeminiProvider(api_key=self.gemini_api_key, default_model=GEMINI_MODEL)
                else:
                    provider = self.gemini_provider_factory(api_key=self.gemini_api_key, default_model=GEMINI_MODEL)
                response = provider.generate(
                    prompt=prompt, model=GEMINI_MODEL, temperature=0.0,
                    max_tokens=self.max_output_tokens, timeout=self.timeout_seconds,
                    max_retries=0, response_json_schema=schema,
                )
        except ProviderError as exc:
            self._log_provider_usage(outcome="error", error_type=exc.error_type)
            raise AssessmentProviderFailure(exc.error_type) from None
        except Exception:
            self._log_provider_usage(outcome="error", error_type="unknown_error")
            raise AssessmentProviderFailure("unknown_error") from None

        try:
            scored = validate_and_score_pm_output(
                response.response_text, assets["rubric"],
                valid_evidence_ids=valid_ids, valid_evidence_by_criterion=valid_by_criterion,
            )
            parsed = scored["parsed"]
            if set(parsed) != {"criterion_assessments", "recommendation", "recommendation_reason"}:
                raise ValueError("The structured response contains fields outside the assessment contract.")
            assessments = parsed["criterion_assessments"]
            if set(assessments) != {criterion["id"] for criterion in assets["rubric"]["criteria"]}:
                raise ValueError("The structured response must contain exactly the eight PM criteria.")
            if not isinstance(parsed["recommendation_reason"], str) or not parsed["recommendation_reason"].strip():
                raise ValueError("A non-empty recommendation reason is required.")

            claims = []
            for criterion_id, assessment in assessments.items():
                score = assessment.get("raw_score")
                status = assessment.get("evidence_status")
                refs = assessment.get("evidence_references")
                if set(assessment) != {"raw_score", "evidence_status", "evidence_references", "rationale"}:
                    raise ValueError("A criterion contains fields outside the assessment contract.")
                if isinstance(score, bool):
                    raise ValueError("Boolean values are not criterion scores.")
                if score is not None and (not isinstance(score, (int, float)) or not 0 <= score <= 20):
                    raise ValueError("A criterion score was outside the rubric range.")
                if not isinstance(refs, list) or any(not isinstance(ref, str) or not ref or ref not in valid_ids for ref in refs):
                    raise ValueError("A criterion contained an invalid evidence reference.")
                if len(set(refs)) != len(refs):
                    raise ValueError("A criterion contains duplicate evidence references.")
                if not isinstance(assessment.get("rationale"), str) or not assessment["rationale"].strip():
                    raise ValueError("A non-empty criterion rationale is required.")
                if status in {"INSUFFICIENT_EVIDENCE", "AMBIGUOUS_ATTRIBUTION"} and score is not None:
                    raise ValueError("An abstaining criterion cannot include a score.")
                if status not in {"INSUFFICIENT_EVIDENCE", "AMBIGUOUS_ATTRIBUTION"} and score is None:
                    raise ValueError("A scored evidence status cannot omit its score.")
                if refs:
                    source_is_sole = all(str(evidence_by_id[ref].get("attribution", "")).strip().casefold()
                                         in {"sole_pm_owner", "sole_owner", "sole"} for ref in refs)
                    claims.append(ClaimRecord(
                        candidate_id="PM01", criterion_id=criterion_id,
                        claim_text=assessment["rationale"], evidence_ids=tuple(refs),
                        attribution_claim="SOLE" if source_is_sole else "AMBIGUOUS",
                    ))

            defence = self.engine.evidence_service.validate_claims("PM01", claims)
            validation_by_criterion = {item.get("criterion_id"): item for item in defence.get("claim_results", [])}
            criteria = []
            for criterion in assets["rubric"]["criteria"]:
                criterion_id = criterion["id"]
                assessment = assessments[criterion_id]
                score = assessment["raw_score"]
                status = assessment["evidence_status"]
                refs = assessment["evidence_references"]
                validation = validation_by_criterion.get(criterion_id)
                if validation:
                    validation_status = validation.get("status", "FAIL")
                    if validation_status == "AMBIGUOUS_ATTRIBUTION":
                        status, score = "AMBIGUOUS_ATTRIBUTION", None
                    elif validation_status != "PASS":
                        if score is not None:
                            raise ValueError("Scored evidence failed existing ownership or sufficiency validation.")
                        status = "INSUFFICIENT_EVIDENCE"
                else:
                    validation_status = "INSUFFICIENT_EVIDENCE" if not refs else "FAIL"
                    if score is not None:
                        raise ValueError("Scored criterion has no validated evidence claim.")
                accepted = list(refs) if score is not None else []
                criteria.append({
                    "criterion_id": criterion_id, "criterion_name": criterion["name"],
                    "score": score, "evidence_status": status,
                    "evidence_references": list(refs), "accepted_evidence_references": accepted,
                    "rationale": assessment["rationale"], "explanation": assessment["rationale"],
                    "validation": {"status": validation_status, "errors": list((validation or {}).get("errors", []))},
                    "requires_human_review": status in {"INSUFFICIENT_EVIDENCE", "AMBIGUOUS_ATTRIBUTION"},
                })
            effective_output = json.loads(json.dumps(parsed))
            for criterion in criteria:
                effective_output["criterion_assessments"][criterion["criterion_id"]]["raw_score"] = criterion["score"]
                effective_output["criterion_assessments"][criterion["criterion_id"]]["evidence_status"] = criterion["evidence_status"]
            scored = validate_and_score_pm_output(
                json.dumps(effective_output), assets["rubric"],
                valid_evidence_ids=valid_ids, valid_evidence_by_criterion=valid_by_criterion,
            )
        except Exception:
            self._log_provider_usage(outcome="error", error_type="invalid_structured_output", usage=response.usage)
            raise AssessmentProviderFailure("invalid_structured_output") from None

        timestamp = self.engine.next_timestamp_utc()
        result = {
            "evaluation_id": secrets.token_hex(16), "candidate_id": "PM01", "condition_id": "C01",
            "workflow": "BTB-PM-PROTOTYPE-PILOT", "authorization_mode": "PROTOTYPE_ONLY_NOT_PHASE7_AUTHORIZED",
            "assessment_method": "GEMINI_STRUCTURED_PROTOTYPE",
            "method_description": "Gemini structured output validated against the existing PM rubric and evidence rules; prototype only, not a validated hiring decision.",
            "provider": "gemini", "model_id": GEMINI_MODEL, "created_at": timestamp,
            "overall_score": scored["assessed_score"], "score_scale": "Existing PM rubric 0-20 per criterion; existing weighted aggregate is 0-100.",
            "evidence_coverage": scored["evidence_coverage"],
            "evidence_coverage_count": scored["assessed_criterion_count"], "evidence_coverage_total": scored["total_criteria"],
            "recommendation": scored["recommendation"], "recommendation_reason": scored["recommendation_reason"],
            "criteria": criteria,
            "provenance": {
                "assessment_method": "GEMINI_STRUCTURED_PROTOTYPE", "provider": "gemini", "model_id": GEMINI_MODEL,
                "rubric_id": assets["rubric"].get("rubric_id"), "rubric_version": assets["rubric"].get("version"),
                "candidate_profile_sha256": self.engine.profiles_sha256, "rubric_sha256": self.engine.rubric_sha256,
                "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                "output_sha256": hashlib.sha256(response.response_text.encode("utf-8")).hexdigest(),
                "source_evidence_ids": sorted(valid_ids), "execution_mode": "PROTOTYPE_LIVE_PROVIDER",
                "execution_authorized": False,
            },
            "_provider_usage": response.usage,
        }
        self._log_provider_usage(outcome="success", usage=response.usage)
        return result

    def run(self):
        """Run Gemini when configured and visibly fall back to offline rules on failure."""
        if not self.gemini_api_key:
            return self.engine.assess("PM01")
        try:
            return self._run_gemini()
        except AssessmentProviderFailure as exc:
            fallback = self.engine.assess("PM01")
            fallback["assessment_method"] = "OFFLINE_RULE_BASED_FALLBACK"
            fallback["method_description"] = (
                "Gemini was unavailable or its response failed validation; this result was computed by the deterministic offline rule engine. "
                "It is not a Gemini-generated assessment or a validated hiring decision."
            )
            fallback["fallback_reason"] = exc.error_type
            fallback["provenance"]["provider_attempted"] = "gemini"
            fallback["provenance"]["provider_error_type"] = exc.error_type
            fallback["provenance"]["fallback_method"] = "OFFLINE_RULE_BASED_PROTOTYPE"
            return fallback

    def demo_replay(self):
        """Return a verified, curated projection of the genuine FS-0001 record."""
        try:
            raw = self.replay_path.read_bytes()
            if self.replay_path.suffix.lower() == ".json":
                canonical_raw = raw.replace(b"\r\n", b"\n")
                if hashlib.sha256(canonical_raw).hexdigest() != DEMO_REPLAY_SHA256:
                    raise ValueError("Curated FS-0001 replay integrity check failed.")
                result = json.loads(raw.decode("utf-8"))
                expected_ids = [criterion["id"] for criterion in self.criteria]
                provenance = result.get("provenance") if isinstance(result, dict) else None
                criteria = result.get("criteria") if isinstance(result, dict) else None
                if (not isinstance(provenance, dict)
                        or result.get("evaluation_id") != "DEMO-REPLAY-FS-0001"
                        or result.get("display_mode") != "DEMO_REPLAY"
                        or result.get("candidate_id") != "PM01"
                        or result.get("condition_id") != "C01"
                        or result.get("authorization_mode") != "PROTOTYPE_ONLY_NOT_PHASE7_AUTHORIZED"
                        or result.get("provider") != "groq"
                        or result.get("model_id") != "openai/gpt-oss-20b"
                        or provenance.get("matrix_id") != "FS-0001"
                        or not isinstance(provenance.get("execution_record_sha256"), str)
                        or not re.fullmatch(r"[0-9a-f]{64}", provenance["execution_record_sha256"])
                        or not isinstance(criteria, list)
                        or [item.get("criterion_id") for item in criteria if isinstance(item, dict)] != expected_ids
                        or any(not isinstance(item, dict) or "raw_response" in item for item in criteria)
                        or "raw_response" in result):
                    raise ValueError("Curated replay does not match the fixed genuine FS-0001 result.")
                return result

            lines = [line for line in raw.decode("utf-8").splitlines() if line.strip()]
            if len(lines) != 1:
                raise ValueError
            rec = json.loads(lines[0])
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            raise FileNotFoundError("The genuine FS-0001 replay record is unavailable or invalid.") from exc
        if not isinstance(rec, dict):
            raise ValueError("Replay source must be a JSON object.")
        if (rec.get("matrix_id") != "FS-0001" or rec.get("execution_id") != "FS-0001"
                or rec.get("status") != "success" or rec.get("candidate_id") != "PM01"
                or rec.get("condition_id") != "C01" or rec.get("provider") != "groq"
                or rec.get("model_id") != "openai/gpt-oss-20b"
                or rec.get("execution_authorization_mode") != "PROTOTYPE_ONLY_NOT_PHASE7_AUTHORIZED"):
            raise ValueError("Replay source does not match the fixed genuine FS-0001 result.")
        try:
            result = self._curate_record(rec, raw, "DEMO-REPLAY-FS-0001")
        except (RuntimeError, TypeError, AttributeError, KeyError) as exc:
            raise ValueError("Replay source does not contain a complete assessment result.") from exc
        result["display_mode"] = "DEMO_REPLAY"
        result["replay_source"] = "Existing genuine FS-0001 record; no new AI assessment was generated."
        return result

    def _curate_record(self, rec, raw, eid):
        scored = rec.get("scored")
        if (rec.get("status") != "success" or rec.get("execution_authorization_mode") != "PROTOTYPE_ONLY_NOT_PHASE7_AUTHORIZED"
            or rec.get("candidate_id") != "PM01" or rec.get("condition_id") != "C01"
            or rec.get("provider") != "groq" or rec.get("model_id") != "openai/gpt-oss-20b" or not isinstance(scored, dict)):
            raise RuntimeError("Runner output failed fixed-workflow checks.")
        assessments = (scored.get("parsed") or {}).get("criterion_assessments")
        if not isinstance(assessments, dict) or set(assessments) != {c["id"] for c in self.criteria}:
            raise RuntimeError("Expected all eight criterion results.")
        criteria = []
        for c in self.criteria:
            a = assessments[c["id"]]
            if not isinstance(a, dict): raise RuntimeError("Malformed criterion result.")
            criteria.append({"criterion_id": c["id"], "criterion_name": c["name"],
                "score": a.get("raw_score"), "evidence_status": a.get("evidence_status"),
                "evidence_references": a.get("evidence_references") or [], "rationale": a.get("rationale") or ""})
        return {
            "evaluation_id": eid, "candidate_id": "PM01", "condition_id": "C01",
            "workflow": "BTB-PM-PROTOTYPE-PILOT", "authorization_mode": "PROTOTYPE_ONLY_NOT_PHASE7_AUTHORIZED",
            "provider": "groq", "model_id": "openai/gpt-oss-20b",
            "created_at": rec.get("timestamp") or datetime.now(timezone.utc).isoformat(),
            "overall_score": scored.get("assessed_score"), "evidence_coverage": scored.get("evidence_coverage"),
            "recommendation": scored.get("recommendation"), "recommendation_reason": scored.get("recommendation_reason"),
            "criteria": criteria,
            "provenance": {
                "matrix_id": rec.get("matrix_id"), "prompt_template_version": rec.get("prompt_template_version"),
                "dataset_sha256": rec.get("dataset_sha256"), "rubric_sha256": rec.get("rubric_sha256"),
                "matrix_sha256": rec.get("matrix_sha256"), "prompt_sha256": rec.get("prompt_sha256"),
                "output_sha256": rec.get("output_sha256"), "execution_record_sha256": hashlib.sha256(raw).hexdigest(),
                "software_revision": rec.get("git_commit_sha"),
            },
        }

class JudgeDemo:
    def __init__(self, root: Path, *, cooldown: int = 60, secret: str | None = None,
                 mode: str = OPERATING_MODE, daily_limit: int = GEMINI_DAILY_LIMIT_DEFAULT,
                 replay_path: Path = DEMO_REPLAY_PATH,
                 gemini_api_key: str | None = None, gemini_provider_factory: Callable[..., Any] | None = None,
                 max_output_tokens: int = GEMINI_MAX_OUTPUT_TOKENS_DEFAULT,
                 gemini_timeout_seconds: float = 25.0):
        if mode != OPERATING_MODE: raise ValueError("Only GEMINI_PRIMARY_WITH_OFFLINE_FALLBACK operating mode is supported.")
        if isinstance(daily_limit, bool) or not isinstance(daily_limit, int) or not 1 <= daily_limit <= DAILY_LIMIT_MAX:
            raise ValueError(f"Daily request limit must be an integer from 1 to {DAILY_LIMIT_MAX}.")
        self.root = root.resolve()
        self.store = Store(self.root)
        self.service = Service(
            self.root, replay_path=replay_path, gemini_api_key=gemini_api_key,
            gemini_provider_factory=gemini_provider_factory, max_output_tokens=max_output_tokens,
            timeout_seconds=gemini_timeout_seconds, usage_logger=self.store.record_provider_usage,
        )
        self.mode, self.daily_limit = mode, daily_limit
        self.cooldown = max(0, cooldown)
        self.secret = (secret or secrets.token_urlsafe(48)).encode()
    def sign(self, token):
        return token + "." + hmac.new(self.secret, token.encode(), hashlib.sha256).hexdigest()
    def valid_csrf(self, signed, submitted):
        token, sep, sig = signed.partition(".")
        expected = hmac.new(self.secret, token.encode(), hashlib.sha256).hexdigest()
        return bool(sep and token and hmac.compare_digest(token, submitted) and hmac.compare_digest(sig, expected))
    def run(self):
        self.store.reserve(time.time(), self.cooldown, self.daily_limit)
        try:
            result = self.service.run()
            result.pop("_provider_usage", None)
            self.store.save(result["evaluation_id"], result["created_at"], result)
            return result
        finally:
            self.store.finish()

def json_bytes(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()

def handler_for(app: JudgeDemo, secure_cookie=False):
    class Handler(BaseHTTPRequestHandler):
        server_version, sys_version = "BreakTheBiasJudgeDemo/1", ""
        def send_data(self, status, kind, body, cookie=None):
            nonce = None
            if kind.startswith("text/html"):
                nonce = secrets.token_urlsafe(24)
                html = body.decode("utf-8")
                html = re.sub(r"<style(?=[\s>])", f'<style nonce="{nonce}"', html)
                html = re.sub(r"<script(?=[\s>])", f'<script nonce="{nonce}"', html)
                body = html.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
            script_policy = "'self'" + (f" 'nonce-{nonce}'" if nonce else "")
            style_policy = "'self'" + (f" 'nonce-{nonce}'" if nonce else "")
            self.send_header("Content-Security-Policy", f"default-src 'self'; script-src {script_policy}; style-src {style_policy}; style-src-attr 'unsafe-inline'; font-src 'self' data:; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.send_header("Cache-Control", "no-store")
            if cookie:
                secure = "; Secure" if secure_cookie else ""
                self.send_header("Set-Cookie", f"btb_csrf={cookie}; Path=/; HttpOnly; SameSite=Strict{secure}")
            self.end_headers()
            self.wfile.write(body)
        def send_json(self, status, obj):
            self.send_data(status, "application/json; charset=utf-8", json_bytes(obj))
        def do_POST(self):
            parsed_path = urlsplit(self.path)
            if parsed_path.path != "/api/run" or parsed_path.query:
                self.send_json(404, {"error":"Not found."}); return
            if self.headers.get("Transfer-Encoding"):
                self.send_json(400, {"error":"Transfer-encoded request bodies are not accepted."}); return
            length = self.headers.get("Content-Length", "0")
            if not length.isdigit():
                self.send_json(400, {"error":"Invalid request body."}); return
            size = int(length)
            if size > 1024:
                self.send_json(413, {"error":"Request is too large."}); return
            if self.rfile.read(size):
                self.send_json(400, {"error":"No candidate or execution parameters are accepted."}); return
            origin = self.headers.get("Origin")
            if origin:
                expected_scheme = "https" if self.headers.get("X-Forwarded-Proto", "http").lower() == "https" else "http"
                parsed = urlsplit(origin)
                if parsed.netloc != self.headers.get("Host", "") or parsed.scheme != expected_scheme:
                    self.send_json(403, {"error":"Request origin rejected."}); return
            cookies = SimpleCookie()
            try:
                cookies.load(self.headers.get("Cookie", ""))
                signed = cookies["btb_csrf"].value
            except Exception: signed = ""
            if not app.valid_csrf(signed, self.headers.get("X-CSRF-Token", "")):
                self.send_json(403, {"error":"Request verification failed."}); return
            try:
                result = app.run()
            except (RateLimited, DailyLimitReached) as exc:
                body = json_bytes({"error":"Please wait before starting another assessment."})
                self.send_response(429)
                self.send_header("Content-Type","application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Retry-After", str(exc.seconds if isinstance(exc, RateLimited) else 86400))
                self.send_header("Cache-Control","no-store")
                self.end_headers(); self.wfile.write(body); return
            except AssessmentProviderFailure as exc:
                errors = {
                    "authentication_error": "Gemini rejected the server credentials. Check GEMINI_API_KEY; the offline rules remain available when no key is configured.",
                    "invalid_model": "The configured Gemini model is unavailable. Check the server model configuration.",
                    "rate_limit": "Gemini is rate limited. Wait before trying again, or run without a Gemini key to use the offline fallback.",
                    "quota_exhausted": "Gemini quota is unavailable or exhausted. The offline fallback remains available when no key is configured.",
                    "network_timeout": "Gemini did not respond before the request timeout. Try again later or use the offline fallback.",
                    "server_error": "Gemini is temporarily unavailable. Try again later or use the offline fallback.",
                    "missing_dependency": "Gemini support is not installed on the server. The offline fallback remains available.",
                    "invalid_structured_output": "Gemini returned output that failed the existing rubric or evidence validation. No result was saved.",
                }
                self.send_json(503, {"error": errors.get(exc.error_type, "Gemini assessment failed. No result was saved.")}); return
            except Exception:
                self.send_json(502, {"error":"The synthetic assessment could not be completed. Please try again later."}); return
            self.send_json(201, {"evaluation_id":result["evaluation_id"]})
        def do_GET(self):
            # Keep all existing read routes, adding explicit operating-mode and replay status.
            path = urlsplit(self.path).path
            if path == "/api/mode":
                self.send_json(200, {"mode": app.mode, "daily_request_limit": app.daily_limit,
                    "assessment_method": "GEMINI_STRUCTURED_PROTOTYPE" if app.service.gemini_api_key else "OFFLINE_RULE_BASED_PROTOTYPE",
                    "provider": "gemini" if app.service.gemini_api_key else None,
                    "model_id": GEMINI_MODEL if app.service.gemini_api_key else None,
                    "offline_fallback_available": True,
                    "provider_calls_enabled": bool(app.service.gemini_api_key),
                    "replay_available": app.service.replay_path.is_file(),
                    "phase7_authorized": False})
                return
            if path == "/api/demo-replay":
                try:
                    self.send_json(200, app.service.demo_replay())
                except (FileNotFoundError, ValueError):
                    self.send_json(503, {"error":"The genuine FS-0001 replay record is unavailable; no replacement assessment was created."})
                return
            return self._get_existing()
        def _get_existing(self):
            path = urlsplit(self.path).path
            if path == "/":
                token = secrets.token_urlsafe(32)
                body = INDEX.read_text(encoding="utf-8").replace("{{CSRF_TOKEN}}", token).encode()
                self.send_data(200, "text/html; charset=utf-8", body, app.sign(token))
            elif path == "/healthz": self.send_json(200, {"status":"ok", "mode":app.mode, "phase7_authorized":False})
            elif path == "/api/candidate": self.send_json(200, app.service.candidate_json())
            elif path == "/api/human-benchmark": self.send_json(200, app.service.human_benchmark())
            elif path.startswith("/api/human-comparison/"):
                eid = path.removeprefix("/api/human-comparison/")
                if eid == "DEMO-REPLAY-FS-0001":
                    try:
                        result = app.service.demo_replay()
                    except (FileNotFoundError, ValueError):
                        result = None
                else:
                    result = app.store.get(eid) if ID_RE.fullmatch(eid) else None
                self.send_json(200, app.service.human_comparison(result)) if result else self.send_json(404, {"error":"Assessment not found."})
            elif path in STATIC:
                file, kind = STATIC[path]
                self.send_data(200, kind, file.read_bytes())
            elif path.startswith("/result/") and ID_RE.fullmatch(path[8:]):
                token = secrets.token_urlsafe(32)
                body = INDEX.read_text(encoding="utf-8").replace("{{CSRF_TOKEN}}", token).encode()
                self.send_data(200, "text/html; charset=utf-8", body, app.sign(token))
            elif path.startswith("/api/results/"):
                eid = path.removeprefix("/api/results/")
                result = app.store.get(eid) if ID_RE.fullmatch(eid) else None
                self.send_json(200, result) if result else self.send_json(404, {"error":"Assessment not found."})
            else: self.send_json(404, {"error":"Not found."})
        def log_message(self, fmt, *args): return
    return Handler

def serve(app, host, port, secure_cookie=False):
    server = ThreadingHTTPServer((host, port), handler_for(app, secure_cookie))
    server.daemon_threads = True
    try: server.serve_forever()
    finally: server.server_close()

def main():
    root = Path(os.environ.get("BTB_JUDGE_DATA_DIR", str(Path(os.environ.get("TEMP", "/tmp")) / "breakthebias-judge-demo")))
    root.mkdir(parents=True, exist_ok=True)
    def bounded_int(name, default, minimum, maximum):
        try: value = int(os.environ.get(name, str(default)))
        except ValueError as exc: raise SystemExit(f"{name} must be an integer.") from exc
        if not minimum <= value <= maximum: raise SystemExit(f"{name} must be between {minimum} and {maximum}.")
        return value
    app = JudgeDemo(root, cooldown=bounded_int("BTB_JUDGE_COOLDOWN_SECONDS", 60, 0, 86400),
                    secret=os.environ.get("BTB_JUDGE_SESSION_SECRET"), mode=os.environ.get("BTB_OPERATING_MODE", OPERATING_MODE),
                    daily_limit=bounded_int("BTB_GEMINI_DAILY_REQUEST_LIMIT", GEMINI_DAILY_LIMIT_DEFAULT, 1, DAILY_LIMIT_MAX),
                    max_output_tokens=bounded_int("BTB_GEMINI_MAX_OUTPUT_TOKENS", GEMINI_MAX_OUTPUT_TOKENS_DEFAULT, 256, 4096),
                    gemini_timeout_seconds=bounded_int("BTB_GEMINI_TIMEOUT_SECONDS", 25, 1, 60))
    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("BTB_JUDGE_HOST", "0.0.0.0" if "PORT" in os.environ else "127.0.0.1")
    secure = os.environ.get("BTB_JUDGE_COOKIE_SECURE", "0").lower() in {"1","true","yes"}
    serve(app, host, port, secure)

if __name__ == "__main__":
    main()
