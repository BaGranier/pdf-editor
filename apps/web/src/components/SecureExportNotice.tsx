import { useLocale } from "../viewer/locale";

export function SecureExportNotice() {
  const { t } = useLocale();
  return <p className="secure-export-notice">
    <strong>{t("PDF sécurisé aplati")}</strong>{" "}
    {t("Les zones biffées sont supprimées. Le texte restant ne sera plus sélectionnable. Les liens, formulaires et annotations interactives ne seront pas conservés.")}
  </p>;
}
