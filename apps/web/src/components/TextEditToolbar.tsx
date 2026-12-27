import { useEffect, useState } from "react";
import type { PDFDocumentProxy, PDFPageProxy } from "pdfjs-dist";
import { rotatedTextRect, textAngle, textAngles } from "../native/textGeometry";
import { native, unsupported } from "../native/profile";
import { useLocale } from "../viewer/locale";
import type { AddTextEdit, NativeTextEdit } from "../editing/types";
import { ColorPicker } from "./ColorPicker";
import { FontSelector } from "./FontSelector";
import { resolveFontRef } from "../fonts/catalog";

type TextEditToolbarProps = {
  edit: AddTextEdit | NativeTextEdit;
  pdf?: PDFDocumentProxy;
  rotationDelta?: number;
  onUpdate: (patch: Partial<AddTextEdit | NativeTextEdit>) => void;
  onDelete: () => void;
  onLibraryChange?: () => void;
};

export function TextEditToolbar({ edit, pdf, rotationDelta = 0, onUpdate, onDelete, onLibraryChange }: TextEditToolbarProps) {
  const { t: localize } = useLocale();
  const [geometry, setGeometry] = useState<{ pdf: PDFDocumentProxy; page: PDFPageProxy }>();
  const [rotationError, setRotationError] = useState(false);
  useEffect(() => {
    if (!pdf) return;
    let cancelled = false;
    void pdf.getPage(edit.page).then(page => {
      if (!cancelled) setGeometry({ pdf, page });
    }).catch(() => undefined);
    return () => { cancelled = true; };
  }, [pdf, edit.page]);
  const page = geometry && geometry.pdf === pdf && geometry.page.pageNumber === edit.page ? geometry.page : undefined;
  const pageAngle = textAngle((page?.rotate ?? 0) + rotationDelta);
  const fontRef = resolveFontRef(edit.style);
  const supportsVariants = fontRef.startsWith("pdf-standard:");
  return (
    <section className="text-edit-toolbar" aria-label={edit.type === "native_text" ? localize("Propriétés du texte PDF") : localize("Propriétés du texte ajouté")}>
      {native && <p role="status">{edit.type === "native_text" ? "Helvetica · Majuscules latines, chiffres et espaces dans la largeur d’origine." : "Texte ajouté · Courier, une ligne de 256 caractères ASCII ou Latin-1 imprimables maximum, jusqu’à 96 pt."}</p>}
      <FontSelector
        style={edit.style}
        documentFontName={edit.type === "native_text" ? edit.source.sourceFontName : undefined}
        onLibraryChange={onLibraryChange}
        onChange={(font) => onUpdate({ style: { ...edit.style, fontFamily: font.family, fontRef: font.id, bold: font.weight >= 700, fontStyle: font.style }, ...(edit.type === "native_text" ? { fontFallbackReason: undefined } : {}) })}
      />
      {edit.type === "native_text" && edit.fontFallbackReason ? <p className="font-selector__warning" role="status">{edit.fontFallbackReason}</p> : null}
      <label>
        {localize("Taille")}
        <input
          aria-label={localize("Taille du texte")}
          type="number" {...(edit.type === "native_text" ? unsupported : {})}
          min="6"
          max={native ? 96 : 144}
          step="1"
          value={edit.style.fontSize}
          onChange={(event) => {
            const fontSize = Number(event.target.value);

            if (Number.isFinite(fontSize) && fontSize >= 6 && fontSize <= (native ? 96 : 144)) {
              onUpdate({ style: { ...edit.style, fontSize }, autoSize: false });
            }
          }}
        />
      </label>
      {pdf && edit.type === "add_text" && <label>
        {localize("Orientation du texte")}
        <select disabled={!page} value={textAngle(pageAngle - (edit.orientation ?? 0))}
          onChange={event => {
            if (!page) return;
            const orientation = textAngle(pageAngle - Number(event.target.value));
            const rect = rotatedTextRect(edit.rect, edit.orientation ?? 0, orientation);
            const [x0, y0, x1, y1] = page.view;
            const outside = rect.x0 < x0 || rect.y0 < y0 || rect.x1 > x1 || rect.y1 > y1;
            setRotationError(outside);
            if (!outside) onUpdate({ orientation, rect });
          }}>
          {textAngles.map(angle => <option key={angle} value={angle}>{angle}°</option>)}
        </select>
      </label>}
      {rotationError && <p role="alert">{localize("Déplacez le bloc vers le centre de la page avant de le tourner.")}</p>}
      <ColorPicker disabled={native && edit.type === "native_text"} label={localize("Couleur du texte")} value={edit.style.color} onChange={(color) => onUpdate({ style: { ...edit.style, color } })} />
      <button
        type="button"
        aria-label={localize("Gras")}
        aria-pressed={edit.style.bold}
        disabled={!supportsVariants} {...unsupported}
        onClick={() =>
          onUpdate({ style: { ...edit.style, bold: !edit.style.bold } })
        }
      >
        <strong>{localize("G")}</strong>
      </button>
      <button
        type="button"
        aria-label={localize("Italique")}
        aria-pressed={edit.style.fontStyle === "italic"}
        disabled={!supportsVariants} {...unsupported}
        onClick={() => onUpdate({ style: { ...edit.style, fontStyle: edit.style.fontStyle === "italic" ? "normal" : "italic" } })}
      >
        <em>I</em>
      </button>
      <button type="button" className="text-edit-toolbar__delete" onClick={onDelete}>
        {edit.type === "native_text" ? localize("Annuler le remplacement") : localize("Supprimer le bloc")}
      </button>
    </section>
  );
}
