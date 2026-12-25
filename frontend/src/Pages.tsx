import { useEffect, useState } from "react";
import { api, time } from "./api";

type Video = {
  id: number;
  title: string;
  language: string | null;
  location: string | null;
  duration_ms: number;
  processing_status: string;
};

const LABELS: Record<string, string> = {
  videos: "vidéos",
  frames: "images extraites",
  audio_segments: "segments audio",
  bytes: "volume archivé",
  analyses: "analyses",
};

type Row = { label?: string; total: number };
type Details = {
  processing: Row[];
  anomalies: Row[];
  jobs: { kind: string; status: string; total: number }[];
  quality: { name: string; result: string; total: number }[];
};

export function Library() {
  const [videos, setVideos] = useState<Video[]>([]);
  const [filter, setFilter] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    api<Video[]>("/videos").then(setVideos, (e) => setError(e.message));
  }, []);
  const shown = videos.filter((v) =>
    `${v.title} ${v.location} ${v.language}`.toLowerCase().includes(filter.toLowerCase()),
  );
  return (
    <section className="card">
      {error && <p role="alert" className="alert">{error}</p>}
      <input
        className="filter"
        placeholder="Filtrer par titre, lieu ou langue"
        value={filter}
        onChange={(e) => setFilter(e.target.value)}
      />
      <div className="table-wrap">
        <table>
          <thead>
            <tr><th>Titre</th><th>Lieu</th><th>Langue</th><th>Durée</th><th>État</th></tr>
          </thead>
          <tbody>
            {shown.map((v) => (
              <tr key={v.id}>
                <td>{v.title}</td>
                <td>{v.location ?? "inconnu"}</td>
                <td>{v.language ?? "inconnue"}</td>
                <td>{time(v.duration_ms)}</td>
                <td><span className="badge">{v.processing_status}</span></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

export function Dashboard() {
  const [stats, setStats] = useState<Record<string, number>>({});
  const [details, setDetails] = useState<Details | null>(null);
  const [error, setError] = useState("");
  useEffect(() => {
    api<Record<string, number>>("/stats").then(setStats, (e) => setError(e.message));
    api<Details>("/stats/details").then(setDetails, () => undefined);
  }, []);
  const tables: [string, Row[]][] = details
    ? [
        ["États des vidéos", details.processing],
        ["Anomalies détectées", details.anomalies],
        [
          "Traitements",
          details.jobs.map((j) => ({ label: `${j.kind} · ${j.status}`, total: j.total })),
        ],
        [
          "Contrôles qualité",
          details.quality.map((q) => ({ label: `${q.name} · ${q.result}`, total: q.total })),
        ],
      ]
    : [];
  return (
    <section>
      {error && <p role="alert" className="card alert">{error}</p>}
      <div className="stats">
        {Object.entries(stats).map(([key, value]) => (
          <div className="card stat" key={key}>
            <dt>{LABELS[key] ?? key}</dt>
            <dd>
              {key === "bytes"
                ? `${(value / 1e9).toFixed(2)} Go`
                : value.toLocaleString("fr-FR")}
            </dd>
          </div>
        ))}
      </div>
      {tables.map(([title, rows]) => (
        <div className="card" key={title}>
          <h2>{title}</h2>
          {rows.length ? (
            <div className="table-wrap">
              <table>
                <tbody>
                  {rows.map((r) => (
                    <tr key={`${title}-${r.label}`}>
                      <td>{r.label}</td>
                      <td><span className="badge">{r.total}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p className="hint">Rien à afficher pour l'instant.</p>
          )}
        </div>
      ))}
    </section>
  );
}
