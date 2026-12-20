import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { GlobalWorkerOptions } from "pdfjs-dist";
import pdfWorkerUrl from "pdfjs-dist/build/pdf.worker.mjs?url";
import { AppLogo } from "../components/AppLogo";
import { ToolbarIcon } from "../components/ToolbarIcon";
import { OrganizePageThumbnail } from "../components/OrganizePageThumbnail";
import { createInitialPagePlan } from "../organize/pagePlan";
import { systemTheme } from "../viewer/themes";
import { change, dirty, initial, type Action } from "./history";
import { connect, open, save, message } from "./client";
import { Page } from "./Page";
import "../App.css";
import "./native.css";

GlobalWorkerOptions.workerSrc = pdfWorkerUrl;
type Source = Awaited<ReturnType<typeof open>>;

function NativeApp() {
  const [source, setSource] = useState<Source>();
  const [state, setState] = useState(initial([]));
  const [busy, setBusy] = useState(true);
  const [unavailable, setUnavailable] = useState(false);
  const [engine, setEngine] = useState("");
  const [blocked, setBlocked] = useState(false);
  const [notice, setNotice] = useState("Connexion au moteur…");
  const [dark, setDark] = useState(() => systemTheme() === "dark");
  const [zoom, setZoom] = useState(1);
  const {pages, index, revision} = state;
  const modified = dirty(state);
  const editable = !!source && !source.editError;
  const locked = useRef(false);
  const closeState = useRef({busy, modified});
  closeState.current = {busy: busy && !unavailable, modified};

  useEffect(() => {
    void connect().then(build => { setEngine(build); setBusy(false); setNotice(""); }).catch(() => { setUnavailable(true); setNotice("Moteur natif indisponible."); });
    const listener = getCurrentWindow().onCloseRequested(event => {
      if (closeState.current.busy || (closeState.current.modified && !confirm("Quitter sans enregistrer les modifications ?"))) event.preventDefault();
    });
    return () => { void listener.then(stop => stop()); };
  }, []);
  useEffect(() => { document.documentElement.dataset.theme = dark ? "dark" : "light"; }, [dark]);
  useEffect(() => { document.querySelector(".sidebar-page.is-active")?.scrollIntoView({block: "nearest"}); }, [index, pages]);

  function act(action: Action) {
    if (busy || locked.current || (typeof action !== "number" && !editable)) return;
    if (typeof action !== "number") setNotice("");
    setState(current => change(current, action));
  }
  async function file(action: "open" | "save") {
    if (busy || locked.current || (action === "save" && (!editable || blocked))) return;
    if (action === "open" && modified && !confirm("Remplacer le document sans enregistrer les modifications ?")) return;
    locked.current = true;
    setBusy(true);
    setNotice(action === "open" ? "Ouverture…" : "Export en cours…");
    try {
      if (action === "open") {
        const next = await open();
        setState(initial(createInitialPagePlan(next.id, next.name, next.pdf.numPages).pages));
        setSource(next);
        setNotice("");
        await source?.dispose();
      } else {
        await save(pages, revision);
        setState(current => change(current, "saved"));
        setNotice("Copie enregistrée et vérifiée.");
      }
    } catch (error) {
      if (error === "CommitUnknown") setBlocked(true);
      setNotice(message(error));
    } finally { locked.current = false; setBusy(false); }
  }
  useEffect(() => {
    function key(event: KeyboardEvent) {
      const k = event.key.toLowerCase();
      if (event.ctrlKey || event.metaKey) {
        if (k === "o" || k === "s") void file(k === "o" ? "open" : "save");
        else if (k === "z" || k === "y") act(k === "y" || event.shiftKey ? "redo" : "undo");
        else return;
      } else if (k === "arrowleft" || k === "pageup") act(index - 1);
      else if (k === "arrowright" || k === "pagedown") act(index + 1);
      else return;
      event.preventDefault();
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  });

  return <main className="app-shell native-mvp" aria-busy={busy}>
    <header className="toolbar">
      <div className="app-brand"><AppLogo size={24}/><h1>PDF Studio Local</h1></div>
      <div className="toolbar-actions">
        <button disabled={busy} onClick={() => void file("open")}><ToolbarIcon name="open"/> Ouvrir</button>
        <button disabled={busy || !editable || blocked} onClick={() => void file("save")}><ToolbarIcon name="save-as"/> Enregistrer une copie</button>
        <button title="Annuler" disabled={busy || !state.past.length} onClick={() => act("undo")}><ToolbarIcon name="undo"/></button>
        <button title="Rétablir" disabled={busy || !state.future.length} onClick={() => act("redo")}><ToolbarIcon name="redo"/></button>
        <button onClick={() => setDark(!dark)}>{dark ? "Thème clair" : "Thème sombre"}</button>
      </div>
      <strong>Moteur natif expérimental</strong>
    </header>
    <div className="content-area">
      <aside className="document-sidebar">
        <h2>Pages {source && "· " + pages.length}</h2>
        <ol className="sidebar-page-list sidebar-page-list--list">
          {source && pages.map((page, i) => <li key={page.id}>
            <button className={"sidebar-page" + (index === i ? " is-active" : "")}
              aria-current={index === i ? "page" : undefined} aria-label={"Page " + (i + 1)} onClick={() => act(i)}>
              <OrganizePageThumbnail intrinsic pdfDocument={source.pdf} page={page}/>{i + 1}
            </button>
          </li>)}
        </ol>
      </aside>
      <div className="native-stage">
        <div className="native-controls">
          <button disabled={busy || !editable} onClick={() => act("rotate")}>Rotation +90°</button>
          <button disabled={busy || !editable || !index} onClick={() => act("earlier")}>Déplacer avant</button>
          <button disabled={busy || !editable || index >= pages.length - 1} onClick={() => act("later")}>Déplacer après</button>
          <button disabled={busy || !editable || pages.length < 2} onClick={() => act("delete")}>Supprimer</button>
          <button disabled={zoom <= 0.5} onClick={() => setZoom(zoom - 0.25)}>−</button>
          <button title="Zoom 100 %" onClick={() => setZoom(1)}>{zoom * 100} %</button>
          <button disabled={zoom >= 3} onClick={() => setZoom(zoom + 0.25)}>+</button>
        </div>
        {source ? <Page pdf={source.pdf} page={pages[index]} zoom={zoom}/> :
          <section className="app-state-screen"><AppLogo/><h2>Organiser un PDF local</h2>
            <p>Ouvrez un PDF de 25 Mio et 500 pages maximum.</p>
            <p>Un document à la fois. Rotation, déplacement et suppression de pages.</p>
            <p>Édition, formulaires, annotations, biffage, OCR et conversion désactivés dans ce profil.</p>
          </section>}
        <div className="native-feedback"><strong role="status">{notice}</strong>
          {source?.editError && <span>Lecture seule. {message(source.editError)}</span>}
          <span>La suppression retire la page de la vue. Son contenu reste récupérable dans la copie.</span></div>
      </div>
    </div>
    <footer className="status-bar">
      <span className="status-bar__document">{source && source.name + " · " + source.size + " octets"}{modified && " · Modifié"}</span>
      <div className="page-controls">
        <button disabled={!index} onClick={() => act(index - 1)}>Précédente</button>
        {source ? (index + 1) + " / " + pages.length : "—"}
        <button disabled={index >= pages.length - 1} onClick={() => act(index + 1)}>Suivante</button>
      </div>
      <span>{engine || "MuPDF"} · sans OCR ni biffage</span>
    </footer>
  </main>;
}

createRoot(document.getElementById("root")!).render(<NativeApp/>);
