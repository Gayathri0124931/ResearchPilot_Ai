"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Benchmark, Share } from "@/lib/types";

const share = (s: Share) => (s.value === null ? "n/a" : `${(s.value * 100).toFixed(1)}% (${s.good} of ${s.total})`);

const ROWS: [string, (b: Benchmark) => string][] = [
  ["Questions answered completely", (b) => share(b.complete_answers)],
  ["Required facts found", (b) => share(b.facts_found)],
  ["Citations that support their sentence", (b) => share(b.citation_precision)],
  ["Unanswerable questions left open", (b) => share(b.unanswerable_left_open)],
  ["Conflicts between sources pointed out", (b) => share(b.conflicts_flagged)],
  ["Research tasks completed", (b) => share(b.task_completion)],
  ["Accuracy of the fact checker", (b) => share(b.checker.accuracy)],
  ["Publishers cited per report", (b) => b.publishers_per_report?.toFixed(1) ?? "n/a"],
  ["Average time per report", (b) => `${b.seconds.mean.toFixed(1)} s`],
  ["Model cost per report", (b) => (b.cost_per_report_usd === null ? "Unknown" : `$${b.cost_per_report_usd.toFixed(5)}`)],
];

export default function BenchmarkPage() {
  const [runs, setRuns] = useState<Benchmark[] | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api<Benchmark[]>("/benchmarks").then(setRuns, (e) => setError(e.message));
  }, []);

  return (
    <main className="benchmark">
      <h1>How reliable is it?</h1>
      <p>
        Measured on questions with known answers, over a fixed collection of invented articles, so no model can
        answer from memory. The extractive baseline copies sentences and is not a language model.
      </p>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {runs?.length === 0 && <p className="hint">No results yet. Run python -m backend.evaluation.benchmark.</p>}
      {runs && runs.length > 0 && (
        <div className="scroll sheet">
          <table>
            <thead>
              <tr>
                <th scope="col">Metric</th>
                {runs.map((r) => (
                  <th scope="col" key={r.name}>
                    {r.model === "extractive-baseline" ? "Extractive baseline" : r.model}
                    {r.missing > 0 && <small className="failed">Not complete: {r.missing} questions missing</small>}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {ROWS.map(([label, value]) => (
                <tr key={label}>
                  <th scope="row">{label}</th>
                  {runs.map((r) => (
                    <td key={r.name}>{value(r)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  );
}
