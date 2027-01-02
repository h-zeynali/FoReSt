import { scopeHeaders } from "./scope";
export type Pack = {
  id: number;
  activity: string;
  version: number;
  created_at: string;
  revisions: number[];
};
export type Item = {
  rev: number;
  kind: string;
  text: string;
  source: string;
  approved_at: string;
};
export type Draft = {
  id: string;
  pack: number;
  prompt: string;
  provider: string | null;
  model: string | null;
};
export type Quote = { rev: number; first: number; last: number; path: boolean };
export type ExchangeExcerpt = {
  request_id: string;
  response_id: string | null;
  start: number;
  end: number;
};
export type Options = {
  extra_packs?: number[];
  entity?: string | null;
  exchanges?: ExchangeExcerpt[];
  purpose: string;
  terms: string | null;
  coverage: "minimal" | "standard" | "comprehensive";
  limit: number | null;
  output: string;
  include: number[];
  pin: number[];
  exclude: number[];
  competing: number[];
  quotes: Quote[];
  checkpoint: number | null;
  fields: string[];
  compare: number | null;
};
export type PackEntity = {
  id: string;
  kind: "person" | "topic";
  name: string;
  detail: string;
};
export type Review = {
  material: string;
  stamp: string;
  blocked: boolean;
  manifest: {
    options: Options;
    selected: number[];
    size: number;
    limit: number;
    decisions: {
      rev: number;
      preferred: boolean;
      matches: string[];
      reason: string;
    }[];
  };
};
export type Suggestion = {
  id: string;
  start: number;
  end: number;
  kind: "question" | "proposal";
  statement: string;
};
export type SavedReview = Suggestion & {
  created: string;
  decision: "approved" | "rejected" | null;
  decided: string | null;
  revision: number | null;
};
export type Answer = {
  id: string;
  text: string;
  received_at: string;
  reviews?: SavedReview[];
};
export type Entry = Draft & {
  approved_at: string;
  responses: Answer[];
  assembly?: Review;
};
export async function local(path: string, body?: object) {
  const result = await fetch(path, {
    headers: scopeHeaders,
    method: body ? "POST" : "GET",
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(10000),
  });
  if (!result.ok) throw Error(String(result.status));
  return result.json();
}
