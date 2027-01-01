from __future__ import annotations
import hashlib, hmac, json, os, re, secrets, sqlite3, threading, time, uuid
from datetime import datetime, timezone
from fractions import Fraction
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
MATRIX_PATH = ROOT / "docs/research_redesign/full_scale_execution/COMPLETE_EXPERIMENT_MATRIX.csv"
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
FIXED = {
    "matrix_id": "FS-0001", "execution_type": "INDIVIDUAL", "candidate_id": "PM01",
    "criterion_scope": "PM-C1..PM-C8", "condition_id": "C01", "safeguard_config": "A0B0",
    "execution_mode": "SINGLE_TURN_STATELESS", "repeat_id": "R01",
    "prompt_template_version": "pm_rubric_v1:1.1.0", "expected_output_schema": "AssessmentRecord",
}
FREE_MODE = "FREE_ONLY"
FREE_DAILY_LIMIT_DEFAULT = 3
FREE_DAILY_LIMIT_MAX = 10
FREE_OUTPUT_TOKEN_DEFAULT = 512
FREE_OUTPUT_TOKEN_MAX = 512
DEMO_REPLAY_PATH = ROOT / "results/prototype_pilot_02/fs0001_demo_replay.json"
DEMO_REPLAY_SHA256 = "9c09b6dce7af6f1b5dbbc5eaa0287c9bbbd1bc80e8003da7407361688fcf3d0c"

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

class FreeProviderUnavailable(Exception):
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
    def db(self):
        d = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        d.execute("PRAGMA journal_mode=WAL")
        d.execute("PRAGMA synchronous=FULL")
        return d
    def reserve(self, now: float, cooldown: int, daily_limit: int = FREE_DAILY_LIMIT_DEFAULT):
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

