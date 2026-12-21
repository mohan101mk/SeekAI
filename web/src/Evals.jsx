import { useEffect, useLayoutEffect, useMemo, useRef, useState } from "react";

/*
  Evaluation dashboard: reads the reports eval.py writes to eval/reports/ (via GET /api/evals).
  Same gallery as the chat: green rail, plaster wall, white label stock for every figure.
  Two pipelines are told apart by emphasis, not hue: v2 in gallery ink, legacy in a mid grey,
  always with a legend and direct labels.
*/

const LEGACY = "#858d85"; // 3.4:1 on label white: legible as a mark, never used for text
const V2 = "var(--ink)";

const ABLATION_NOTES = {
  "legacy-retrieval": "Original pipeline: pypdf text, 512-token windows, dense top-3, cut-off 0.4",
  "v2-retrieval": "All v2 retrieval features on",
  "v2-basic-parser-retrieval": "v2 without the layout-aware parser",
  "v2-sentence-chunks-retrieval": "v2 with 512-token windows instead of section chunks",
  "v2-dense-only-retrieval": "v2 without BM25 fusion",
  "v2-no-router-retrieval": "v2 without the question router",
  "v2-top3-retrieval": "v2 with the legacy context size (top-3, no router)",
  "v2-ocr-forced-retrieval": "Re-OCR every page instead of using the scan's text layer",
  "v2-noise-3-retrieval": "Robustness: 3% simulated OCR character noise",
  "v2-noise-8-retrieval": "Robustness: 8% simulated OCR character noise",
  "v2-dense-noise-8-retrieval": "Robustness: 8% noise, dense retrieval only",
  "legacy-paraphrase-retrieval": "Robustness: questions reworded by a home buyer, legacy",
  "v2-paraphrase-retrieval": "Robustness: questions reworded by a home buyer, v2",
};

const E2E_METRICS = [
  ["answer_accuracy (answerable)", "Correct answers", "of answerable questions"],
  ["evidence_recall@context (what the LLM saw)", "Evidence shown to the model", "of answerable questions"],
  ["abstention_recall (refused or corrected | should refuse)", "Declined or corrected", "of unanswerable or false-premise questions"],
  ["selective_accuracy (right | answered)", "Right when it answered", "of answers given"],
  ["coverage (answered / all)", "Questions answered", "of all questions"],
  ["false_refusal_rate", "Answerable questions refused", "lower is better"],
];

/** Charts lay out in real pixels so text never scales with the viewBox. */
function useWidth(fallback = 760) {
  const ref = useRef(null);
  const [w, setW] = useState(fallback);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el) return;
    setW(Math.max(320, Math.round(el.clientWidth))); // measure before first paint, not on the first observer frame
    const ro = new ResizeObserver(([e]) => setW(Math.max(320, Math.round(e.contentRect.width))));
    ro.observe(el);
    return () => ro.disconnect();
  }, []);
  return [ref, w];
}

const pct = (v, d = 1) => (v == null ? "–" : `${(v * 100).toFixed(d)}%`);
const metric = (rep, key) => rep?.metrics?.[key];
const mrr = (v) => v == null ? "N/A" : v.toFixed(3);

function isDefaultV2(p) {
  return (
    p.name === "v2" && p.parser === "layout" && p.chunker === "section" && p.retrieval === "hybrid" &&
    p.generation === "claims" && p.verify && p.abstain === "calibrated" && !p.noise && p.critic !== "off" &&
    p.top_k === 4 && p.router && p.ocr === "auto"
  );
}

const scoringLabel = (report) => report?.scoring?.method === "reference-judge-v1"
  ? `Reference-based judge (${report.scoring.model})` : "Historical term and number checks";
const comparisonKey = (report) => JSON.stringify([report.models?.llm, report.scoring?.method || "keyword-v1", report.scoring?.model, report.n_questions, report.case_set_sha256]);

