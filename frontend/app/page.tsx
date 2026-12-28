"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { type FormEvent, useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Health, RunSummary } from "@/lib/types";

const EXAMPLE =
  "Analyse the impact of generative AI on the Indian automobile industry. Identify major companies, recent developments, opportunities and risks.";
const STATUS = { queued: "Waiting", running: "In progress", done: "Finished", failed: "Failed" };

interface Upload {
  id: string;
  name: string;
  shortened: boolean;
}

export default function Home() {
  const router = useRouter();
  const [question, setQuestion] = useState("");
  const [useWeb, setUseWeb] = useState(true);
  const [files, setFiles] = useState<Upload[]>([]);
  const [runs, setRuns] = useState<RunSummary[]>([]);
  const [health, setHealth] = useState<Health | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api<RunSummary[]>("/research").then(setRuns, (e) => setError(e.message));
    api<Health>("/health").then(
      (h) => {
        setHealth(h);
        setUseWeb(h.web_search);
      },
      () => {},
    );
  }, []);

  async function upload(list: FileList) {
    setError("");
    setBusy(true);
    try {
      for (const file of Array.from(list).slice(0, 5 - files.length)) {
        const form = new FormData();
        form.append("file", file);
        const document = await api<Upload>("/documents", form);
        setFiles((old) => [...old, document]);
      }
    } catch (e) {
      setError((e as Error).message);
    }
    setBusy(false);
  }

  async function start(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const { id } = await api<{ id: string }>("/research", {
        question,
        use_web: useWeb,
        document_ids: files.map((f) => f.id),
      });
      router.push(`/r/${id}`);
    } catch (e) {
      setError((e as Error).message);
      setBusy(false);
    }
  }

  return (
    <main className="home">
      <form onSubmit={start} className="sheet ask">
        <h1>What do you want researched?</h1>
        <p>
          The question is split into tasks and researched in parallel. Every statement is checked against its
          source, and whatever fails the check stays out of the report.
        </p>
        <textarea
          aria-label="Research question"
          rows={4}
          maxLength={600}
          value={question}
          placeholder="Write a full question, with the place and time you mean"
          onChange={(e) => setQuestion(e.target.value)}
        />
        {!question && (
          <button type="button" className="link" onClick={() => setQuestion(EXAMPLE)}>
            Use an example question
          </button>
        )}
        <fieldset>
          <legend>Sources</legend>
          <label className="check">
            <input
              type="checkbox"
              checked={useWeb}
              disabled={health !== null && !health.web_search}
              onChange={(e) => setUseWeb(e.target.checked)}
            />
            Search the web
          </label>
          {health && !health.web_search && (
            <p className="hint">Web search needs a Tavily key. Set TAVILY_API_KEY in the .env file.</p>
          )}
          <label className="file">
            <input
              type="file"
              multiple
              accept=".pdf,.docx,.txt,.md"
              disabled={busy || files.length >= 5}
              onChange={(e) => {
                if (e.target.files?.length) upload(e.target.files);
                e.target.value = "";
              }}
            />
            Add your own documents
          </label>
          <span className="hint">PDF, Word or text, up to 5 files of 10 MB</span>
          <ul className="files">
            {files.map((f) => (
              <li key={f.id}>
                <span>
                  {f.name}
                  {f.shortened && <small> Only the first 20,000 characters are used</small>}
                </span>
                <button
                  type="button"
                  className="link"
                  aria-label={`Remove ${f.name}`}
                  onClick={() => setFiles(files.filter((x) => x.id !== f.id))}
                >
                  Remove
                </button>
              </li>
            ))}
          </ul>
        </fieldset>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <button className="primary" disabled={busy || question.trim().length < 10}>
          Start research
        </button>
        {health?.model === "extractive-baseline" && (
          <p className="hint">
            No Gemini key is set, so the baseline answers. It copies sentences from the sources and is not a
            language model.
          </p>
        )}
      </form>
      <section className="past">
        <h2>Your reports</h2>
        {runs.length === 0 && <p className="hint">Finished reports appear here.</p>}
        <ul>
          {runs.map((r) => (
            <li key={r.id}>
              <Link href={`/r/${r.id}`}>{r.question}</Link>
              <small className={r.status}>{STATUS[r.status]}</small>
            </li>
          ))}
        </ul>
        <p className="hint credit">
          Made by <a href="https://github.com/Gayathri0124931">Atmakuri Sai Gayathri</a>
        </p>
      </section>
    </main>
  );
}
