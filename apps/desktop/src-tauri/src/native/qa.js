// Kept pure so the refusal oracle can be exercised without a WebView.
function checkWidgetControls(remove, duplicate, check) {
  check(Boolean(remove && duplicate), "widget controls", "present", remove && duplicate ? "present" : "missing");
  check(Boolean(remove?.disabled), "widget deletion", "disabled", remove?.disabled ? "disabled" : "enabled");
  check(Boolean(duplicate?.disabled), "widget duplication", "disabled", duplicate?.disabled ? "disabled" : "enabled");
}
// Debug-only interaction with the shared production workspace and real IPC.
(async () => {
  let step = 0;
  const timings = [];
  let diagnostic = { name: "startup", expected: "completion", obtained: "pending", code: "PENDING" };
  const stepNames = { 1:"conversion availability", 2:"open source", 3:"zoom and organize", 4:"organize pages", 5:"undo redo", 6:"save as", 7:"open second source", 8:"theme and zoom", 9:"widget refusal", 10:"document isolation", 11:"annotations", 111:"text placement", 112:"text overflow", 113:"text history", 12:"form and native text", 13:"form lock", 14:"reopen edited document", 141:"radio history", 142:"radio save", 143:"reopen radio", 144:"open conversion source", 145:"convert docx", 146:"convert txt", 147:"convert html", 148:"convert png", 149:"convert jpeg", 150:"convert visual docx", 151:"import pages", 152:"unsupported graph refusal", 15:"protected document" };
  const check = (condition, name, expected, obtained) => {
    diagnostic = { name, expected, obtained, code: condition ? "OK" : "ASSERTION" };
    if (!condition) throw new Error("QA_DIAGNOSTIC");
  };
  const one = selector => document.querySelector(selector);
  const all = selector => [...document.querySelectorAll(selector)];
  const label = name => one('button[aria-label="' + name + '"]');
  const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
  const until = async (predicate, expected = "required condition reached", observe = () => "condition false") => {
    for (let i = 0; i < 160; i++) {
      if (predicate()) return;
      await sleep(50);
    }
    diagnostic = { name: stepNames[step], expected, obtained: observe(), code: "TIMEOUT" };
    throw new Error("QA_DIAGNOSTIC");
  };
  const rendered = () => one('[data-render-state="ready"] canvas')?.width > 0;
  const click = async target => {
    check(target && !target.disabled, stepNames[step], "control present and enabled", target ? "control disabled" : "control missing");
    target.click();
    await sleep(90);
  };
  const tab = i => all(".document-select")[i];
  const dirty = () => all(".document-tab__dirty").length;
  const open = async n => {
    const start = performance.now();
    await click(label("Ouvrir un PDF"));
    await until(() => all(".document-select").length === n && rendered(), `${n} tabs and rendered page`,
      () => `${all(".document-select").length} tabs and ${rendered() ? "rendered" : "pending"} page`);
    timings.push([step, Math.round(performance.now()-start)]);
  };
  const tool = async (group, item) => {
    await click(label(group));
    await until(() => label(item), `tool available ${item}`);
    await click(label(item));
  };
  const organize = () => tool("Pages","Organiser");
  const read = () => tool("Pages","Revenir à la lecture");
  const fill = async (el, value) => {
    Object.getOwnPropertyDescriptor(Object.getPrototypeOf(el),"value").set.call(el,value);
    el.dispatchEvent(new Event("input",{bubbles:true}));
    await sleep(90);
  };
  const lockForm = async () => {
    await click(one(".pdf-form-lock-control"));
    await click(one(".pdf-form-lock-popover__persistent button"));
    await click(one('[aria-labelledby="form-lock-title"] button:last-child'));
  };
  const report = success => window.__TAURI_INTERNALS__.invoke("native_qa_result", {step, success, timings, diagnostic});
  try {
    step=1;
    await until(() => label("Ouvrir un PDF"));
    await click(label("Conversion"));
    if (!label("OCR").disabled || !label("OCR").title.includes("native")) throw new Error();
    await click(label("Conversion"));
    step=2;
    await open(1);
    step=3;
    await click(label("Augmenter le zoom"));
    if (dirty()) throw new Error();
    await organize();
    step=4;
    await click(label("Tourner la page 2 vers la droite"));
    for (let i=4; i>1; i--) await click(label("Déplacer la page "+i+" vers la gauche"));
    await click(label("Supprimer la page 4"));
    if (dirty()!==1) throw new Error();
    step=5;
    await click(label("Annuler"));
    if (all(".organize-page").length!==4) throw new Error();
    await click(label("Rétablir"));
    if (all(".organize-page").length!==3) throw new Error();
    await read();
    step=6;
    await click(one(".file-menu > button"));
    await click(all('[role="menuitem"]').find(el => el.textContent.includes("Enregistrer sous")));
    const name=one(".save-as-dialog input");
    if (name?.value !== "copie.pdf") throw new Error();
    await fill(name, "CON.pdf");
    await click(one(".save-as-dialog button[type=submit]"));
    await until(() => one(".save-as-dialog [role=alert]")?.textContent.includes("invalide"));
    await fill(name, "Épreuve QA.PDF");
    await click(one(".save-as-dialog button[type=submit]"));
    await until(() => one(".save-as-dialog [role=alert]")?.textContent.includes("annulée"));
    if (dirty()!==1 || name.value !== "Épreuve QA.PDF") throw new Error();
    await click(one(".save-as-dialog button[type=submit]"));
    await until(() => !dirty() && one(".export-read-feedback")?.textContent.includes("vérifiée"));
    step=7;
    await open(2);
    step=8;
    await click(label("Paramètres"));
    const select=one('select[aria-label="Thème de l’interface"]');
    select.value="dark";
    select.dispatchEvent(new Event("change",{bubbles:true}));
    await click(label("Paramètres"));
    await click(label("Augmenter le zoom"));
    step=9;
    await open(3);
    await organize();
    const removable=label("Supprimer la page 1");
    check(removable && !removable.disabled, "GREF A1 deletion", "enabled", removable ? "disabled" : "missing");
    const remove=label("Supprimer la page 2");
    const duplicate=label("Dupliquer la page 2");
    checkWidgetControls(remove, duplicate, check);
    const plan=() => all(".organize-page").map(p=>[p.dataset.rotation,p.querySelector(".organize-page__source").title]);
    const before=JSON.stringify(plan());
    remove.click();
    duplicate.click();
    await sleep(100);
    const unchanged=JSON.stringify(plan())===before && !dirty() && label("Annuler")?.disabled && label("Rétablir")?.disabled;
    check(unchanged, "widget refusal state", "unchanged and clean", unchanged ? "unchanged and clean" : "changed or dirty");
    await click(label("Tourner la page 2 vers la droite"));
    await click(label("Déplacer la page 2 vers la gauche"));
    await read();
    step=10;
    await click(label("Ouvrir un PDF"));
    await until(() => tab(1).getAttribute("aria-current")==="true");
    if (tab(3) || dirty()!==1 || one(".document-tab.is-active .document-tab__dirty")) throw new Error();
    await click(tab(2));
    await until(() => rendered() && one('[data-form-field="code"]'));
    step=11;
    await tool("Annotations","Commentaire");
    const layer=one(".pdf-edit-layer");
    // GREF A2: CropBox [12 8 225 160], clockwise quarter-turn. Choose
    // PDF targets before dispatch. WebKit truncates synthetic clientY to
    // whole CSS pixels, Chromium preserves fractions only for PointerEvent.
    const at = (type, x, y) => {
      const bounds=layer.getBoundingClientRect();
      if (!bounds.width || !bounds.height) throw new Error();
      const EventType=type==="click" ? MouseEvent : PointerEvent;
      const event=new EventType(type,{bubbles:true,button:0,detail:0});
      Object.defineProperties(event,{
        clientX:{value:bounds.left+(y-8)*bounds.width/152},
        clientY:{value:bounds.top+(x-12)*bounds.height/213},
      });
      layer.dispatchEvent(event);
    };
    at("pointerdown",86.25,73);
    await until(() => one(".comment-dialog textarea"));
    await fill(one(".comment-dialog textarea"),"QA COMMENT");
    await click(all(".comment-dialog button").find(b=>b.textContent.trim()==="Ajouter"));
    await tool("Formes et images","Rectangle");
    at("click",26.25,23); // Default 160 × 120 box, clamped to crop bottom.
    await until(() => one(".pdf-shape-edit"));
    await click(label("Sélection"));
    // Supply a deterministic selection rectangle for the rotated fixture.
    // The shared toolbar creates the actual edit, exported through real IPC.
    const anchor=document.createRange();
    anchor.selectNodeContents(one(".pdf-text-layer"));
    window.dispatchEvent(new CustomEvent("pdf-text-markup-selection", { detail: {
      page:2, displayPage:1, rects:[{x0:58.5,y0:73,x1:178.5,y1:95}], anchor,
    }}));
    await until(() => label("Surligner"));
    await click(label("Surligner"));
    step=111;
    await tool("Texte","Ajouter du texte");
    at("click",12,154);
    await until(() => one(".pdf-text-edit textarea"));
    const text=one(".pdf-text-edit textarea");
    await fill(text,"QA TEXT");
    text.blur();
    await until(() => one(".text-edit-toolbar"));
    const orientation=all(".text-edit-toolbar label").find(el => el.textContent.startsWith("Orientation du texte"))?.querySelector("select");
    if (orientation.value !== "0") throw new Error();
    const size=one('input[aria-label="Taille du texte"]');
    step=112;
    await fill(size,"60");
    await until(() => text.getAttribute("aria-invalid")==="true");
    step=113;
    await fill(size,"12");
    await until(() => one(".pdf-text-edit svg text")?.textContent==="QA TEXT");
    await click(label("Annuler"));
    await until(() => text.getAttribute("aria-invalid")==="true");
    await click(label("Rétablir"));
    await until(() => one(".pdf-text-edit svg text"));
    step=12;
    await fill(one('[data-form-field="code"]'),"BRAVO");
    await tool("Texte","Modifier le texte existant");
    await until(() => label("Modifier le texte « GREF A2 »"));
    label("Modifier le texte « GREF A2 »").dispatchEvent(new MouseEvent("dblclick",{bubbles:true}));
    await until(() => one(".native-text-editor textarea"));
    await fill(one(".native-text-editor textarea"),"EDIT 2");
    await click(one(".native-text-editor__actions button:last-child"));
    await click(label("Annuler"));
    await click(label("Rétablir"));
    step=13;
    await lockForm();
    if (!one('[data-form-field="code"]').readOnly) throw new Error();
    await click(label("Enregistrer"));
    await until(() => !dirty() && one(".export-read-feedback")?.textContent.includes("vérifiée"));
    await click(label("Annuler"));
    if (!dirty()) throw new Error();
    await click(label("Rétablir"));
    if (dirty()) throw new Error();
    step=14;
    await open(4);
    await until(() => one('[data-form-field="code"]')?.value==="BRAVO");
    if (all('[data-comment-id^="note-"]').length!==1) throw new Error();
    if (!one('[data-form-field="code"]').readOnly) throw new Error();
    await click(one('[data-comment-id^="note-"]'));
    const message = one(".comment-inspector textarea");
    if (!message || message.readOnly || message.value!=="QA COMMENT") throw new Error();
    message.focus();
    await fill(message, "Révisé");
    message.blur();
    await until(() => dirty()===1);
    await click(label("Annuler"));
    if (dirty()) throw new Error();
    await tool("Texte","Modifier le texte existant");
    await until(() => label("Modifier le texte « EDIT 2 »"));
    await click(one(".document-tab.is-active .document-close"));
    if (tab(3)) throw new Error();
    step=141;
    await open(4);
    const radios=() => all('[data-form-field="plan"]');
    await until(() => radios().length===2);
    if (!radios()[0].checked || dirty()) throw new Error();
    await click(radios()[1]);
    await lockForm();
    if (!radios()[1].checked || !radios().every(b=>b.disabled) || dirty()!==1) throw new Error();
    await click(label("Annuler"));
    if (!radios()[1].checked || radios()[1].disabled || dirty()!==1) throw new Error();
    await click(label("Annuler"));
    if (!radios()[0].checked || dirty()) throw new Error();
    await click(label("Rétablir"));
    await click(label("Rétablir"));
    if (!radios()[1].disabled || !radios()[1].checked || dirty()!==1) throw new Error();
    step=142;
    await click(label("Enregistrer"));
    await until(() => one(".export-read-feedback")?.textContent.includes("annulée"));
    if (!radios()[1].disabled || !radios()[1].checked || dirty()!==1) throw new Error();
    await click(label("Enregistrer"));
    await until(() => !dirty() && one(".export-read-feedback")?.textContent.includes("vérifiée"));
    step=143;
    await open(5);
    await until(() => radios().length===2);
    radios()[0].click();
    await sleep(100);
    if (!radios().every(b=>b.disabled) || !radios()[1].checked || dirty()) throw new Error();
    await click(one(".document-tab.is-active .document-close"));
    await click(one(".document-tab.is-active .document-close"));
    step=144;
    await open(4);
    for (const [i,format] of ["docx","txt","html","png","jpeg","visual"].entries()) {
      step=145+i;
      await tool("Conversion","Convertir");
      const formatSelect=one(format==='visual' ? 'select[id$="-docx-mode"]' : '.ocr-dialog__form select');
      formatSelect.value=format;
      formatSelect.dispatchEvent(new Event("change",{bubbles:true}));
      await sleep(100);
      if (format==="jpeg") await fill(one(".ocr-dialog__form input[id$='-pages']"),"2");
      await click(one(".ocr-dialog__submit"));
      await until(() => one(".export-read-feedback")?.textContent.includes("Conversion enregistrée"));
    }
    step=151;
    await organize();
    await click(one(".organize-add-pages button"));
    await click(all(".external-page")[1]);
    await click(all(".external-page")[0]);
    await click(one(".organize-add-pages__actions button"));
    if (all(".organize-page").length!==4) throw new Error();
    await click(label("Annuler"));
    if (all(".organize-page").length!==2) throw new Error();
    await click(label("Rétablir"));
    await click(label("Déplacer la page 3 vers la gauche"));
    await click(label("Tourner la page 2 vers la droite"));
    await read();
    await click(label("Enregistrer"));
    await until(() => !dirty() && one(".export-read-feedback")?.textContent.includes("vérifiée"));
    await click(one(".document-tab.is-active .document-close"));
    step=15;
    await open(4);
    await until(() => one(".status-bar").textContent.includes("Lecture seule"));
    await click(label("Pages"));
    if (!label("Organiser").disabled || !label("Enregistrer").disabled) throw new Error();
    await click(label("Pages"));
    step=152;
    await open(5);
    await organize();
    const unsupported=label("Supprimer la page 1");
    const unsupportedCopy=label("Dupliquer la page 1");
    check(unsupported?.disabled && unsupportedCopy?.disabled, "unsupported graph", "deletion and duplication disabled",
      `${unsupported?.disabled ? "disabled" : "other"} deletion and ${unsupportedCopy?.disabled ? "disabled" : "other"} duplication`);
    const protectedPlan=JSON.stringify(plan());
    unsupported.click();
    unsupportedCopy.click();
    const protectedState=JSON.stringify(plan())===protectedPlan && !dirty() && label("Annuler")?.disabled && label("Rétablir")?.disabled;
    check(protectedState, "unsupported graph state", "unchanged and clean", protectedState ? "unchanged and clean" : "changed or dirty");
    step=15;
    await report(true);
  } catch (error) {
    if (error?.message !== "QA_DIAGNOSTIC") {
      const line = /:(\d+):\d+/.exec(String(error?.stack ?? ""))?.[1] ?? "unknown";
      diagnostic = { name: `${stepNames[step] ?? "unknown step"} line ${line}`, expected: "step operation succeeds", obtained: "failed", code: "OPERATION" };
    }
    await report(false);
  }
})();
