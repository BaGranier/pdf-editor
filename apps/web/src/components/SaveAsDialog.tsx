import { ExportQualityHelp, ExportQualitySelect } from "./ExportQualitySelect";
import { type ExportQuality } from "../saving/exportOptions";
import { SecureExportNotice } from "./SecureExportNotice";
import { useLocale } from "../viewer/locale";
import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import { normalizePdfFileName, validateNativePdfName } from "../saving/fileName";

type SaveAsDialogProps = {
  suggestedName: string;
  isSaving: boolean;
  secureExport?: boolean;
  desktop: boolean;
  native?: boolean;
  onAbort?: () => void;
  errorMessage: string | null;
  onCancel: () => void;
  onSave: (fileName: string, quality: ExportQuality) => Promise<boolean>;
};

export function SaveAsDialog({
  suggestedName,
  isSaving,
  secureExport,
  desktop,
  native,
  onAbort,
  errorMessage,
  onCancel,
  onSave,
}: SaveAsDialogProps) {
  const { t: localize } = useLocale();
  const titleId = useId();
  const triggerRef = useRef(document.activeElement as HTMLElement | null);
  const nameRef = useRef<HTMLInputElement | null>(null);
  useEffect(() => {
    nameRef.current?.focus();
    return () => { triggerRef.current?.focus({ preventScroll: true }); };
  }, []);
  const errorId = useId();
  const [fileName, setFileName] = useState(suggestedName);
  const [quality, setQuality] = useState<ExportQuality>("maximum");
  const [validationError, setValidationError] = useState<string | null>(null);
  const displayedError = validationError ?? errorMessage;

  useEffect(() => {
    setFileName(suggestedName);
    setValidationError(null);
  }, [suggestedName]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const normalized = native ? validateNativePdfName(fileName) : normalizePdfFileName(fileName);

    if (!normalized.fileName) {
      setValidationError(normalized.error);
      return;
    }

    if (!native) setFileName(normalized.fileName);
    setValidationError(null);
    await onSave(normalized.fileName, quality);
  }

  return (
    <div className="unsaved-dialog-backdrop" role="presentation">
      <form
        className="unsaved-dialog save-as-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        onSubmit={(event) => void handleSubmit(event)}
        onKeyDown={(event) => {
          event.stopPropagation();
          if (event.key === "Escape" && !isSaving) { event.preventDefault(); onCancel(); }
          if (event.key === "Tab") {
            const controls = [...event.currentTarget.querySelectorAll<HTMLElement>(":is(input, select, button):not(:disabled)")];
            const first = controls[0], last = controls[controls.length - 1];
            if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last?.focus(); }
            else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first?.focus(); }
          }
        }}
      >
        <h2 id={titleId}>{localize("Enregistrer sous")}</h2>
        <p>{desktop ? localize("Choisissez la destination dans la boîte de dialogue système.") : localize("Le navigateur choisit le dossier de téléchargement. Vérifiez la copie avant de confirmer l’enregistrement dans l’éditeur.")}</p>
        {secureExport ? <SecureExportNotice /> : null}
        <label htmlFor={`${titleId}-file-name`}>{localize("Nom du fichier")}</label>
        <input
          id={`${titleId}-file-name`}
          ref={nameRef}
          type="text"
          value={fileName}
          onChange={(event) => {
            setFileName(event.currentTarget.value);
            setValidationError(null);
          }}
          aria-describedby={displayedError ? errorId : undefined}
          aria-invalid={(native ? validationError : displayedError) ? "true" : undefined}
          autoFocus
          disabled={isSaving}
        />
        {!native && <>
          <ExportQualitySelect value={quality} onChange={setQuality} disabled={isSaving} />
          <ExportQualityHelp secureExport={secureExport} />
        </>}
        {displayedError ? (
          <p id={errorId} className="save-as-dialog__error" role="alert">
            {localize(displayedError)}
          </p>
        ) : null}
        <div className="unsaved-dialog__actions">
          <button type="button" onClick={isSaving ? onAbort : onCancel} disabled={isSaving && !onAbort}>
            {localize("Annuler")}
          </button>
          <button type="submit" disabled={isSaving}>
            {isSaving ? localize("Enregistrement…") : localize("Enregistrer")}
          </button>
        </div>
      </form>
    </div>
  );
}
