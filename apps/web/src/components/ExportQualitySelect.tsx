import { unsupported } from "../native/profile";
import { EXPORT_QUALITY_LABELS, type ExportQuality } from "../saving/exportOptions";
import { useLocale } from "../viewer/locale";

type Props = {
  value: ExportQuality;
  onChange: (quality: ExportQuality) => void;
  disabled?: boolean;
};

export function ExportQualitySelect({ value, onChange, disabled }: Props) {
  const { t } = useLocale();

  return (
    <label className="export-quality-select">
      <span>{t("Profil de compression")}</span>
      <select value={value} onChange={(event) => onChange(event.currentTarget.value as ExportQuality)} disabled={disabled} {...unsupported}>
        {Object.entries(EXPORT_QUALITY_LABELS).map(([id, label]) => (
          <option key={id} value={id}>{t(label)}</option>
        ))}
      </select>
    </label>
  );
}

export function ExportQualityHelp({ secureExport }: { secureExport?: boolean }) {
  const { t } = useLocale();
  return <p>{secureExport
    ? t("Résolution du PDF aplati : 200 DPI en Qualité maximale, 180 DPI en Équilibré et 100 DPI en Taille réduite. La compression intervient après le remplacement des pixels biffés.")
    : t("Qualité maximale conserve les images. Équilibré et Taille réduite recompressent les images et réduisent leur résolution ; texte et formes restent vectoriels.")}</p>;
}
