"use client";

import { useState } from "react";
import type { Claim, Outcome, Run, Sentence } from "@/lib/types";

const VERDICT = { supported: "Supported", disputed: "Disputed", unsupported: "Left out" };

export function ReportView({ run, outcome }: { run: Run; outcome: Outcome }) {
  const { report } = outcome;
  const [picked, setPicked] = useState<number[]>([]);
  const numbers = new Map(report.references.map((r) => [r.source.id, r.number]));

  function Cite({ list }: { list: number[] }) {
    if (!list.length) return null;
    const active = list.join() === picked.join();
    return (
      <button
        className="cite"
        aria-pressed={active}
        aria-label={`Show ${list.length === 1 ? "source" : "sources"} ${list.join(", ")}`}
        onClick={() => setPicked(active ? [] : list)}
      >
        {list.join(", ")}
      </button>
    );
  }

  // Called as a function, not as a component, so that the text is not rebuilt on each click.
  const prose = (sentences: Sentence[]) => (
    <p>
      {sentences.map((s, i) => (
        <span key={i} className={s.disputed ? "disputed" : undefined}>
          {s.text}
          {Cite({ list: s.citations })}{" "}
        </span>
      ))}
    </p>
  );

  return (
    <main className="reading">
      <article className="sheet report">
        <h1>{report.title}</h1>
        <p className="question">{report.question}</p>
        {report.sections.length === 0 && (
          <p>
            <strong>No statement could be verified.</strong> The sources that were found do not answer the
            question. Try other words, or add a document that covers the topic.
          </p>
        )}
        {report.summary.length > 0 && <div className="summary">{prose(report.summary)}</div>}
        {report.sections.map((section, i) => (
          <section key={i}>
            <h2>{section.heading}</h2>
            {prose(section.sentences)}
          </section>
        ))}
        {report.table && (
          <section>
            <h2>{report.table.caption}</h2>
            <div className="scroll">
              <table>
                <thead>
                  <tr>
                    {report.table.columns.map((c) => (
                      <th key={c} scope="col">
                        {c}
                      </th>
                    ))}
                    <th scope="col">Sources</th>
                  </tr>
                </thead>
                <tbody>
                  {report.table.rows.map((row, i) => (
                    <tr key={i}>
                      {row.cells.map((cell, j) => (
                        <td key={j}>{cell}</td>
                      ))}
                      <td>{Cite({ list: row.citations })}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        )}
        {report.disputed.length > 0 && (
          <section>
            <h2>Where the sources disagree</h2>
            <ul className="versions">
              {report.disputed.map((d, i) => (
                <li key={i}>
                  <p>
                    {d.statement}
                    {Cite({ list: d.citations })}
                  </p>
                  <p>
                    {d.against}
                    {Cite({ list: d.against_citations })}
                  </p>
                </li>
              ))}
            </ul>
          </section>
        )}
        {report.unanswered.length > 0 && (
          <section>
            <h2>Not answered by the sources</h2>
            <ul className="open">
              {report.unanswered.map((q) => (
                <li key={q}>{q}</li>
              ))}
            </ul>
          </section>
        )}
        <details>
          <summary>All {outcome.claims.length} checked claims</summary>
          <ul className="claims">
            {outcome.claims.map((c) => (
              <ClaimRow key={c.id} claim={c} numbers={numbers} />
            ))}
          </ul>
        </details>
        <details>
          <summary>How this report was made</summary>
          <ol className="log">
            {run.events.map((e) => (
              <li key={e.id}>
                <strong>{e.agent}</strong>
                <span>{e.message}</span>
              </li>
            ))}
          </ol>
        </details>
      </article>

      <aside className="margin">
        <a className="button" href={`/api/research/${run.id}/report.docx`}>
          Download as Word file
        </a>
        <h2>Sources</h2>
        <ol>
          {report.references.map((r) => (
            <li key={r.number} className={picked.includes(r.number) ? "picked" : undefined}>
              <span className="number">{r.number}</span>
              <div>
                {r.source.url ? (
                  <a href={r.source.url} target="_blank" rel="noopener noreferrer">
                    {r.source.title}
                  </a>
                ) : (
                  <strong>{r.source.title}</strong>
                )}
                <small>{r.source.publisher}</small>
                {picked.includes(r.number) && r.quotes.map((q) => <blockquote key={q}>{q}</blockquote>)}
              </div>
            </li>
          ))}
        </ol>
        <p className="hint">
          {report.references.length > 0 && "Select a number in the text to see the quotes used from that source. "}
          {outcome.sources.length} sources read in {outcome.seconds.toFixed(0)} s by {outcome.model}
          {outcome.cost_usd !== null && outcome.cost_usd > 0 && `, about $${outcome.cost_usd.toFixed(3)} at list prices`}.
        </p>
      </aside>
    </main>
  );
}

function ClaimRow({ claim, numbers }: { claim: Claim; numbers: Map<string, number> }) {
  const cited = [...new Set(claim.evidence.map((e) => numbers.get(e.source_id)))];
  return (
    <li className={claim.verdict}>
      <span className="verdict">{VERDICT[claim.verdict]}</span>
      <span className="claim-text">{claim.text}</span>
      <small>{cited.length > 0 && `Source ${cited.join(", ")}`}</small>
    </li>
  );
}
