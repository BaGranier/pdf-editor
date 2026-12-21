// Injected by the debug-only driver into the embedded production React bundle.
(async () => {
  let step = 0;
  const one = selector => document.querySelector(selector);
  const buttons = () => [...document.querySelectorAll("button")];
  const button = name => buttons().find(b => b.textContent.trim() === name || b.title === name);
  const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
  const until = async predicate => {
    for (let i = 0; i < 150; i++) {
      if (predicate()) return;
      await sleep(50);
    }
    throw new Error();
  };
  const rendered = () => one('[data-render="ready"] canvas')?.width > 0;
  const click = async target => {
    if (!target || target.disabled) throw new Error();
    target.click();
    await sleep(120);
    await until(() => one("main")?.getAttribute("aria-busy") === "false");
  };
  const report = success => window.__TAURI_INTERNALS__.invoke("native_qa_result", {step, success});
  try {
    step = 1;
    await until(() => button("Ouvrir") && !button("Ouvrir").disabled);
    if (!one(".status-bar").textContent.includes("mupdf-1.27.2")) throw new Error();
    step = 2;
    await click(button("Ouvrir"));
    await until(() => rendered() && document.querySelectorAll(".sidebar-page").length === 4);
    step = 3;
    await click(one('[aria-label="Page 2"].sidebar-page'));
    await until(rendered);
    if (one(".status-bar").textContent.includes("Modifié")) throw new Error();
    step = 4;
    await click(button("Rotation +90°"));
    await click(one('[aria-label="Page 4"].sidebar-page'));
    for (let i = 0; i < 3; i++) await click(button("Déplacer avant"));
    await click(one('[aria-label="Page 4"].sidebar-page'));
    await click(button("Supprimer"));
    if (!one(".status-bar").textContent.includes("Modifié")) throw new Error();
    step = 5;
    await click(button("Annuler"));
    if (document.querySelectorAll(".sidebar-page").length !== 4) throw new Error();
    await click(button("Rétablir"));
    await until(() => rendered() && document.querySelectorAll(".sidebar-page").length === 3);
    step = 6;
    await click(button("Enregistrer une copie"));
    await until(() => one('[role="status"]').textContent.includes("annulée"));
    if (!one(".status-bar").textContent.includes("Modifié")) throw new Error();
    await click(button("Enregistrer une copie"));
    await until(() => one('[role="status"]').textContent.includes("vérifiée"));
    if (one(".status-bar").textContent.includes("Modifié")) throw new Error();
    step = 7;
    await click(button("Ouvrir"));
    await until(() => rendered() && one(".status-bar").textContent.includes("copy.pdf") &&
      document.querySelectorAll(".sidebar-page").length === 3);
    step = 8;
    for (const sign of ["−", "−", "+", "+", "+", "+"]) {
      await click(button(sign));
      await until(rendered);
    }
    if (!button("150 %")) throw new Error();
    await click(button("Thème sombre") || button("Thème clair"));
    await click(button("Suivante"));
    await until(rendered);
    step = 9;
    await click(button("Ouvrir"));
    await until(() => rendered() && one(".status-bar").textContent.includes("gref-a.pdf"));
    if (!button("Rotation +90°").disabled || !button("Enregistrer une copie").disabled ||
        !one(".native-feedback").textContent.includes("Lecture seule")) throw new Error();
    await report(true);
  } catch {
    await report(false);
  }
})();
