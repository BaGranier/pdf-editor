import type { AddTextEdit } from "../editing/types";
import { textAngles, textSize } from "./textGeometry";

// Match pdf-core/editing.rs: Courier advances 600/1000 em. The baseline
// is one em below the top, with a quarter em for descenders. IPC uses f32.
export function textLayout({ text, rect, style, orientation = 0 }: Pick<AddTextEdit, "text" | "rect" | "style" | "orientation">) {
  const f = Math.fround;
  const size = f(style.fontSize);
  const { width, height } = textSize({ x0: f(rect.x0), y0: f(rect.y0), x1: f(rect.x1), y1: f(rect.y1) }, orientation);
  const advance = f(f(size * f(0.6)) * text.length);
  const lineHeight = f(size * 1.25);
  let error: string | undefined;
  if (!textAngles.includes(orientation)) error = "Le texte ajouté accepte les orientations par quarts de tour.";
  else if (!text.trim()) error = "Complétez ou supprimez le bloc de texte vide.";
  else if (/[^ -~¡-¬®-ÿ]/.test(text) || text.length > 256)
    error = "Texte ajouté · Une ligne de 256 caractères ASCII ou Latin-1 imprimables au maximum.";
  else if (style.fontFamily !== "Courier" || style.bold || style.fontStyle === "italic" || !(size >= 4 && size <= 96))
    error = "Texte ajouté · Utilisez Courier normal, de 4 à 96 pt.";
  else if (f(advance + 2) > f(width) || lineHeight > f(height))
    error = "Le texte dépasse de cette zone. Agrandissez la zone ou réduisez la taille du texte.";
  return { error, advance, lineHeight, size, inset: 1 };
}