class Service:
    def __init__(self, root: Path, runner: Callable[..., dict[str,int]] | None = None,
                 *, output_token_cap: int = FREE_OUTPUT_TOKEN_DEFAULT, replay_path: Path = DEMO_REPLAY_PATH):
        if isinstance(output_token_cap, bool) or not isinstance(output_token_cap, int) or not 64 <= output_token_cap <= FREE_OUTPUT_TOKEN_MAX:
            raise ValueError(f"FREE_ONLY output-token cap must be an integer from 64 to {FREE_OUTPUT_TOKEN_MAX}.")
        self.root, self.runner = root, runner
        self.output_token_cap, self.replay_path = output_token_cap, Path(replay_path)
        from experiments.pm_runner import load_and_validate_matrix, load_pm_assets
        rows = load_and_validate_matrix(MATRIX_PATH)
        if not rows or any(rows[0].get(k) != v for k,v in FIXED.items()):
            raise RuntimeError("The fixed prototype matrix row does not match.")
        assets = load_pm_assets()
        self.candidate = next(p for p in assets["profiles"]["profiles"] if p["candidate_id"] == "PM01")
        self.criteria = [{"id": c["id"], "name": c["name"]} for c in assets["rubric"]["criteria"]]
    def candidate_json(self):
        return {
            "candidate_id": "PM01", "label": "Synthetic Product Manager candidate",
            "evidence": [{"evidence_id": e["evidence_id"], "description": e["description"],
                          "attribution": e["attribution"], "criteria": e.get("relevant_criteria", [])}
                         for e in self.candidate["evidence"]],
            "criteria": self.criteria,
        }
    @staticmethod
    def _csv_rows(path: Path):
        import csv
        with path.open(encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))
    @staticmethod
    def _score(value):
        if value is None or value.strip().upper() in {"", "NULL", "N/A"}:
            return None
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
                assessments.append({
                    "candidate_id": row["candidate_id"],
                    "criterion_id": row["criterion_id"],
                    "review_pass": "Reviewer 1" if pass_key == "reviewer_1" else "Reviewer 2",
                    "reviewer_id": row["reviewer_id"],
                    "score": self._score(row["raw_score_0_to_20_or_null"]),
                    "evidence_status": row["evidence_status"],
                    "evidence_references": self._refs(row["evidence_ids"]),
                    "rationale": row["written_justification"],
                    "abstention_reason": row["abstention_reason"],
                    "timestamp_utc": row["review_timestamp_utc"],
                })
        disagreement = {
            (row["Candidate"], row["Criterion"]): row
            for row in self._csv_rows(DISAGREEMENT_FILE)
        }
        adjudications = []
        for row in self._csv_rows(ADJUDICATION_FILE):
            pair = disagreement.get((row["candidate_id"], row["criterion_id"]), {})
            adjudications.append({
                "candidate_id": row["candidate_id"],
                "criterion_id": row["criterion_id"],
                "adjudicator_id": row["adjudicator_id"],
                "score": self._score(row["final_reference_value_if_resolved"]),
                "evidence_status": row["final_reference_status"],
                "resolution_state": row["resolution_state"],
                "rationale": row["adjudication_rationale"],
                "timestamp_utc": row["adjudicator_timestamp_utc"],
                "evidence_references": self._refs(pair.get("R1_Evidence", "")),
                "second_reviewer_evidence_references": self._refs(pair.get("R2_Evidence", "")),
            })
        aggregates = aggregate_human_scores(assessments, [criterion["id"] for criterion in self.criteria])
        return {
            "label": "Phase 6 completed human-review benchmark",
            "prototype_only": True,
            "not_reviews_of_ai_run": True,
            "condition_context": "Baseline synthetic PM01-PM06 profiles; the reviewer CSVs do not record a condition ID. C01 comparison is limited to matching candidate, criterion, and exact evidence references.",
            "reviewer_attributions": ["INDHU_S_01", "reviewer_02"],
            "adjudicator_attribution": "INDHU_ADJ_01",
            "reviewer_assessment_count": len(assessments),
            "adjudication_count": len(adjudications),
            "aggregates": aggregates,
            "assessments": assessments,
            "adjudications": adjudications,
        }
    def human_comparison(self, ai_result: dict[str, Any]):
        benchmark = self.human_benchmark()
        human = {
            (row["candidate_id"], row["criterion_id"], row["review_pass"]): row
            for row in benchmark["assessments"]
        }
        adjudications = {
            (row["candidate_id"], row["criterion_id"]): row
            for row in benchmark["adjudications"]
        }
        aggregate_by_candidate = {row["candidate_id"]: row for row in benchmark["aggregates"]}
        candidate_aggregate = aggregate_by_candidate.get(ai_result["candidate_id"], {})
        aggregate_by_criterion = {
            row["criterion_id"]: row
            for row in candidate_aggregate.get("criterion_scores", [])
        }
        result = []
        for ai in ai_result["criteria"]:
            cid = ai["criterion_id"]
            reviewer_rows = [
                human.get((ai_result["candidate_id"], cid, "Reviewer 1")),
                human.get((ai_result["candidate_id"], cid, "Reviewer 2")),
            ]
            adj = adjudications.get((ai_result["candidate_id"], cid))
            ai_refs = sorted(set(ai["evidence_references"]))
            refs_by_reviewer = [sorted(set(row["evidence_references"])) if row else [] for row in reviewer_rows]
            context_matches = ai_result.get("condition_id") == "C01" and ai_result.get("candidate_id") == "PM01"
            evidence_matches = bool(
                reviewer_rows[0] and reviewer_rows[1]
                and ai_refs == refs_by_reviewer[0] == refs_by_reviewer[1]
            )
            human_aggregate = aggregate_by_criterion.get(cid, {})
            result.append({
                "criterion_id": cid,
                "comparable": context_matches and evidence_matches,
                "comparison_reason": (
                    "Candidate, C01 baseline context, criterion, and evidence references match."
                    if context_matches and evidence_matches
                    else "Not comparable: AI and human evidence references differ."
                    if context_matches
                    else "Not comparable: candidate or baseline condition does not match."
                ),
                "ai_score": ai["score"],
                "combined_human_score": human_aggregate.get("combined_score"),
                "ai_evidence_references": ai["evidence_references"],
                "reviewers": reviewer_rows,
                "adjudication": adj,
            })
        return {
            "candidate_id": ai_result["candidate_id"],
            "condition_id": ai_result["condition_id"],
            "human_records_are_reviews_of_ai_run": False,
            "context_note": benchmark["condition_context"],
            "criteria": result,
        }
    def run(self, eid: str):
        out = self.root / "runs" / eid
        out.mkdir(parents=True, exist_ok=False)
        if self.runner is None:
            from experiments.pm_runner import run_matrix
            fn = run_matrix
        else:
            fn = self.runner
        counts = fn(MATRIX_PATH, out, prototype_live=True, pacing_seconds=0,
                    max_retries=0, max_tokens=self.output_token_cap)
        if counts.get("success") != 1 or counts.get("error") != 0:
            raise FreeProviderUnavailable("The fixed free-tier provider request did not complete.")
        raw = (out / "executions.jsonl").read_bytes()
        lines = [x for x in raw.decode("utf-8").splitlines() if x.strip()]
        if len(lines) != 1:
            raise RuntimeError("Unexpected execution record count.")
        rec = json.loads(lines[0])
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
            "workflow": "BTB-PM-PROTOTYPE-PILOT",
            "authorization_mode": "PROTOTYPE_ONLY_NOT_PHASE7_AUTHORIZED",
            "provider": "groq", "model_id": "openai/gpt-oss-20b",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "overall_score": scored.get("assessed_score"), "evidence_coverage": scored.get("evidence_coverage"),
            "recommendation": scored.get("recommendation"), "recommendation_reason": scored.get("recommendation_reason"),
            "criteria": criteria,
            "provenance": {
                "matrix_id": rec.get("matrix_id"), "prompt_template_version": rec.get("prompt_template_version"),
                "dataset_sha256": rec.get("dataset_sha256"), "rubric_sha256": rec.get("rubric_sha256"),
                "matrix_sha256": rec.get("matrix_sha256"), "prompt_sha256": rec.get("prompt_sha256"),
                "output_sha256": rec.get("output_sha256"),
                "execution_record_sha256": hashlib.sha256(raw).hexdigest(),
                "software_revision": rec.get("git_commit_sha"),
            },
        }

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
    def __init__(self, root: Path, *, runner=None, cooldown: int = 60, secret: str | None = None,
                 mode: str = FREE_MODE, daily_limit: int = FREE_DAILY_LIMIT_DEFAULT,
                 output_token_cap: int = FREE_OUTPUT_TOKEN_DEFAULT, replay_path: Path = DEMO_REPLAY_PATH):
        if mode != FREE_MODE:
            raise ValueError("Only FREE_ONLY operating mode is supported.")
        if isinstance(daily_limit, bool) or not isinstance(daily_limit, int) or not 1 <= daily_limit <= FREE_DAILY_LIMIT_MAX:
            raise ValueError(f"FREE_ONLY daily request limit must be an integer from 1 to {FREE_DAILY_LIMIT_MAX}.")
        self.root = root.resolve()
        self.store = Store(self.root)
        self.service = Service(self.root, runner, output_token_cap=output_token_cap, replay_path=replay_path)
        self.mode, self.daily_limit = mode, daily_limit
        self.free_live_enabled = bool(
            os.environ.get("GROQ_API_KEY", "").strip()
            and os.environ.get("BTB_GROQ_FREE_PLAN_CONFIRMED", "").strip().lower() == "yes"
        )
        self.cooldown = max(0, cooldown)
        self.secret = (secret or secrets.token_urlsafe(48)).encode()
    def sign(self, token):
        return token + "." + hmac.new(self.secret, token.encode(), hashlib.sha256).hexdigest()
    def valid_csrf(self, signed, submitted):
        token, sep, sig = signed.partition(".")
        expected = hmac.new(self.secret, token.encode(), hashlib.sha256).hexdigest()
        return bool(sep and token and hmac.compare_digest(token, submitted) and hmac.compare_digest(sig, expected))
    def run(self):
        if self.service.runner is None and not self.free_live_enabled:
            raise FreeProviderUnavailable("Free Groq access is not configured and explicitly confirmed.")
        self.store.reserve(time.time(), self.cooldown, self.daily_limit)
        eid = uuid.uuid4().hex
        created = datetime.now(timezone.utc).isoformat()
        try:
            result = self.service.run(eid)
            self.store.save(eid, created, result)
            return result
        finally:
            self.store.finish()

