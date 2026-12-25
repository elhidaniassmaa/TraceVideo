import { type FormEvent, useEffect, useMemo, useState } from "react";
import { type Analysis, api, time } from "./api";
import { Mascot } from "./Mascot";
import { Players } from "./Players";

const STEPS = [
  "Lecture des images",
  "Écoute du son",
  "Lecture du texte",
  "Comparaison avec l'archive",
];

function verdict(report: NonNullable<Analysis["report"]>) {
  if (report.error) return { cls: "v-ko", text: `L'analyse a échoué : ${report.error}.` };
  if (!report.found)
    return {
      cls: "v-warn",
      text: "Aucune source fiable retrouvée dans l'archive pour ce fichier.",
    };
  const anomalies = report.anomalies ?? [];
  if (anomalies.length === 0)
    return {
      cls: "v-ok",
      text: "Cette vidéo correspond à une source de l'archive, sans incohérence détectée.",
    };
  const types = [...new Set(anomalies.map((a) => a.type))];
  return {
    cls: "v-ko",
    text: `Vidéo retrouvée, mais ${anomalies.length} incohérence(s) à vérifier : ${types.join(", ")}.`,
  };
}

function Gauge({ label, value }: { label: string; value: number }) {
  return (
    <div className="gauge">
      <span className="gauge-label">{label}</span>
      <div className="gauge-track">
        <div className="gauge-fill" style={{ width: `${Math.round(value * 100)}%` }} />
      </div>
      <span className="gauge-value">{value.toFixed(2)}</span>
    </div>
  );
}