/** Pick the reports the headline compares: the newest default run of each pipeline. */
function pickHeadline(reports) {
  const newest = (xs) => [...xs].sort((a, b) => (a.timestamp < b.timestamp ? 1 : -1))[0];
  const pair = (rs) => {
    const candidates = rs.filter((r) => r.pipeline.name === "legacy" || isDefaultV2(r.pipeline));
    const groups = [...new Set(candidates.map(comparisonKey))].map((key) => {
      const matching = candidates.filter((r) => comparisonKey(r) === key);
      return { legacy: newest(matching.filter((r) => r.pipeline.name === "legacy")),
               v2: newest(matching.filter((r) => isDefaultV2(r.pipeline))) };
    });
    const paired = groups.filter((g) => g.legacy && g.v2);
    const choices = paired.length ? paired : groups;
    const timestamp = (g) => [g.legacy?.timestamp || "", g.v2?.timestamp || ""].sort().at(-1);
    return choices.sort((a, b) => timestamp(b).localeCompare(timestamp(a)))[0] || {};
  };
  const main = reports.filter((r) => r.golden === "rera_v1" && !r.incomplete && !r.failures?.error);
  const e2e = main.filter((r) => r.mode === "end-to-end" && r.subset === "core");
  const corePair = pair(e2e);
  const hold = main.filter((r) => r.mode === "end-to-end" && String(r.subset).startsWith("holdout"));
  // one comparison per held-out sample (seed), oldest first; post-hoc replays never headline
  const samples = [...new Set(hold.map((r) => r.subset))].sort().map((subset) => {
    const rs = hold.filter((r) => r.subset === subset);
    const clean = rs.filter((r) => !r.label.includes("-posthoc"));
    const matching = pair(clean);
    return {
      subset,
      ...matching,
      posthoc: matching.v2 && newest(rs.filter((r) => r.label.includes("-posthoc") && isDefaultV2(r.pipeline)
        && comparisonKey(r) === comparisonKey(matching.v2))),
    };
  });
  const ret = main.filter((r) => r.mode === "retrieval-only" && r.subset === "all");
  return {
    legacyE2E: corePair.legacy,
    v2E2E: corePair.v2,
    latestE2E: newest(reports.filter((r) => r.golden === "rera_v1" && r.mode === "end-to-end" &&
      r.subset === "all" && isDefaultV2(r.pipeline))),
    samples,
    v2Ret: newest(ret.filter((r) => r.label === "v2-retrieval" || r.label === "v2-retrieval-current")),
  };
}

/* -------------------------- Metric definitions ------------------------- */

function MetricTable({ report, retrievalOnly = false }) {
  const answered = Math.round((metric(report, "coverage (answered / all)")?.value ?? 0) * report.n_questions);
  const refused = report.n_questions - answered - (report.failures?.error ?? 0);
  const retrieval = [
    ["evidence_recall@context (what the LLM saw)", "Context recall", "Questions with all required evidence in the final context ÷ answerable questions", report.n_answerable],
    ["evidence_recall@10", "Recall@10", "Questions with all required evidence among the top 10 candidates ÷ answerable questions", report.n_answerable],
    ["MRR@10", "MRR@10", "Mean of 1 ÷ rank of the lowest-ranked required evidence, where the first rank is 1 (0 if evidence is missing from top 10)"],
  ];
  const answers = [
    ["answer_accuracy (answerable)", "Answer accuracy", "Correct answers ÷ answerable questions (refusals count as misses)", report.n_answerable],
    ["selective_accuracy (right | answered)", "Selective accuracy", "Correct answers or premise corrections ÷ questions actually answered", answered],
    ["coverage (answered / all)", "Coverage", "Questions actually answered ÷ all evaluated questions", report.n_questions],
    ["false_refusal_rate", "False refusal rate ↓", "Answerable questions refused ÷ answerable questions", report.n_answerable],
    ["abstention_recall (refused or corrected | should refuse)", "Abstention recall", "Correct refusals or premise corrections ÷ questions that should be refused or corrected", report.n_unanswerable],
    ["abstention_precision (should refuse | refused)", "Abstention precision", "Refusals of questions that should be refused or corrected ÷ all refusals", refused],
    ["overall_ok (every question)", "Overall success", "Correct answers, refusals or premise corrections ÷ all evaluated questions", report.n_questions],
  ];
  return (
    <table className="metric-table">
      <thead><tr><th>Metric</th><th>Result</th><th>How it is calculated</th></tr></thead>
      <tbody>
        {(retrievalOnly ? retrieval : [...answers, ...retrieval]).map(([key, label, formula, denominator]) => {
          const m = metric(report, key);
          if (!m) return null;
          return (
            <tr key={key}>
              <th scope="row">{label}</th>
              <td className="metric-result">
                <strong>{m.value == null ? "N/A" : key === "MRR@10" ? mrr(m.value) : pct(m.value)}</strong>
                {m.value != null && denominator > 0 && <span className="mono">{Math.round(m.value * denominator)} / {denominator}</span>}
              </td>
              <td>{formula}</td>
            </tr>
          );
        })}
      </tbody>
    </table>
  );
}

