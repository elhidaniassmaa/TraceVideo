import { type FormEvent, useState } from "react";
import { type Analysis, api, time } from "./api";

export function Verify() {
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState("");

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setSaved("");
    setAnalysis(null);
    try {
      const body = new FormData(event.currentTarget);
      const { id } = await api<{ id: number }>("/analyses", { method: "POST", body });
      let result = await api<Analysis>(`/analyses/${id}`);
      while (result.status === "pending") {
        await new Promise((resolve) => setTimeout(resolve, 2000));
        result = await api<Analysis>(`/analyses/${id}`);
      }
      setAnalysis(result);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }

  async function decide(decision: string) {
    try {
      await api(`/analyses/${analysis!.id}/review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ decision }),
      });
      setSaved("Décision enregistrée.");
    } catch (e) {
      setError((e as Error).message);
    }
  }

  const report = analysis?.report;
  return (
    <section>
      <form onSubmit={submit}>
        <label>Fichier suspect <input type="file" name="file" required /></label>
        <label>Légende <textarea name="caption" /></label>
        <label>Sous-titres (SRT) <textarea name="subtitles" /></label>
        <button disabled={busy}>{busy ? "Analyse en cours…" : "Analyser"}</button>
      </form>
      {error && <p role="alert">{error}</p>}
      {report && (
        <article>
          <h2>Fiche de preuves : {analysis!.filename}</h2>
          <p>{report.error ? `Échec : ${report.error}` : report.status}</p>
          {report.source && (
            <p>
              Source : {report.source.title}, {report.source.location ?? "lieu inconnu"},{" "}
              {report.source.publication_date ?? "date inconnue"}
            </p>
          )}
          <h3>Candidats</h3>
          <table>
            <thead>
              <tr><th>Vidéo</th><th>Image</th><th>Audio</th><th>Passage</th></tr>
            </thead>
            <tbody>
              {report.candidates?.map((c) => (
                <tr key={c.video_id}>
                  <td>{c.title}</td>
                  <td>{c.visual.toFixed(2)}</td>
                  <td>{c.audio.toFixed(2)}</td>
                  <td>{time(c.ref_start_ms)} – {time(c.ref_end_ms)}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <h3>Incohérences</h3>
          {report.anomalies?.length ? (
            <ul>
              {report.anomalies.map((a, i) => (
                <li key={i}>
                  <b>{a.type}</b> ({time(a.position_ms)}) : {a.justification}
                  <br />
                  Référence : {a.original} · Suspect : {a.suspect}
                </li>
              ))}
            </ul>
          ) : (
            <p>Aucune incohérence détectée.</p>
          )}
          <button onClick={() => decide("confirmed")}>Confirmer</button>
          <button onClick={() => decide("rejected")}>Rejeter</button>
          <button onClick={() => decide("uncertain")}>Incertain</button>
          <button onClick={() => window.print()}>Imprimer / PDF</button>
          <p>{saved}</p>
        </article>
      )}
    </section>
  );
}