export function Verify() {
  const [analysis, setAnalysis] = useState<Analysis | null>(null);
  const [busy, setBusy] = useState(false);
  const [step, setStep] = useState(0);
  const [error, setError] = useState("");
  const [saved, setSaved] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [hover, setHover] = useState(false);
  const [srt, setSrt] = useState("");
  const [srtName, setSrtName] = useState("");
  const [durations, setDurations] = useState<Record<number, number>>({});

  const suspectUrl = useMemo(
    () => (file ? URL.createObjectURL(file) : ""),
    [file],
  );

  useEffect(() => {
    if (!busy) return;
    const timer = setInterval(() => setStep((s) => Math.min(s + 1, STEPS.length - 1)), 1800);
    return () => clearInterval(timer);
  }, [busy]);

  useEffect(
    () => () => {
      if (suspectUrl) URL.revokeObjectURL(suspectUrl);
    },
    [suspectUrl],
  );

  useEffect(() => {
    if (!analysis?.report?.found) return;
    api<{ id: number; duration_ms: number }[]>("/videos").then(
      (rows) =>
        setDurations(Object.fromEntries(rows.map((r) => [r.id, r.duration_ms]))),
      () => undefined,
    );
  }, [analysis]);

  function drop(list: FileList | null) {
    const first = list?.[0];
    if (first && /^(video|audio|image)\//.test(first.type)) setFile(first);
  }

  async function readSrt(list: FileList | null) {
    const first = list?.[0];
    if (!first) return;
    setSrtName(first.name);
    setSrt(await first.text());
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!file) return;
    setBusy(true);
    setStep(0);
    setError("");
    setSaved("");
    setAnalysis(null);
    try {
      const body = new FormData(event.currentTarget);
      body.set("file", file);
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
  const best = report?.candidates?.[0];
  const v = report ? verdict(report) : null;
  const total = best ? durations[best.video_id] ?? Math.max(best.ref_end_ms, 1) : 1;

  return (
    <section className="verify">
      <form onSubmit={submit} className="card">
        <div
          className={`dropzone${hover ? " dropzone--over" : ""}`}
          onDragOver={(e) => {
            e.preventDefault();
            setHover(true);
          }}
          onDragLeave={() => setHover(false)}
          onDrop={(e) => {
            e.preventDefault();
            setHover(false);
            drop(e.dataTransfer.files);
          }}
        >
          {file ? (
            <video src={suspectUrl} controls playsInline muted />
          ) : (
            <p>Glissez votre vidéo ici, ou choisissez un fichier ci-dessous.</p>
          )}
          <label className="file-label">
            <input type="file" accept="video/*,audio/*,image/*" onChange={(e) => drop(e.target.files)} />
            {file ? file.name : "Choisir un fichier suspect"}
          </label>
        </div>
        <label>
          Légende annoncée
          <textarea name="caption" placeholder="Ex. : inondations à Casablanca en mars 2026" />
        </label>
        <label>
          Sous-titres du suspect (SRT) — facultatif&nbsp;: {srtName || "aucun fichier"}
          <input type="file" accept=".srt,text/plain" onChange={(e) => readSrt(e.target.files)} />
        </label>
        <details>
          <summary>Coller ou corriger le SRT</summary>
          <textarea
            name="subtitles"
            value={srt}
            onChange={(e) => setSrt(e.target.value)}
            placeholder="1&#10;00:00:01,000 --> 00:00:03,000&#10;Texte…"
          />
        </details>
        <button className="corail" disabled={busy || !file}>
          {busy ? "Analyse en cours…" : "Analyser ce fichier"}
        </button>
      </form>

      {busy && (
        <section className="card steps" aria-live="polite">
          <Mascot seeking />
          <ol>
            {STEPS.map((label, i) => (
              <li key={label} className={i === step ? "on" : i < step ? "done" : ""}>
                {label}
              </li>
            ))}
          </ol>
        </section>
      )}

      {error && <p role="alert" className="card alert">{error}</p>}

      {report && v && (
        <article className="result">
          <section className={`verdict ${v.cls}`}>
            <Mascot seeking={false} />
            <div>
              <h2>{v.text}</h2>
              <p className="hint">
                {analysis!.filename} · {report.error ? "échec" : report.status}
              </p>
            </div>
          </section>

          {best && report.found && (
            <>
              <Players
                suspectUrl={suspectUrl}
                suspectName={analysis!.filename}
                refId={best.video_id}
                refStartMs={best.ref_start_ms}
                refTitle={best.title}
              />
              <section className="card">
                <h2>Passage retrouvé dans la référence</h2>
                <div className="frise">
                  <div
                    className="passage"
                    style={{
                      left: `${(best.ref_start_ms / total) * 100}%`,
                      width: `${(Math.max(best.ref_end_ms - best.ref_start_ms, 1) / total) * 100}%`,
                    }}
                  />
                  {(report.anomalies ?? []).map((a, i) => (
                    <span
                      key={i}
                      className="dot"
                      title={`${a.type} à ${time(a.position_ms)}`}
                      style={{ left: `${(Math.min(Math.max(a.position_ms, 0), total) / total) * 100}%` }}
                    />
                  ))}
                </div>
                <p className="hint">
                  {time(best.ref_start_ms)} → {time(best.ref_end_ms)} ·{" "}
                  {(report.anomalies ?? []).length} repère(s) d'incohérence.
                </p>
                <div className="gauges">
                  <Gauge label="Image" value={best.visual} />
                  <Gauge label="Son" value={best.audio} />
                </div>
              </section>
            </>
          )}

          <section className="card">
            <h2>Incohérences</h2>
            {report.anomalies?.length ? (
              <div className="anomalies">
                {report.anomalies.map((a, i) => (
                  <div className="anomaly" key={i}>
                    <header>
                      <span className="badge">{a.type}</span>
                      <span className="hint">à {time(a.position_ms)}</span>
                    </header>
                    <p className="why">{a.justification}</p>
                    <div className="before-after">
                      <blockquote><b>Avant</b> {a.original}</blockquote>
                      <span className="arrow" aria-hidden>→</span>
                      <blockquote><b>Après</b> {a.suspect}</blockquote>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p>Aucune incohérence détectée.</p>
            )}
          </section>

          <details className="card tech">
            <summary>Détails techniques</summary>
            {report.source && (
              <p>
                Source : {report.source.title} · {report.source.location ?? "lieu inconnu"} ·{" "}
                {report.source.publication_date ?? "date inconnue"} ·{" "}
                {report.source.metadata_status}
              </p>
            )}
            {report.orb_inliers !== undefined && (
              <p>Points ORB cohérents : {report.orb_inliers}.</p>
            )}
            {report.transcription && <p>Transcription : {report.transcription}</p>}
            {report.warning && <p className="hint">Note : {report.warning}</p>}
            <h3>{report.found ? "Candidats" : "Pistes explorées (aucune source fiable)"}</h3>
            <table>
              <thead>
                <tr><th>Vidéo</th><th>Image</th><th>Son</th><th>Passage</th></tr>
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
            {!report.found && (
              <p className="hint">
                Ces vidéos ressemblent à la requête : ce sont des pistes, pas des résultats.
              </p>
            )}
          </details>

          <section className="card review">
            <h2>Revue humaine</h2>
            <div className="row">
              <button onClick={() => decide("confirmed")}>Confirmer</button>
              <button onClick={() => decide("rejected")}>Rejeter</button>
              <button onClick={() => decide("uncertain")}>Incertain</button>
              <button onClick={() => window.print()}>Imprimer / PDF</button>
            </div>
            <p aria-live="polite">{saved}</p>
          </section>
        </article>
      )}

      {!busy && !report && (
        <section className="card welcome">
          <Mascot seeking={false} />
          <p>
            Déposez une vidéo : la petite méduse loupe ira chercher sa source dans
            l'archive, puis comparera images, son, texte et contexte.
          </p>
        </section>
      )}
    </section>
  );
}