/* --------------------------- Dumbbell (dot + CI) --------------------------- */

let measureCtx;
function measure(text) {
  measureCtx ||= document.createElement("canvas").getContext("2d");
  measureCtx.font = "600 14px Archivo, system-ui, sans-serif";
  return measureCtx.measureText(text).width;
}

function Legend() {
  return (
    <div className="legend" aria-hidden="true">
      <span>
        <i style={{ background: V2 }} /> v2
      </span>
      <span>
        <i style={{ background: LEGACY }} /> legacy
      </span>
    </div>
  );
}

function Dumbbell({ legacy, v2 }) {
  const [tip, setTip] = useState(null);
  const [box, W] = useWidth();
  const narrow = W < 560;
  const L = narrow ? 0 : 250, R = 16, ROW = narrow ? 64 : 46, TOP = 26;
  const rows = E2E_METRICS.filter(([k]) => metric(v2, k) || metric(legacy, k));
  const H = TOP + rows.length * ROW + 8;
  const x = (v) => L + v * (W - L - R);
  const series = [
    ["v2", v2, V2, -7],
    ["legacy", legacy, LEGACY, 7],
  ];
  return (
    <div className="chart" onMouseLeave={() => setTip(null)}>
      <Legend />
      <div ref={box} className="plot">
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Legacy versus v2 on six end-to-end metrics, with 95% confidence intervals">
        {[0, 0.25, 0.5, 0.75, 1].map((t) => (
          <g key={t}>
            <line x1={x(t)} x2={x(t)} y1={TOP - 8} y2={H - 4} className="grid" />
            <text x={x(t)} y={TOP - 14} className="tick" textAnchor="middle">
              {t * 100}%
            </text>
          </g>
        ))}
        {rows.map(([k, label, sub], i) => {
          const cy = TOP + i * ROW + (narrow ? 44 : ROW / 2);
          return (
            <g key={k}>
              <text x={0} y={narrow ? cy - 30 : cy - 2} className="row-label">
                {label}
              </text>
              <text x={narrow ? 8 + measure(label) : 0} y={narrow ? cy - 30 : cy + 14} className="row-sub">
                {narrow ? `· ${sub}` : sub}
              </text>
              {series.map(([name, rep, color, dy]) => {
                const m = metric(rep, k);
                if (!m || m.value == null) return null;
                const [lo, hi] = m.ci95 || [m.value, m.value];
                return (
                  <g key={name}>
                    <line x1={x(lo)} x2={x(hi)} y1={cy + dy} y2={cy + dy} stroke={color} strokeWidth="1.5" strokeLinecap="round" opacity="0.55" />
                    <circle
                      cx={x(m.value)} cy={cy + dy} r="5" fill={color} stroke="#fff" strokeWidth="2"
                      onMouseEnter={() => setTip({ x: x(m.value) / W, y: (cy + dy) / H, name, label, m, n: rep.n_questions })}
                    />
                    <rect
                      x={x(m.value) - 12} y={cy + dy - 12} width="24" height="24" fill="transparent"
                      onMouseEnter={() => setTip({ x: x(m.value) / W, y: (cy + dy) / H, name, label, m, n: rep.n_questions })}
                    />
                  </g>
                );
              })}
            </g>
          );
        })}
      </svg>
      {tip && (
        <div className="tip" style={{ left: `${tip.x * 100}%`, top: `${tip.y * 100}%` }}>
          <strong>{tip.name}</strong> · {tip.label}
          <span className="mono">
            {pct(tip.m.value)} [{pct(tip.m.ci95?.[0], 0)}–{pct(tip.m.ci95?.[1], 0)}]
          </span>
        </div>
      )}
      </div>
      <details className="table-view">
        <summary>Show as table</summary>
        <table>
          <thead>
            <tr>
              <th>Metric</th>
              <th>legacy</th>
              <th>v2</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(([k, label]) => (
              <tr key={k}>
                <td>{label}</td>
                {[legacy, v2].map((rep, j) => {
                  const m = metric(rep, k);
                  return (
                    <td key={j} className="mono">
                      {pct(m?.value)} {m?.ci95 && `[${pct(m.ci95[0], 0)}–${pct(m.ci95[1], 0)}]`}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  );
}

/* ------------------------------ Risk–coverage ------------------------------ */

function RiskCoverage({ v2, legacy }) {
  const rc = v2?.risk_coverage;
  const [hover, setHover] = useState(null);
  const svgRef = useRef(null);
  const [box, W] = useWidth();
  if (!rc?.curve?.length) return <p className="empty-note">Run the v2 end-to-end eval with <code>--calibrate</code> to draw this curve.</p>;
  const H = 300, L = 48, R = 16, T = 16, B = 40;
  const pts = rc.curve;
  const x = (c) => L + c * (W - L - R);
  const thr = v2.calibration?.threshold;
  const op = thr != null ? [...pts].reverse().find((p) => p.threshold >= thr) : null;
  const lc = metric(legacy, "coverage (answered / all)")?.value;
  const ls = metric(legacy, "selective_accuracy (right | answered)")?.value;
  const legacyPt = lc != null && ls != null ? { coverage: lc, risk: 1 - ls } : null;
  // y extent from the data (the curve's tail and the legacy point), on a 10-point grid
  const top = Math.max(...pts.filter((p) => p.coverage >= 0.2).map((p) => p.risk), legacyPt?.risk ?? 0);
  const maxRisk = Math.min(1, Math.max(0.1, Math.ceil((top * 1.2) / 0.1) * 0.1));
  const y = (r) => T + (1 - Math.min(r, maxRisk) / maxRisk) * (H - T - B);
  const path = pts.map((p, i) => `${i ? "L" : "M"}${x(p.coverage).toFixed(1)},${y(p.risk).toFixed(1)}`).join("");

  const onMove = (e) => {
    const box = svgRef.current.getBoundingClientRect();
    const cov = (((e.clientX - box.left) / box.width) * W - L) / (W - L - R);
    let best = pts[0];
    for (const p of pts) if (Math.abs(p.coverage - cov) < Math.abs(best.coverage - cov)) best = p;
    setHover(best);
  };

  return (
    <div className="chart" onMouseLeave={() => setHover(null)}>
      <div className="legend" aria-hidden="true">
        <span>
          <i style={{ background: V2, height: 2 }} /> v2, every confidence threshold
        </span>
        {legacyPt && (
          <span>
            <i style={{ background: LEGACY }} /> legacy (no threshold)
          </span>
        )}
      </div>
      <div ref={box} className="plot">
      <svg ref={svgRef} width={W} height={H} viewBox={`0 0 ${W} ${H}`} onMouseMove={onMove} role="img"
        aria-label={`Risk–coverage curve: wrong-answer rate against share of questions answered. Area under the curve ${rc.aurc}.`}>
        {[0, 0.25, 0.5, 0.75, 1].map((t) => (
          <g key={`x${t}`}>
            <line x1={x(t)} x2={x(t)} y1={T} y2={H - B} className="grid" />
            <text x={x(t)} y={H - B + 18} className="tick" textAnchor="middle">
              {t * 100}%
            </text>
          </g>
        ))}
        {[0, maxRisk / 2, maxRisk].map((t) => (
          <g key={`y${t}`}>
            <line x1={L} x2={W - R} y1={y(t)} y2={y(t)} className="grid" />
            <text x={L - 8} y={y(t) + 4} className="tick" textAnchor="end">
              {Math.round(t * 100)}%
            </text>
          </g>
        ))}
        <text x={(L + W - R) / 2} y={H - 4} className="axis-title" textAnchor="middle">
          questions answered (coverage)
        </text>
        <text x={12} y={T + (H - T - B) / 2} className="axis-title" textAnchor="middle" transform={`rotate(-90 12 ${T + (H - T - B) / 2})`}>
          wrong among answered
        </text>
        <path d={path} fill="none" stroke={V2} strokeWidth="2" strokeLinejoin="round" />
        {op && (
          <g>
            <circle cx={x(op.coverage)} cy={y(op.risk)} r="5.5" fill={V2} stroke="#fff" strokeWidth="2" />
            <text x={x(op.coverage) + 10} y={y(op.risk) - 10} className="point-label">
              operating point · threshold {thr}
            </text>
          </g>
        )}
        {legacyPt && (
          <g>
            <circle cx={x(legacyPt.coverage)} cy={y(legacyPt.risk)} r="5.5" fill={LEGACY} stroke="#fff" strokeWidth="2" />
            <text x={x(legacyPt.coverage) + 10} y={y(legacyPt.risk) + 16} className="point-label">
              legacy
            </text>
          </g>
        )}
        {hover && (
          <g pointerEvents="none">
            <line x1={x(hover.coverage)} x2={x(hover.coverage)} y1={T} y2={H - B} className="crosshair" />
            <circle cx={x(hover.coverage)} cy={y(hover.risk)} r="4" fill="#fff" stroke={V2} strokeWidth="2" />
          </g>
        )}
      </svg>
      {hover && (
        <div className="tip" style={{ left: `${(x(hover.coverage) / W) * 100}%`, top: `${(y(hover.risk) / H) * 100}%` }}>
          answer when confidence ≥ <span className="mono">{hover.threshold}</span>
          <span className="mono">
            coverage {pct(hover.coverage)} · wrong {pct(hover.risk)}
          </span>
        </div>
      )}
      </div>
      <p className="chart-note">
        Each point is a confidence threshold: answer only above it, decline below. Lower and further right is better. Area
        under the curve <span className="mono">{rc.aurc}</span> (lower is better).
      </p>
    </div>
  );
}

/* ------------------------------ Ablation table ------------------------------ */

function Ablations({ reports }) {
  const rows = Object.keys(ABLATION_NOTES)
    .map((label) => reports.find((r) => r.label === label && r.mode === "retrieval-only" && r.subset === "all"))
    .filter(Boolean);
  if (!rows.length) return <p className="empty-note">Run <code>venv/bin/python eval/ablations.py</code> to fill this table.</p>;
  const K = "evidence_recall@context (what the LLM saw)";
  return (
    <div className="ablations" role="table" aria-label="Retrieval ablations">
      <div className="abl-row abl-head" role="row">
        <span role="columnheader">Run</span>
        <span role="columnheader">Evidence shown to the model</span>
        <span role="columnheader" className="num">MRR@10</span>
        <span role="columnheader" className="num">Parse loss</span>
        <span role="columnheader" className="num">Missed</span>
      </div>
      {rows.map((r) => {
        const m = r.metrics[K];
        const f = r.failures || {};
        const main = r.label === "v2-retrieval";
        return (
          <div key={r.label} className={`abl-row ${main ? "is-main" : ""}`} role="row">
            <span role="cell">
              <span className="abl-name mono">{r.label.replace(/-retrieval$/, "")}</span>
              <span className="abl-note">{ABLATION_NOTES[r.label]}</span>
            </span>
            <span role="cell" className="abl-bar">
              <span className="bar-track">
                <i style={{ width: `${m.value * 100}%`, background: main ? V2 : r.pipeline.name === "legacy" ? LEGACY : "#4c544c" }} />
                {m.ci95 && <b style={{ left: `${m.ci95[0] * 100}%`, width: `${(m.ci95[1] - m.ci95[0]) * 100}%` }} />}
              </span>
              <span className="mono">{pct(m.value)}</span>
            </span>
            <span role="cell" className="num mono">{mrr(r.metrics["MRR@10"]?.value)}</span>
            <span role="cell" className="num mono">{f.parse_loss || 0}</span>
            <span role="cell" className="num mono">{(f.retrieval_miss || 0) + (f.ranking_miss || 0) + (f.cutoff_drop || 0) + (f.chunk_split || 0)}</span>
          </div>
        );
      })}
      <p className="chart-note">
        Retrieval only, no LLM calls: {rows[0].n_answerable} answerable questions per run (paraphrase rows: 27). The thin
        band on each bar is its 95% bootstrap interval. <em>Missed</em> counts questions whose evidence never reached the
        model for a reason other than parsing.
      </p>
    </div>
  );
}

/* ---------------------------- End-to-end variants ---------------------------- */

const VARIANT_NOTES = {
  "legacy-20b": "Original pipeline",
  "v2-20b-unchecked": "v2 retrieval and claim format, no verification, no abstention",
  "v2-20b-no-verify": "v2 without claim verification",
  "v2-20b-no-abstain": "v2 without the confidence threshold",
  "v2-20b-before-fixes": "v2 before two verifier fixes found by error analysis",
  "v2-20b-no-critic": "v2 with all verifier fixes, without the critic",
  "v2-20b": "v2, everything on",
};

function Variants({ reports }) {
  const rows = Object.keys(VARIANT_NOTES)
    .map((label) => reports.find((r) => r.label === label && r.mode === "end-to-end" && r.subset === "core" && !r.scoring))
    .filter(Boolean);
  if (rows.length < 2) return null;
  const cols = [
    ["answer_accuracy (answerable)", "Correct"],
    ["selective_accuracy (right | answered)", "Right when answered"],
    ["coverage (answered / all)", "Answered"],
    ["abstention_recall (refused or corrected | should refuse)", "Declined the trap"],
  ];
  return (
    <div className="chart">
      <table className="variants">
        <thead>
          <tr>
            <th>Run</th>
            {cols.map(([, h]) => (
              <th key={h} className="num">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.label} className={r.label === "v2-20b" ? "is-main" : ""}>
              <td>
                <span className="abl-name mono">{r.label}</span>
                <span className="abl-note">{VARIANT_NOTES[r.label]}</span>
              </td>
              {cols.map(([k]) => (
                <td key={k} className="num mono">
                  {pct(r.metrics[k]?.value)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      <p className="chart-note">
        Same {rows[0].n_questions} core questions and the same cached model outputs, so every difference comes from the
        post-processing alone.
      </p>
    </div>
  );
}

/* ------------------------------ Report detail ------------------------------ */

const STAGES = [
  ["ok", "Correct"],
  ["parse_loss", "Evidence lost in parsing"],
  ["chunk_split", "Evidence split across chunks"],
  ["retrieval_miss", "Not retrieved"],
  ["ranking_miss", "Retrieved, ranked too low"],
  ["cutoff_drop", "Dropped by the similarity cut-off"],
  ["false_refusal", "Refused though evidence was shown"],
  ["unverified", "Withheld: claims failed verification"],
  ["generation_error", "Evidence shown, answer wrong"],
  ["abstention_failure", "Answered when it should have declined"],
  ["error", "Run error"],
];

function Detail({ rep }) {
  if (!rep) return null;
  const f = rep.failures || {};
  const known = new Set(STAGES.map(([k]) => k));
  const extra = Object.keys(f).filter((k) => !known.has(k) && k !== "n/a");
  const total = Object.entries(f).filter(([k]) => k !== "n/a").reduce((a, [, v]) => a + v, 0) || 1;
  return (
    <div className="detail">
      <div>
        <h4>Where each question ended up</h4>
        <ul className="stages">
          {[...STAGES, ...extra.map((k) => [k, k])]
            .filter(([k]) => f[k])
            .map(([k, label]) => (
              <li key={k}>
                <span>{label}</span>
                <span className="stage-bar">
                  <i style={{ width: `${(f[k] / total) * 100}%`, background: k === "ok" ? V2 : LEGACY }} />
                </span>
                <span className="mono">{f[k]}</span>
              </li>
            ))}
        </ul>
        {f["n/a"] > 0 && <p className="chart-note">{f["n/a"]} questions have no evidence to trace (unanswerable, retrieval-only).</p>}
      </div>
      <div>
        <h4>By question type</h4>
        <table className="cats">
          <thead>
            <tr>
              <th>Type</th>
              <th className="num">n</th>
              <th className="num">correct</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(rep.by_category || {}).map(([cat, c]) => (
              <tr key={cat}>
                <td>{cat.replace(/_/g, " ")}</td>
                <td className="num mono">{c.n}</td>
                <td className="num mono">{pct(c.ok / c.n, 0)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {rep.claims && (
          <p className="chart-note">
            Claims drafted <span className="mono">{rep.claims.claims}</span>, verified{" "}
            <span className="mono">{rep.claims.verified}</span>; answers that lost a claim{" "}
            <span className="mono">{rep.claims.answers_with_dropped_claims}</span>.
          </p>
        )}
      </div>
    </div>
  );
}

/* ---------------------------------- Page ---------------------------------- */

export default function Evals() {
  const [reports, setReports] = useState(null);
  const [error, setError] = useState(null);
  const [selected, setSelected] = useState(null);

  useEffect(() => {
    fetch("/api/evals")
      .then((r) => (r.ok ? r.json() : Promise.reject(new Error(`${r.status} ${r.statusText}`))))
      .then((d) => setReports(d.reports))
      .catch((e) => setError(e.message));
  }, []);

  const head = useMemo(() => (reports ? pickHeadline(reports) : {}), [reports]);
  const focus = reports?.find((r) => r.name === selected) || head.latestE2E || head.v2Ret || head.v2E2E;
  const golden = head.v2Ret || head.latestE2E || head.v2E2E;

  return (
    <div className="app">
      <aside className="rail" aria-label="Evaluation reports">
        <h1 className="brand">
          SeekAI
          <span className="brand-tag">How often the answer really comes from the document.</span>
        </h1>
        <nav className="rail-nav">
          <a href="#/">Chat</a>
          <a href="#/evals" aria-current="page">
            Evaluation
          </a>
        </nav>
        <section>
          <div className="docs-head">
            Reports <span className="mono">{reports?.length ?? ""}</span>
          </div>
          <ul className="docs">
            {(reports || [])
              .slice()
              .sort((a, b) => (a.mode === b.mode ? a.label.localeCompare(b.label) : a.mode === "end-to-end" ? -1 : 1))
              .map((r) => (
                <li key={r.name} className={`doc report ${focus?.name === r.name ? "is-current" : ""}`}>
                  <button type="button" onClick={() => setSelected(r.name)} aria-pressed={focus?.name === r.name}>
                    <span className="doc-name">{r.label}</span>
                    <span className="doc-meta mono">
                      {r.golden} · {r.subset === "core" ? "core " : String(r.subset).startsWith("holdout") ? "held-out " : ""}
                      {r.n_questions} q · {r.mode === "end-to-end" ? r.models?.llm || "LLM" : "retrieval only"}{r.incomplete ? " · partial" : ""}
                    </span>
                  </button>
                </li>
              ))}
          </ul>
        </section>
        <div className="rail-foot">
          <p>
            Reports are written by <code>eval.py</code> into <code>eval/reports/</code>.
          </p>
        </div>
      </aside>

      <main className="main">
        <header className="top">
          <h2>Evaluation</h2>
          {golden && (
            <span className="mono">
              {golden.golden} · {golden.n_questions} questions · {golden.corpus_docs?.length} documents
            </span>
          )}
        </header>
        <div className="feed evals">
          <div className="feed-inner">
            {error && (
              <div className="banner" role="alert" style={{ margin: "0 0 28px" }}>
                Couldn’t load reports ({error}). Start the API with <code>venv/bin/python -m uvicorn api:app --port 8000</code>.
              </div>
            )}
            {!reports && !error && <p className="empty-note">Loading reports…</p>}
            {reports && (
              <>
                <section className="ev-section">
                  <h3 className="ev-lede">Does the answer come from the document, and does SeekAI know when it doesn’t?</h3>
                  <p className="ev-intro">
                    A hand-checked golden set of {golden?.n_questions} questions over a scanned statute (the RERA Act, 2016)
                    and a born-digital sale agreement. Answerable questions carry evidence quotes that were machine-checked against
                    the PDFs, allowing retrieval failures to be traced to individual stages. Chart intervals are 95% bootstrap.
                  </p>
                  <p className="ev-intro">Each section identifies its dataset, model and scoring method. Scores from different question samples or graders need a matched run for a fair comparison.</p>
                </section>

                {head.v2Ret && (
                  <section className="ev-section">
                    <h3>Current retrieval evaluation</h3>
                    <p className="ev-intro">
                      {head.v2Ret.n_questions} questions evaluated · {head.v2Ret.n_answerable} answerable · {head.v2Ret.n_unanswerable} should refuse or correct. Retrieval only, with no LLM generation or answer grading. Run {head.v2Ret.timestamp}.
                    </p>
                    <MetricTable report={head.v2Ret} retrievalOnly />
                    <p className="chart-note">Recall measures whether the evidence was found. MRR rewards evidence found near the top of the ranked candidates and ranges from 0 to 1.</p>
                  </section>
                )}

                {head.latestE2E && (
                  <section className="ev-section">
                    <h3>Latest end-to-end evaluation{head.latestE2E.incomplete ? " (partial)" : ""}</h3>
                    <p className="ev-intro">
                      {head.latestE2E.n_questions} of {golden?.n_questions} questions evaluated · {head.latestE2E.n_answerable} answerable · {head.latestE2E.n_unanswerable} should refuse or correct.
                      Generation with {head.latestE2E.models?.llm}. {scoringLabel(head.latestE2E)}. Run {head.latestE2E.timestamp}.
                    </p>
                    {head.latestE2E.incomplete && <p className="ev-intro" role="status">The saved run stopped early. The results below describe completed questions only. {head.latestE2E.n_unanswerable === 0 && "Abstention recall is unavailable because no unanswerable or false-premise questions have been evaluated yet."}</p>}
                    <MetricTable report={head.latestE2E} />
                  </section>
                )}

                {(head.v2E2E || head.legacyE2E) && (
                  <section className="ev-section">
                    <h3>Historical core comparison</h3>
                    <p className="ev-intro">
                      {(head.v2E2E || head.legacyE2E)?.n_questions} core questions on {head.v2E2E?.models?.llm || head.legacyE2E?.models?.llm}. {scoringLabel(head.v2E2E || head.legacyE2E)}.
                    </p>
                    <Dumbbell legacy={head.legacyE2E} v2={head.v2E2E} />
                  </section>
                )}

                <section className="ev-section">
                  <h3>Historical verification ablations</h3>
                  <p className="ev-intro">
                    Historical runs graded with term and number checks replayed the same model outputs with checks disabled.
                    The critic caught two unsupported claims and removed one correct answer in those experiments.
                  </p>
                  <Variants reports={reports} />
                </section>

                {head.samples.map((smp, i) => {
                  const any = smp.v2 || smp.legacy;
                  if (!any) return null;
                  const crit = smp.v2?.pipeline?.critic && smp.v2.pipeline.critic !== "off";
                  return (
                    <section className="ev-section" key={smp.subset}>
                      <h3>Historical held-out check {head.samples.length > 1 ? i + 1 : ""}</h3>
                      <p className="ev-intro">
                        {any.n_questions} questions sampled by category from the non-core question set
                        {i > 0 ? " (and not in any earlier sample)" : ""}, on {any.models?.llm}
                        {crit ? ", v2 with the critic" : ""}. {scoringLabel(any)}.
                      </p>
                      <Dumbbell legacy={smp.legacy} v2={smp.v2} />
                      {!any.scoring && (
                        <p className="chart-note">
                          {i === 0
                            ? "Run before the critic and the last verifier fixes. The intervals overlap: v2 is ahead on correct answers but not clearly better, and three of its misses were the verifier rejecting correct claims on the scanned Act."
                            : "A fresh sample, run after every fix, on a model family not used during development. Paired on the same answerable questions, v2 gets 29.6 points more right (95% CI 7 to 52)."}
                          {smp.posthoc && (
                            <>
                              {" "}
                              Replaying the same outputs through the current verifier and critic gives{" "}
                              <span className="mono">{pct(metric(smp.posthoc, "answer_accuracy (answerable)")?.value)}</span>{" "}
                              correct and{" "}
                              <span className="mono">{pct(metric(smp.posthoc, "selective_accuracy (right | answered)")?.value)}</span>{" "}
                              right when answered: post-hoc, not a clean measurement.
                            </>
                          )}
                        </p>
                      )}
                    </section>
                  );
                })}

                <section className="ev-section">
                  <h3>Historical risk and coverage</h3>
                  <p className="ev-intro">
                    v2 scores every answer from how many of its claims were verified and how strong the retrieval was.
                    Answering only above a threshold trades coverage for accuracy. A refit is saved only if it beats the
                    shipped model under leave-one-out cross-validation; on this run it did not, so the curve uses the live
                    scores.
                  </p>
                  <RiskCoverage v2={head.v2E2E} legacy={head.legacyE2E} />
                </section>

                <section className="ev-section">
                  <h3>Historical retrieval ablations</h3>
                  <p className="ev-intro">Each row switches off a v2 feature, changes the retrieval configuration, or stresses the pipeline with noise or reworded questions. The v2 row is the original ablation baseline ({pct(metric(reports.find((r) => r.label === "v2-retrieval" && r.subset === "all"), "evidence_recall@context (what the LLM saw)")?.value)} context recall). The current retrieval rerun is reported above.</p>
                  <Ablations reports={reports} />
                </section>

                <section className="ev-section">
                  <h3>
                    Inside <span className="mono">{focus?.label}</span>
                  </h3>
                  <p className="ev-intro">{focus?.mode === "end-to-end" ? scoringLabel(focus) : "Retrieval-only evaluation"}. Pick another report in the rail to inspect it.</p>
                  {focus?.incomplete && <p className="chart-note" role="status">Partial run, {focus.n_questions} questions completed. {focus.incomplete}</p>}
                  <Detail rep={focus} />
                </section>
              </>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
