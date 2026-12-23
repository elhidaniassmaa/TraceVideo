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
    <section>
      {error && <p role="alert">{error}</p>}
      <input placeholder="Filtrer" value={filter} onChange={(e) => setFilter(e.target.value)} />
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
              <td>{v.processing_status}</td>
            </tr>
          ))}
        </tbody>
      </table>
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
      {error && <p role="alert">{error}</p>}
      <dl>
        {Object.entries(stats).map(([key, value]) => (
          <div key={key}>
            <dt>{key}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
