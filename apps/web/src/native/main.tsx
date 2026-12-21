import { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import { getCurrentWindow } from "@tauri-apps/api/window";
import { GlobalWorkerOptions } from "pdfjs-dist";
import pdfWorkerUrl from "pdfjs-dist/build/pdf.worker.mjs?url";
import { AppLogo } from "../components/AppLogo";
import { ToolbarIcon } from "../components/ToolbarIcon";
import { OrganizePageThumbnail } from "../components/OrganizePageThumbnail";
import { canClose, newTab, update, type Tab } from "./workspace";
import { systemTheme } from "../viewer/themes";
import { change, dirty, initial, type Action } from "./history";
import { connect, open, save, message, release, preview, displayed } from "./client";
import { Page } from "./Page";
import "../App.css";
import "./native.css";

GlobalWorkerOptions.workerSrc = pdfWorkerUrl;

function NativeApp() {
  const [tabs, setTabs] = useState<Tab[]>([]);
  const [active, select] = useState("");
  const tab = tabs.find((t) => t.source.id === active);
  const source = tab?.source;
  const state = tab?.state ?? initial([]);
  const zoom = tab?.zoom ?? 1;
  const [busy, setBusy] = useState(true);
  const [engine, setEngine] = useState("");
  const [blocked, setBlocked] = useState(false);
  const [notice, setNotice] = useState("Connexion au moteur…");
  const [dark, setDark] = useState(() => systemTheme() === "dark");
  const { pages, index, revision } = state;
  const first = Math.min(index, state.anchor);
  const last = Math.max(index, state.anchor);
  const protectedPage = pages.slice(first, last + 1).some((p) => !source?.canDelete[p.sourcePageIndex]);
  const modified = dirty(state);
  const editable = !!source && !source.editError;
  const locked = useRef(false);
  const current = useRef(tabs);
  current.current = tabs;

  useEffect(() => {
    void connect()
      .then((build) => {
        setEngine(build);
        setBusy(false);
        setNotice("");
      })
      .catch(() => setNotice("Moteur natif indisponible."));
    const listener = getCurrentWindow().onCloseRequested((event) => {
      if (locked.current || !canClose(current.current, confirm)) event.preventDefault();
    });
    return () => {
      void listener.then((stop) => stop());
    };
  }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
  }, [dark]);
  useEffect(() => {
    document.querySelector(".sidebar-page.is-active")?.scrollIntoView({ block: "nearest" });
    document
      .querySelector(".document-tab.is-active")
      ?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }, [index, pages, active]);

  function patch(changeTab: (t: Tab) => Tab, id = active) {
    setTabs((all) => update(all, id, changeTab));
  }
  function setZoom(value: number) {
    patch((t) => ({ ...t, zoom: value }));
  }

  async function run(label: string, job: () => Promise<void>, owner = active) {
    if (busy || locked.current) return;
    locked.current = true;
    setBusy(true);
    setNotice(label);
    try {
      await job();
      setNotice("");
    } catch (error) {
      if (error === "CommitUnknown") setBlocked(true);
      if (owner) patch((t) => ({ ...t, notice: message(error) }), owner);
      setNotice(owner ? "" : message(error));
    } finally {
      locked.current = false;
      setBusy(false);
    }
  }
  function act(action: Action, selection?: string) {
    if (
      !source ||
      busy ||
      locked.current ||
      (typeof action !== "number" && !(typeof action === "object" && "range" in action) && !editable)
    )
      return;
    const next = change(state, action);
    if (next === state) return;
    if (typeof action === "number" || (typeof action === "object" && "range" in action)) {
      patch((t) => ({ ...t, state: next, selection: "" }));
      return;
    }
    void run("Vérification de la modification…", async () => {
      const view = await preview(source, next.pages, next.revision, next.items);
      patch((t) => ({
        ...t,
        state: next,
        selection: selection ?? "",
        source: { ...source, ...view },
        notice: "",
      }));
      void source.task.destroy();
    });
  }
  function file(action: "open" | "save") {
    if (action === "open")
      return run(
        "Ouverture…",
        async () => {
          const next = await open();
          if ("existing" in next) {
            if (!tabs.some((t) => t.source.id === next.existing)) throw "Conflict";
            select(next.existing);
          } else {
            setTabs((all) => [...all, newTab(next)]);
            select(next.id);
          }
        },
        "",
      );
    if (editable && !blocked)
      return run("Export en cours…", async () => {
        await save(pages, revision, state.items);
        patch((t) => ({ ...t, state: change(t.state, "saved"), notice: "Copie enregistrée et vérifiée." }));
      });
  }
  function close(target: Tab) {
    if (busy || !canClose([target], confirm)) return;
    const { id, task } = target.source;
    void run(
      "Fermeture…",
      async () => {
        await release(id);
        setTabs((all) => all.filter((t) => t.source.id !== id));
        select((selected) =>
          selected === id
            ? ((tabs[tabs.indexOf(target) + 1] ?? tabs[tabs.indexOf(target) - 1])?.source.id ?? "")
            : selected,
        );
        void task.destroy();
      },
      id,
    );
  }
  function cycle(step: number) {
    if (!tab) return;
    const id = tabs[(tabs.indexOf(tab) + step + tabs.length) % tabs.length].source.id;
    select(id);
    document.querySelector<HTMLButtonElement>(`[data-document-id="${id}"]`)?.focus();
  }
  useEffect(() => {
    function key(event: KeyboardEvent) {
      if (
        event.target instanceof HTMLElement &&
        event.target.closest("input,textarea,select,[contenteditable=true]")
      )
        return;
      const k = event.key.toLowerCase();
      if (event.ctrlKey || event.metaKey) {
        if (k === "tab") cycle(event.shiftKey ? -1 : 1);
        else if (k === "w" && tab) close(tab);
        else if (k === "o" || k === "s") void file(k === "o" ? "open" : "save");
        else if (k === "z" || k === "y") act(k === "y" || event.shiftKey ? "redo" : "undo");
        else return;
      } else if (
        event.target instanceof HTMLElement &&
        event.target.closest(".document-tabs") &&
        ["arrowleft", "arrowright"].includes(k)
      ) {
        cycle(k === "arrowleft" ? -1 : 1);
      } else if (k === "arrowleft" || k === "pageup") act(index - 1);
      else if (k === "arrowright" || k === "pagedown") act(index + 1);
      else return;
      event.preventDefault();
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  });

  return (
    <main className="app-shell native-mvp" aria-busy={busy}>
      <header className="toolbar">
        <div className="app-brand">
          <AppLogo size={24} />
          <h1>PDF Studio Local</h1>
        </div>
        <div className="toolbar-actions">
          <button disabled={busy} onClick={() => void file("open")}>
            <ToolbarIcon name="open" /> Ouvrir
          </button>
          <button disabled={busy || !editable || blocked} onClick={() => void file("save")}>
            <ToolbarIcon name="save-as" /> Enregistrer une copie
          </button>
          <button
            disabled={!editable || busy}
            aria-pressed={!!tab?.editing}
            onClick={() => patch((t) => ({ ...t, editing: !t.editing }))}
          >
            Modifier
          </button>
          <button
            aria-label="Annuler"
            title="Annuler"
            disabled={busy || !state.past.length}
            onClick={() => act("undo")}
          >
            <ToolbarIcon name="undo" />
          </button>
          <button
            aria-label="Rétablir"
            title="Rétablir"
            disabled={busy || !state.future.length}
            onClick={() => act("redo")}
          >
            <ToolbarIcon name="redo" />
          </button>
          <button onClick={() => setDark(!dark)}>{dark ? "Thème clair" : "Thème sombre"}</button>
        </div>
        <strong>Moteur natif expérimental</strong>
        {!!tabs.length && (
          <nav className="document-tabs" aria-label="Documents ouverts">
            <div className="document-tabs__scroll">
              {tabs.map((t, i) => {
                const { id, name } = t.source;
                const label =
                  tabs.filter((other) => other.source.name === name).length > 1
                    ? name + " · " + (i + 1)
                    : name;
                return (
                  <div key={id} className={"document-tab" + (active === id ? " is-active" : "")}>
                    <button
                      className="document-select"
                      data-document-id={id}
                      aria-current={active === id}
                      title={label}
                      onClick={() => select(id)}
                    >
                      <span className="document-title">{label}</span>
                      {dirty(t.state) && (
                        <span className="document-tab__dirty" aria-label="Modifié">
                          ●
                        </span>
                      )}
                    </button>
                    <button
                      className="document-close"
                      disabled={busy}
                      onClick={() => close(t)}
                      aria-label={"Fermer " + label}
                    >
                      ×
                    </button>
                  </div>
                );
              })}
            </div>
          </nav>
        )}
      </header>
      <div className="content-area">
        <aside className="document-sidebar">
          <h2>Pages {source && "· " + pages.length}</h2>
          <ol className="sidebar-page-list sidebar-page-list--list">
            {source &&
              pages.map((page, i) => (
                <li key={page.id}>
                  <button
                    className={"sidebar-page" + (index === i ? " is-active" : "")}
                    aria-current={index === i ? "page" : undefined}
                    aria-label={"Page " + (i + 1)}
                    aria-pressed={i >= first && i <= last}
                    onClick={(e) => act(e.shiftKey ? { range: i } : i)}
                  >
                    <OrganizePageThumbnail intrinsic pdfDocument={source.pdf} page={displayed(page)} />
                    {i + 1}
                  </button>
                </li>
              ))}
          </ol>
        </aside>
        <div className="native-stage">
          <div className="native-controls">
            <button disabled={busy || !editable} onClick={() => act("rotate")}>
              Rotation +90°
            </button>
            <button disabled={busy || !editable || !first} onClick={() => act("earlier")}>
              Déplacer avant
            </button>
            <button disabled={busy || !editable || last >= pages.length - 1} onClick={() => act("later")}>
              Déplacer après
            </button>
            <button
              disabled={busy || !editable || protectedPage || last - first + 1 === pages.length}
              onClick={() => act("delete")}
            >
              Supprimer
            </button>
            <button
              disabled={busy || !source?.canDuplicate || pages.length >= 500}
              onClick={() => act("duplicate")}
            >
              Dupliquer
            </button>
            <button
              disabled={busy || !source?.canDuplicate || pages.length >= 500}
              onClick={() => act("blank")}
            >
              Page vierge
            </button>
            <button aria-label="Réduire le zoom" disabled={zoom <= 0.5} onClick={() => setZoom(zoom - 0.25)}>
              −
            </button>
            <button title="Zoom 100 %" onClick={() => setZoom(1)}>
              {zoom * 100} %
            </button>
            <button aria-label="Agrandir le zoom" disabled={zoom >= 3} onClick={() => setZoom(zoom + 0.25)}>
              +
            </button>
          </div>
          {source ? (
            <Page
              key={active + "/" + revision + "/" + index}
              pdf={source.pdf}
              page={displayed(pages[index])}
              zoom={zoom}
              editor={
                tab?.editing && editable
                  ? {
                      pageId: pages[index].id,
                      items: state.items,
                      revision,
                      busy,
                      selection: tab.selection,
                      controls: pages[index].id.includes("-blank")
                        ? null
                        : source.controls[pages[index].sourcePageIndex],
                      select: (id) => patch((t) => ({ ...t, selection: id })),
                      commit: (items, id) => act({ items }, id),
                    }
                  : undefined
              }
            />
          ) : (
            <section className="app-state-screen">
              <AppLogo />
              <h2>Organiser un PDF local</h2>
              <p>Ouvrez un PDF de 25 Mio et 500 pages maximum.</p>
              <p>Six onglets au maximum, 50 Mio au total. Rotation, déplacement et suppression de pages.</p>
              <p>
                Modifier permet d’ajouter des annotations et de renseigner les champs pris en charge. Aucune
                restauration après fermeture.
              </p>
            </section>
          )}
          <div className="native-feedback">
            <strong role="status">{notice || tab?.notice}</strong>
            {source?.editError && <span>Lecture seule. {message(source.editError)}</span>}
            {editable && !source.canDuplicate && (
              <span>Pages liées ou annotées · duplication et ajout indisponibles.</span>
            )}
            {editable && protectedPage && <span>Suppression bloquée · champ ou destination de lien.</span>}
            <span>
              Maj + clic pour sélectionner une plage. La suppression retire la page de la vue. Son contenu
              reste récupérable dans la copie.
            </span>
          </div>
        </div>
      </div>
      <footer className="status-bar">
        <span className="status-bar__document">
          {source && source.name + " · " + source.size + " octets"}
          {modified && " · Modifié"}
        </span>
        <div className="page-controls">
          <button disabled={!index} onClick={() => act(index - 1)}>
            Précédente
          </button>
          {source ? index + 1 + " / " + pages.length : "—"}
          <button disabled={index >= pages.length - 1} onClick={() => act(index + 1)}>
            Suivante
          </button>
        </div>
        <span>{engine || "MuPDF"} · sans OCR ni biffage</span>
      </footer>
    </main>
  );
}

createRoot(document.getElementById("root")!).render(<NativeApp />);
