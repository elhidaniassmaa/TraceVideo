export type Candidate = {
  video_id: number;
  title: string;
  source_url: string | null;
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
  status?: string;
};
export type Analysis = {
  id: number;
  filename: string;
  status: string;
  report: null | {
    status?: string;
    error?: string;
    found?: boolean;
    warning?: string;
    transcription?: string;
    orb_inliers?: number;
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

export const videoFile = (id: number) => `/api/videos/${id}/file`;
