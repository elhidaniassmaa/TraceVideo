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
  const [error, setError] = useState("");
  useEffect(() => {
    api<Record<string, number>>("/stats").then(setStats, (e) => setError(e.message));
  }, []);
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
    </section>
  );
}
