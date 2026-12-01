export const EXPORT_QUALITY_LABELS = { maximum: "Qualité maximale", balanced: "Équilibré", small: "Taille réduite" } as const;
export type ExportQuality = keyof typeof EXPORT_QUALITY_LABELS;
export type ExportOptions = {
  quality: ExportQuality;
  flattenForms: boolean;
  flattenAnnotations: boolean;
  openPassword: string;
  ownerPassword: string;
  allowPrinting: boolean;
  allowModification: boolean;
};

export function compressionOptions(quality: ExportQuality): ExportOptions | undefined {
  if (quality === "maximum") return undefined;
  return {
    quality,
    flattenForms: false,
    flattenAnnotations: false,
    openPassword: "",
    ownerPassword: "",
    allowPrinting: true,
    allowModification: true,
  };
}