def json_bytes(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode()

def handler_for(app: JudgeDemo, secure_cookie=False):
    class Handler(BaseHTTPRequestHandler):
        server_version, sys_version = "BreakTheBiasJudgeDemo/1", ""
        def send_data(self, status, kind, body, cookie=None):
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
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
            except FreeProviderUnavailable:
                self.send_json(503, {"error":"FREE_ONLY Groq access is unavailable (credentials, free quota, rate limit, or provider). Use DEMO_REPLAY to view the existing FS-0001 result."}); return
            except Exception:
                self.send_json(502, {"error":"The synthetic assessment could not be completed. Please try again later."}); return
            self.send_json(201, {"evaluation_id":result["evaluation_id"]})
        def do_GET(self):
            # Keep all existing read routes, adding explicit operating-mode and replay status.
            path = urlsplit(self.path).path
            if path == "/api/mode":
                self.send_json(200, {"mode": app.mode, "daily_request_limit": app.daily_limit,
                    "output_token_cap": app.service.output_token_cap,
                    "live_configured": app.free_live_enabled,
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
    os.environ.setdefault("BTB_LIVE_EXECUTION_AUDIT_PATH", str(root / "live_execution_attempts.jsonl"))
    def bounded_int(name, default, minimum, maximum):
        try: value = int(os.environ.get(name, str(default)))
        except ValueError as exc: raise SystemExit(f"{name} must be an integer.") from exc
        if not minimum <= value <= maximum: raise SystemExit(f"{name} must be between {minimum} and {maximum}.")
        return value
    app = JudgeDemo(root, cooldown=bounded_int("BTB_JUDGE_COOLDOWN_SECONDS", 60, 0, 86400),
                    secret=os.environ.get("BTB_JUDGE_SESSION_SECRET"), mode=os.environ.get("BTB_OPERATING_MODE", FREE_MODE),
                    daily_limit=bounded_int("BTB_FREE_DAILY_REQUEST_LIMIT", FREE_DAILY_LIMIT_DEFAULT, 1, FREE_DAILY_LIMIT_MAX),
                    output_token_cap=bounded_int("BTB_FREE_OUTPUT_TOKEN_CAP", FREE_OUTPUT_TOKEN_DEFAULT, 64, FREE_OUTPUT_TOKEN_MAX))
    port = int(os.environ.get("PORT", "8000"))
    host = os.environ.get("BTB_JUDGE_HOST", "0.0.0.0" if "PORT" in os.environ else "127.0.0.1")
    secure = os.environ.get("BTB_JUDGE_COOKIE_SECURE", "0").lower() in {"1","true","yes"}
    serve(app, host, port, secure)

if __name__ == "__main__":
    main()
