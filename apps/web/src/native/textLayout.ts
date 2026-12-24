import type { AddTextEdit } from "../editing/types";

// Match pdf-core/editing.rs: Courier advances 600/1000 em. The baseline
// is one em below the top, with a quarter em for descenders. IPC uses f32.
export function textLayout({ text, rect, style }: Pick<AddTextEdit, "text" | "rect" | "style">) {
  const f = Math.fround;
  const size = f(style.fontSize);
  const width = f(f(rect.x1) - f(rect.x0));
  const height = f(f(rect.y1) - f(rect.y0));
  const advance = f(f(size * f(0.6)) * text.length);
  const lineHeight = f(size * 1.25);
  let error: string | undefined;
  if (!text.trim()) error = "Complétez ou supprimez le bloc de texte vide.";
  else if (/[^ -~]/.test(text) || text.length > 256)
    error = "Texte ajouté · Une ligne de 256 caractères ASCII imprimables au maximum.";
  else if (style.fontFamily !== "Courier" || style.bold || style.fontStyle === "italic" || !(size >= 4 && size <= 96))
    error = "Texte ajouté · Utilisez Courier normal, de 4 à 96 pt.";
  else if (f(advance + 2) > width || lineHeight > height)
    error = "Le texte dépasse de cette zone. Agrandissez la zone ou réduisez la taille du texte.";
  return { error, advance, lineHeight, size, inset: 1 };
}
