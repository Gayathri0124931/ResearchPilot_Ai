// The same shapes as in backend/schemas.py

export type Status = "queued" | "running" | "done" | "failed";

export interface RunSummary {
  id: string;
  question: string;
  status: Status;
}

export interface Evidence {
  source_id: string;
  quote: string;
}

export interface Claim {
  id: string;
  text: string;
  evidence: Evidence[];
  verdict: "supported" | "disputed" | "unsupported";
  contradicted_by: Evidence[];
}

export interface Sentence {
  text: string;
  citations: number[];
  disputed: boolean;
}

export interface Reference {
  number: number;
  source: { id: string; title: string; publisher: string; url: string | null };
  quotes: string[];
}

export interface Report {
  title: string;
  question: string;
  summary: Sentence[];
  sections: { heading: string; sentences: Sentence[] }[];
  table: {
    caption: string;
    columns: string[];
    rows: { cells: string[]; citations: number[] }[];
  } | null;
  disputed: { statement: string; citations: number[]; against: string; against_citations: number[] }[];
  unanswered: string[];
  references: Reference[];
}

export interface Outcome {
  report: Report;
  claims: Claim[];
  sources: { id: string }[];
  rounds: number;
  quotes_rejected: number;
  sentences_replaced: number;
  model: string;
  usage: { llm_calls: number; search_credits: number };
  cost_usd: number | null;
  seconds: number;
}

export interface Run extends RunSummary {
  error: string | null;
  events: { id: number; agent: string; message: string }[];
  outcome: Outcome | null;
}

export interface Health {
  model: string;
  web_search: boolean;
}

export interface Share {
  value: number | null;
  good: number;
  total: number;
  low: number | null;
  high: number | null;
}

export interface Benchmark {
  name: string;
  model: string;
  questions: number;
  missing: number;
  complete_answers: Share;
  facts_found: Share;
  citation_precision: Share;
  unanswerable_left_open: Share;
  conflicts_flagged: Share;
  task_completion: Share;
  publishers_per_report: number | null;
  seconds: { mean: number };
  cost_per_report_usd: number | null;
  checker: { name: string; accuracy: Share };
}
