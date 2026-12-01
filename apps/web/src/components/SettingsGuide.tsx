import { useEffect, useState } from "react";
import { getVersion } from "@tauri-apps/api/app";
import { isDesktopRuntime } from "../api/backend";
import { useLocale } from "../viewer/locale";

const guide = {
  fr: [
    ["Démarrer", "Ouvrez un ou plusieurs PDF. Passez d’un document à l’autre par les onglets, puis utilisez les miniatures, le zoom et la recherche pour vous déplacer."],
    ["Modifier", "Les outils permettent d’ajouter du texte, des commentaires, une signature graphique, des dessins et des formes. Dans Pages, Organiser permet de déplacer, tourner, dupliquer ou retirer des pages du plan."],
    ["Rechercher et biffer", "Dans Biffage et tampons, choisissez Biffer puis Rechercher et biffer. Sélectionnez les occurrences et appliquez le biffage. Vérifiez les zones sur les pages avant de générer la copie."],
    ["Enregistrer et exporter", "Sans biffage, l’export PDF standard conserve le texte sélectionnable. Avec des zones validées, Enregistrer sous et Exporter produisent une copie sécurisée aplatie. Rouvrez la copie pour vérifier les zones et conservez l’original à part."],
    ["Limites du biffage", "La copie aplatie perd la couche de texte et d’OCR, les liens, les formulaires interactifs, les annotations et les balises d’accessibilité. Un OCR externe peut lire le texte qui reste visible."],
    ["Données et aide", "Sur Desktop, l’application utilise le moteur PDF embarqué sur la boucle locale. En web, les opérations d’export et d’OCR utilisent l’adresse du moteur configurée pour ce déploiement. Si le moteur Desktop ne démarre pas, l’écran d’erreur indique le chemin du journal. Lors d’un export refusé, lisez le motif et vérifiez les zones et le plan de pages."],
  ],
  en: [
    ["Get started", "Open one or more PDFs. Switch documents with the tabs, then use thumbnails, zoom and search to navigate."],
    ["Edit", "Add text, comments, a visual signature, drawings or shapes. In Pages, use Organize to move, rotate, duplicate or remove pages from the plan."],
    ["Find and redact", "In Redaction and stamps, choose Redact and then Find and redact. Select the matches and apply the redaction. Check the areas on the pages before generating the copy."],
    ["Save and export", "Without redactions, standard PDF export keeps selectable text. With confirmed areas, Save As and Export create a secure flattened copy. Reopen the copy to check the areas and keep the original separately."],
    ["Redaction limits", "The flattened copy loses text and OCR layers, links, interactive forms, annotations and accessibility tags. External OCR can read text that remains visible."],
    ["Data and help", "Desktop uses the bundled PDF engine over loopback. Web export and OCR use the engine address configured for the deployment. If the desktop engine fails to start, its error screen shows the log path. When an export is refused, read the reason and check the areas and page plan."],
  ],
} as const;

export function SettingsGuide() {
  const { locale, t } = useLocale();
  const desktop = isDesktopRuntime();
  const [version, setVersion] = useState<string | null>(null);
  useEffect(() => {
    if (!desktop) return;
    let active = true;
    void getVersion().then(
      (value) => { if (active) setVersion(value); },
      () => undefined,
    );
    return () => { active = false; };
  }, [desktop]);
  const os = navigator.userAgent + " " + navigator.platform;
  const platform = !desktop ? "Web" : /Windows|Win32/i.test(os) ? "Windows" : /Linux/i.test(os) ? "Linux" : "Desktop";
  return <details className="settings-guide">
    <summary>{t("Guide et à propos")}</summary>
    <h3>{t("À propos")}</h3>
    <p>PDF Editor · {platform} · {desktop ? version ?? t("Version indisponible") : import.meta.env.VITE_APP_VERSION}</p>
    <h3>{t("Guide d’utilisation")}</h3>
    <dl>{guide[locale].map(([label, explanation]) =>
      <div key={label}><dt>{label}</dt><dd>{explanation}</dd></div>,
    )}</dl>
  </details>;
}
