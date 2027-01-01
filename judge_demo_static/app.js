const csrf = document.querySelector('meta[name="csrf-token"]')?.content || "";
const runButton = document.querySelector("#run-button");
const replayButton = document.querySelector("#replay-button");
const statusEl = document.querySelector("#run-status");
const evidenceList = document.querySelector("#evidence-list");
const resultSection = document.querySelector("#result-section");
const humanStatus = document.querySelector("#human-benchmark-status");
const humanSelect = document.querySelector("#human-candidate-select");
let humanBenchmark = null;
let humanComparison = null;
let currentResult = null;
let criterionNames = new Map();

function node(tag, className, text) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (text !== undefined) el.textContent = text;
  return el;
}
function display(value, suffix = "") {
  return value === null || value === undefined ? "Not scored" : String(value) + suffix;
}
function humanScore(value) {
  if (value === null || value === undefined) return "NULL";
  return Number.isInteger(value) ? String(value) : Number(value).toFixed(2).replace(/0+$/, "").replace(/\.$/, "");
}
async function loadCandidate() {
  const response = await fetch("/api/candidate", { cache: "no-store" });
  if (!response.ok) throw new Error("Synthetic candidate profile is unavailable.");
  const candidate = await response.json();
  document.querySelector("#candidate-title").textContent = candidate.label;
  criterionNames = new Map(candidate.criteria.map(item => [item.id, item.name]));
  for (const evidence of candidate.evidence) {
    const card = node("article", "evidence-card");
    card.append(node("strong", "evidence-id", evidence.evidence_id));
    card.append(node("p", "", evidence.description));
    card.append(node("span", "evidence-meta", evidence.attribution.replaceAll("_", " ")));
    card.append(node("span", "evidence-meta", evidence.criteria.join(" · ")));
    evidenceList.append(card);
  }
}
function renderResult(result) {
  currentResult = result;
  resultSection.hidden = false;
  document.querySelector("#result-id").textContent = "ID " + result.evaluation_id;
  const resultDisclaimer = document.querySelector("#result-disclaimer");
  if (result.display_mode === "DEMO_REPLAY") {
    resultDisclaimer.replaceChildren(node("strong", "", "DEMO_REPLAY"), node("span", "", "Existing genuine FS-0001 output. No new AI assessment was generated; this is not a validated hiring decision."));
  } else if (result.assessment_method === "GEMINI_STRUCTURED_PROTOTYPE") {
    resultDisclaimer.replaceChildren(
      node("strong", "", "GEMINI_STRUCTURED_PROTOTYPE"),
      node("span", "", "Gemini output checked against the existing PM rubric and evidence-reference rules. Prototype only; not a validated hiring decision.")
    );
  } else {
    resultDisclaimer.replaceChildren(
      node("strong", "", result.assessment_method || "Prototype output"),
      node("span", "", "Deterministic offline rubric output; not AI-generated or a validated hiring decision.")
    );
  }
  const summary = document.querySelector("#result-summary");
  summary.replaceChildren();
  for (const [label, value] of [
    ["Overall score", display(result.overall_score, " / 100")],
    ["Evidence coverage", result.evidence_coverage_count !== undefined
      ? `${result.evidence_coverage_count}/${result.evidence_coverage_total} criteria`
      : display(result.evidence_coverage === null ? null : Math.round(result.evidence_coverage * 100), "%")],
    ["Recommendation", result.recommendation || "Not available"],
    ["Candidate / condition", result.candidate_id + " / " + result.condition_id],
    ["Assessment method", result.assessment_method || result.display_mode || "Historical replay"],
  ]) {
    const item = node("div", "summary-item");
    item.append(node("span", "summary-label", label), node("strong", "summary-value", value));
    summary.append(item);
  }
  document.querySelector("#recommendation-reason").textContent = result.recommendation_reason
    ? "Recommendation basis: " + result.recommendation_reason : "";
  const list = document.querySelector("#criteria-list");
  list.replaceChildren();
  for (const criterion of result.criteria) {
    const article = node("article", "criterion");
    const head = node("div", "criterion-head");
    head.append(node("h4", "", criterion.criterion_id + " · " + criterion.criterion_name));
    head.append(node("strong", "score", display(criterion.score, " / 20")));
    article.append(head);
    article.append(node("span", "status-tag", criterion.evidence_status || "Status unavailable"));
    article.append(node("p", "rationale", criterion.rationale || "No rationale returned."));
    const refs = criterion.evidence_references.length ? criterion.evidence_references.join(", ") : "No evidence references";
    article.append(node("p", "refs", "Evidence: " + refs));
    list.append(article);
  }
  document.querySelector("#provenance").textContent = JSON.stringify(result.provenance, null, 2);
  if (/^[0-9a-f]{32}$/.test(result.evaluation_id) || result.evaluation_id === "DEMO-REPLAY-FS-0001") {
    loadHumanComparison(result.evaluation_id);
  } else { humanComparison = null; renderHumanBenchmark(humanSelect.value || "PM01"); }
  resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
}
async function loadResult(id) {
  statusEl.textContent = "Loading saved assessment…";
  const response = await fetch("/api/results/" + encodeURIComponent(id), { cache: "no-store" });
  if (!response.ok) throw new Error("Saved assessment was not found.");
  renderResult(await response.json());
  statusEl.textContent = "";
}
function humanRecordCell(record) {
  if (!record) return node("td", "human-empty", "No adjudication recorded");
  const cell = node("td", "human-cell");
  cell.append(node("strong", "human-score", record.score === null ? "NULL · insufficient evidence" : humanScore(record.score) + " / 20"));
  cell.append(node("span", "human-status", record.evidence_status || "Status not recorded"));
  cell.append(node("span", "human-refs", "Evidence: " + (record.evidence_references?.join(", ") || "none recorded")));
  if (record.reviewer_id) cell.append(node("span", "human-attribution", record.reviewer_id));
  if (record.adjudicator_id) {
    cell.append(node("span", "human-attribution", record.adjudicator_id + " · " + (record.resolution_state || "resolution state not recorded")));
  }
  if (record.rationale) {
    const details = node("details", "human-rationale");
    details.append(node("summary", "", "Recorded rationale"));
    details.append(node("p", "", record.rationale));
    cell.append(details);
  } else if (record.abstention_reason && record.abstention_reason !== "NOT_APPLICABLE") {
    cell.append(node("span", "human-attribution", "Abstention: " + record.abstention_reason));
  }
  return cell;
}
function renderHumanBenchmark(candidateId) {
  if (!humanBenchmark) return;
  const aggregate = humanBenchmark.aggregates.find(item => item.candidate_id === candidateId);
  const summary = document.querySelector("#human-overall-summary");
  summary.replaceChildren();
  const values = [
    ["Combined human overall", aggregate?.sufficient_coverage ? humanScore(aggregate.overall_score) + " / 20" : "INSUFFICIENT_COVERAGE"],
    ["Human evidence coverage", aggregate ? aggregate.coverage_count + "/" + aggregate.coverage_total : "Unavailable"],
    ["Human rank", aggregate?.rank === null || aggregate?.rank === undefined ? "Not ranked" : String(aggregate.rank)],
    ["Aggregation", "R1/R2 mean; adjudication excluded"],
  ];
  for (const [label, value] of values) {
    const item = node("div", "summary-item");
    item.append(node("span", "summary-label", label), node("strong", "summary-value", value));
    summary.append(item);
  }
  const rankingBody = document.querySelector("#human-ranking-body");
  rankingBody.replaceChildren();
  for (const item of humanBenchmark.aggregates) {
    const rankingRow = document.createElement("tr");
    rankingRow.append(node("th", "human-criterion", item.candidate_id));
    rankingRow.append(node("td", "", item.sufficient_coverage ? humanScore(item.overall_score) + " / 20" : "INSUFFICIENT_COVERAGE"));
    rankingRow.append(node("td", "", item.coverage_count + "/" + item.coverage_total));
    rankingRow.append(node("td", "", item.rank === null ? "Not ranked" : String(item.rank)));
    rankingRow.append(node("td", "", item.status));
    rankingBody.append(rankingRow);
  }
  const assessments = humanBenchmark.assessments.filter(item => item.candidate_id === candidateId);
  const adjudications = new Map(humanBenchmark.adjudications
    .filter(item => item.candidate_id === candidateId)
    .map(item => [item.criterion_id, item]));
  const byCriterion = new Map(assessments.map(item => [item.criterion_id + "|" + item.review_pass, item]));
  const tbody = document.querySelector("#human-table-body");
  tbody.replaceChildren();
  const comparisonByCriterion = new Map((humanComparison?.criteria || []).map(item => [item.criterion_id, item]));
  const criterionIds = [...new Set(assessments.map(item => item.criterion_id))].sort();
  for (const cid of criterionIds) {
    const row = document.createElement("tr");
    row.append(node("th", "human-criterion", cid + (criterionNames.has(cid) ? " · " + criterionNames.get(cid) : "")));
    row.append(humanRecordCell(byCriterion.get(cid + "|Reviewer 1")));
    row.append(humanRecordCell(byCriterion.get(cid + "|Reviewer 2")));
    const combinedCell = document.createElement("td");
    const combinedCriterion = aggregate?.criterion_scores.find(item => item.criterion_id === cid);
    combinedCell.append(node("strong", "human-score", combinedCriterion?.combined_score === null || combinedCriterion?.combined_score === undefined ? "NULL · insufficient evidence" : humanScore(combinedCriterion.combined_score) + " / 20"));
    combinedCell.append(node("span", "human-refs", "Mean of available reviewer scores"));
    row.append(combinedCell);
    row.append(humanRecordCell(adjudications.get(cid)));
    const compareCell = document.createElement("td");
    const comparison = candidateId === "PM01" ? comparisonByCriterion.get(cid) : null;
    if (!currentResult || candidateId !== currentResult.candidate_id) {
      compareCell.append(node("span", "comparison-muted", "Separate human benchmark"));
    } else if (!comparison) {
      compareCell.append(node("span", "comparison-muted", "Comparison unavailable"));
    } else if (comparison.comparable) {
      compareCell.append(node("span", "comparison-valid", "Comparable"));
      compareCell.append(node("span", "comparison-reason", "Assessment " + humanScore(comparison.assessment_score) + " / 20 · human " + humanScore(comparison.combined_human_score) + " / 20"));
      compareCell.append(node("span", "comparison-reason", "Evidence: " + comparison.assessment_evidence_references.join(", ")));
    } else {
      compareCell.append(node("span", "comparison-invalid", "Not comparable"));
      compareCell.append(node("span", "comparison-reason", comparison.comparison_reason));
      compareCell.append(node("span", "comparison-reason", "Assessment refs: " + comparison.assessment_evidence_references.join(", ")));
    }
    row.append(compareCell);
    tbody.append(row);
  }
  if (candidateId === "PM01" && currentResult && humanComparison) {
    const valid = humanComparison.criteria.filter(item => item.comparable).length;
    humanStatus.textContent = "PM01 baseline benchmark: " + valid + " of 8 criteria have matching assessment and human evidence references. Human records remain separate from the FS-0001 run.";
  } else {
    humanStatus.textContent = assessments.length + " existing reviewer assessments shown for " + candidateId + "; these are a separate Phase 6 baseline benchmark. " + (aggregate?.sufficient_coverage ? "Overall human score uses the approved arithmetic-mean method." : "Coverage is below 6/8; the candidate is not ranked.");
  }
}
async function loadHumanBenchmark() {
  const response = await fetch("/api/human-benchmark", { cache: "no-store" });
  if (!response.ok) throw new Error("Existing human-review benchmark is unavailable.");
  humanBenchmark = await response.json();
  const candidateIds = [...new Set(humanBenchmark.assessments.map(row => row.candidate_id))].sort();
  humanSelect.replaceChildren();
  for (const id of candidateIds) {
    const option = document.createElement("option");
    option.value = id;
    option.textContent = id + " · baseline profile";
    humanSelect.append(option);
  }
  humanSelect.value = "PM01";
  renderHumanBenchmark("PM01");
}
async function loadHumanComparison(id) {
  const response = await fetch("/api/human-comparison/" + encodeURIComponent(id), { cache: "no-store" });
  if (!response.ok) {
    humanComparison = null;
    renderHumanBenchmark(humanSelect.value || "PM01");
    return;
  }
  humanComparison = await response.json();
  renderHumanBenchmark(humanSelect.value || "PM01");
}
humanSelect?.addEventListener("change", () => renderHumanBenchmark(humanSelect.value));
runButton?.addEventListener("click", async () => {
  runButton.disabled = true;
  statusEl.textContent = "Running the synthetic assessment with the configured server-side method…";
  try {
    const response = await fetch("/api/run", {
      method: "POST", headers: { "X-CSRF-Token": csrf }, body: ""
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Assessment failed.");
    history.pushState({}, "", "/result/" + payload.evaluation_id);
    await loadResult(payload.evaluation_id);
    statusEl.textContent = "Assessment complete. The result is saved temporarily on this service and may be lost after a restart or spin-down.";
  } catch (error) {
    statusEl.textContent = (error.message || "Assessment failed.") + " The existing replay remains available.";
  } finally {
    runButton.disabled = false;
  }
});
replayButton?.addEventListener("click", async () => {
  replayButton.disabled = true;
  statusEl.textContent = "Loading the existing FS-0001 historical replay?";
  try {
    const response = await fetch("/api/demo-replay", { cache: "no-store" });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "Existing replay unavailable.");
    renderResult(result);
    statusEl.textContent = "Displayed the existing FS-0001 replay. No new assessment was generated.";
  } catch (error) {
    statusEl.textContent = error.message || "The existing replay is unavailable.";
  } finally {
    replayButton.disabled = false;
  }
});
(async () => {
  try {
    await loadCandidate();
    await loadHumanBenchmark();
    const modeResponse = await fetch("/api/mode", { cache: "no-store" });
    const mode = await modeResponse.json();
    statusEl.textContent = mode.provider_calls_enabled
      ? `Gemini structured prototype enabled (${mode.model_id}); ${mode.daily_request_limit} assessment requests per UTC day for this service instance. Output is not a validated hiring decision.`
      : `No Gemini key is configured. Deterministic offline rubric fallback is active; no provider calls are made. ${mode.daily_request_limit} assessment runs per UTC day for this service instance.`;
    runButton.disabled = false;
    replayButton.disabled = !mode.replay_available;
    const match = location.pathname.match(/^\/result\/([0-9a-f]{32})$/);
    if (match) await loadResult(match[1]);
  } catch (error) {
    statusEl.textContent = error.message || "The demo could not be loaded.";
    humanStatus.textContent = error.message || "Existing human records could not be loaded.";
  }
})();
