const PDF_EXTENSION = /(?:\.pdf)+$/i;
const FORBIDDEN_FILE_NAME_CHARACTERS = /[<>:"/\\|?*\u0000-\u001f\u007f]/g;
const WINDOWS_RESERVED_NAME = /^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?$/i;

export type PdfFileNameResult =
  | { fileName: string; error: null }
  | { fileName: null; error: string };

function cleanStem(value: string) {
  const cleaned = value
    .replace(FORBIDDEN_FILE_NAME_CHARACTERS, "-")
    .trim()
    .replace(/[. ]+$/g, "");

  if (!cleaned) {
    return "";
  }

  return WINDOWS_RESERVED_NAME.test(cleaned) ? `_${cleaned}` : cleaned;
}

export function normalizePdfFileName(value: string): PdfFileNameResult {
  const trimmed = value.trim();
  const withoutExtension = trimmed.replace(PDF_EXTENSION, "");
  const stem = cleanStem(withoutExtension);

  if (!stem) {
    return {
      fileName: null,
      error: "Saisissez un nom de fichier avant d'enregistrer.",
    };
  }

  return { fileName: `${stem}.pdf`, error: null };
}

export function getSuggestedPdfSaveName(
  currentFileName: string,
  workingSaveName: string | null = null,
) {
  if (workingSaveName) {
    const normalizedWorkingName = normalizePdfFileName(workingSaveName);
    if (normalizedWorkingName.fileName) {
      return normalizedWorkingName.fileName;
    }
  }

  const currentResult = normalizePdfFileName(currentFileName.replace(/\.(?:png|jpe?g|webp)$/i, ""));
  const currentStem = currentResult.fileName?.slice(0, -4) || "document";

  return currentStem.toLocaleLowerCase().endsWith("-modifie")
    ? `${currentStem}.pdf`
    : `${currentStem}-modifie.pdf`;
}

// A native suggestion is a portable basename. The destination itself is
// selected in the system dialog and is never constructed from this input.
export const NATIVE_COPY_NAME = "copie.pdf";

export function validateNativePdfName(value: string): PdfFileNameResult {
  const suffix = value.match(/(?:\.pdf)+$/i)?.[0];
  const stem = suffix ? value.slice(0, -suffix.length) : value;
  if (!stem.trim()) {
    return { fileName: null, error: "Saisissez un nom de fichier avant d'enregistrer." };
  }
  const fileName = stem + (suffix?.slice(0, 4) ?? ".pdf");
  const device = stem.split(".")[0].replace(/ +$/, "");
  if (/[<>:"/\\|?*\p{Cc}\p{Surrogate}]/u.test(value) || /^ |[. ]$/.test(stem) ||
      /^(con|prn|aux|nul|conin\$|conout\$|(?:com|lpt)[1-9¹²³])$/i.test(device) ||
      new TextEncoder().encode(fileName).length > 255) {
    return { fileName: null, error: "Nom de fichier PDF invalide. Saisissez un nom local valide, sans dossier ni nom réservé." };
  }
  return { fileName, error: null };
}
