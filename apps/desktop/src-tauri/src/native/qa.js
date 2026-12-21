// Injected by the debug-only driver into the embedded production React bundle.
(async () => {
  let step = 0;
  const timings = [];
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
    const action = target.textContent.trim();
    const start = performance.now();
    target.click();
    await sleep(20);
    await until(() => one("main")?.getAttribute("aria-busy") === "false");
    if (action === "Ouvrir" || action === "Enregistrer une copie") timings.push([step, Math.round(performance.now()-start)]);
    await sleep(100);
  };
  const tab = i => document.querySelectorAll(".document-select")[i];
  const choose = async (label, value) => {
    const select = one('select[aria-label="' + label + '"]');
    select.value = value;
    if (select.value !== value) throw new Error();
    select.dispatchEvent(new Event("change", {bubbles:true}));
    await sleep(80);
  };
  const fill = async value => {
    const input=one(".native-inspector input:not([type])");
    if (input.clientHeight < 28 || one('.native-coordinates input')?.clientHeight < 28) throw new Error();
    Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,"value").set.call(input,value);
    input.dispatchEvent(new Event("input",{bubbles:true}));
    await sleep(80);
  };
  const apply = async () => {
    await until(() => rendered() && !button("Appliquer")?.disabled);
    await click(button("Appliquer"));
    await until(rendered);
    if (one('[role="status"]').textContent) throw new Error();
  };
  const report = success => window.__TAURI_INTERNALS__.invoke("native_qa_result", {step, success, timings});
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
    if (button("Rotation +90°").disabled || !button("Supprimer").disabled ||
        !button("Dupliquer").disabled) throw new Error();
    step = 10;
    if (!tab(2) || tab(3)) throw new Error();
    await click(one('[aria-label="Page 2"].sidebar-page'));
    // Switch before the promise resolves. The accepted page must stay on tab 3.
    button("Rotation +90°").click();
    tab(1).click();
    await until(() => one("main").getAttribute("aria-busy")==="false" && one(".document-tab__dirty"));
    if (!button("150 %") || one(".document-tab.is-active .document-tab__dirty")) throw new Error();
    await click(tab(2));
    await click(button("Déplacer avant"));
    await click(button("Ouvrir")); // Re-open the second file: same tab, same view.
    if (tab(3) || !button("150 %") || !one(".status-bar").textContent.includes("copy.pdf")) throw new Error();
    await click(button("Rotation +90°"));
    if (document.querySelectorAll(".document-tab__dirty").length !== 2) throw new Error();
    await click(button("Annuler"));
    if (document.querySelectorAll(".document-tab__dirty").length !== 1) throw new Error();
    await click(tab(2));
    await until(rendered);
    step = 11;
    await click(button("Modifier"));
    await until(() => one(".native-inspector"));
    await fill("DRAFT");
    await apply();
    await fill("QA COMMENT");
    await apply();
    await choose("Objet","");
    await choose("Outil","rectangle");
    await apply();
    await choose("Objet","");
    await choose("Outil","highlight");
    await apply();
    step = 12;
    await click(button("Supprimer l’objet"));
    await click(button("Annuler"));
    await until(rendered);
    await choose("Objet","field:code");
    await fill("BRAVO");
    await apply();
    await choose("Objet","replace");
    await fill("EDIT 2");
    await apply();
    await click(button("Annuler"));
    await click(button("Rétablir"));
    await until(rendered);
    step = 13;
    await click(button("Enregistrer une copie"));
    await until(() => one('[role="status"]').textContent.includes("vérifiée"));
    await click(button("Annuler"));
    if (!one(".document-tab.is-active .document-tab__dirty")) throw new Error();
    await click(button("Rétablir"));
    if (one(".document-tab__dirty")) throw new Error();
    step = 14;
    await click(button("Ouvrir"));
    await until(() => rendered() && tab(3));
    if (!tab(3).title.includes("copy.pdf") || tab(3).title===tab(1).title) throw new Error();
    await click(button("Modifier"));
    await choose("Objet","field:code");
    if (one(".native-inspector input").value !== "BRAVO") throw new Error();
    await choose("Objet","replace");
    if (one(".native-inspector input").value !== "EDIT 2") throw new Error();
    await click(one(".document-tab.is-active .document-close"));
    if (tab(3)) throw new Error();
    step = 15;
    await click(button("Ouvrir"));
    await until(() => rendered() && one(".native-feedback").textContent.includes("Lecture seule"));
    if (!button("Modifier").disabled || !button("Rotation +90°").disabled || !button("Enregistrer une copie").disabled) throw new Error();
    await report(true);
  } catch {
    await report(false);
  }
})();
