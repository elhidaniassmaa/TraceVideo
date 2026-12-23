export type Candidate = {
  video_id: number;
  title: string;
  score: number;
  visual: number;
  audio: number;
  ref_start_ms: number;
  ref_end_ms: number;
};
export type Anomaly = {
  type: string;
  position_ms: number;
  original: string;
  suspect: string;
  justification: string;
};
export type Analysis = {
  id: number;
  filename: string;
  status: string;
  report: null | {
    status?: string;
    error?: string;
    candidates?: Candidate[];
    anomalies?: Anomaly[];
    source?: Record<string, string | null>;
  };
};

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api${path}`, init);
  if (!response.ok) throw new Error(`Erreur ${response.status}`);
  return response.json() as Promise<T>;
}

export const time = (ms: number) =>
  new Date(Math.max(ms, 0)).toISOString().slice(14, 19);
