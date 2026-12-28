"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ReportView } from "@/components/ReportView";
import { api } from "@/lib/api";
import type { Run } from "@/lib/types";

export default function ReportPage() {
  const { id } = useParams<{ id: string }>();
  const [run, setRun] = useState<Run | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout>;
    let left = false;
    async function load() {
      try {
        const next = await api<Run>(`/research/${id}`);
        if (left) return;
        setRun(next);
        setError("");
        if (next.status === "done" || next.status === "failed") return;
      } catch (e) {
        if (left) return;
        setError((e as Error).message);
      }
      timer = setTimeout(load, 1500);
    }
    load();
    return () => {
      left = true;
      clearTimeout(timer);
    };
  }, [id]);

  if (run?.outcome) return <ReportView run={run} outcome={run.outcome} />;
  return (
    <main className="progress">
      <h1>{run?.question ?? "Loading the report"}</h1>
      {run?.status === "queued" && <p>Waiting for another report to finish.</p>}
      {(error || run?.error) && (
        <p className="error" role="alert">
          {error || run?.error}
        </p>
      )}
      <ol className="log" aria-live="polite">
        {run?.events.map((e) => (
          <li key={e.id}>
            <strong>{e.agent}</strong>
            <span>{e.message}</span>
          </li>
        ))}
      </ol>
      {run?.status === "running" && <p className="working">Working. A report usually takes a minute or two.</p>}
    </main>
  );
}
