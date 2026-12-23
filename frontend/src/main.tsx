import { StrictMode, useState } from "react";
import { createRoot } from "react-dom/client";
import { Dashboard, Library } from "./Pages";
import { Verify } from "./Verify";
import "./style.css";

const pages = { verifier: "Vérifier", archive: "Bibliothèque", stats: "Tableau de bord" };

function App() {
  const [page, setPage] = useState<keyof typeof pages>("verifier");
  return (
    <main>
      <h1>TraceVideo</h1>
      <nav>
        {Object.entries(pages).map(([key, label]) => (
          <button key={key} onClick={() => setPage(key as keyof typeof pages)}>
            {label}
          </button>
        ))}
      </nav>
      {page === "verifier" && <Verify />}
      {page === "archive" && <Library />}
      {page === "stats" && <Dashboard />}
    </main>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
