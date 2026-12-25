import { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import { Dashboard, Library } from "./Pages";
import { Verify } from "./Verify";
import { Mascot } from "./Mascot";
import "./style.css";

const pages = { verifier: "Vérifier", archive: "Bibliothèque", stats: "Tableau de bord" };

function App() {
  const [page, setPage] = useState<keyof typeof pages>("verifier");
  return (
    <>
      <header className="shore">
        <Mascot seeking={false} />
        <div>
          <h1>TraceVideo</h1>
          <p className="tagline">Retrouver la source d'une vidéo, image, son et texte.</p>
        </div>
        <nav>
          {Object.entries(pages).map(([key, label]) => (
            <button
              key={key}
              className={page === key ? "on" : ""}
              onClick={() => setPage(key as keyof typeof pages)}
            >
              {label}
            </button>
          ))}
        </nav>
      </header>
      <main>
        {page === "verifier" && <Verify />}
        {page === "archive" && <Library />}
        {page === "stats" && <Dashboard />}
      </main>
    </>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
