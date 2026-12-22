import type { NavigationAction } from "../viewer/navigationGroups";
import type { Source } from "./client";

export const native = import.meta.env.VITE_NATIVE_MVP === "1";
export const unavailable = "Non disponible dans cette version native";
export const unsupported = native ? { disabled: true, title: unavailable, "aria-description": unavailable } : {};

export function toolReason(tool: NavigationAction, source?: Source, pageIndex = 0) {
  if (["redaction", "visual_mask", "link", "image", "images_pdf", "ocr", "convert", "stamp", "shape_arrow"].includes(tool))
    return unavailable;
  if (["select", "thumbnails", "comments_list"].includes(tool)) return;
  if (!source) return "Ouvrez un PDF pour utiliser cet outil.";
  if (source.editError) return source.editError === "PermissionDenied"
    ? "Lecture seule. Document signé, chiffré ou protégé."
    : "Lecture seule. Structure du document non vérifiable.";
  if (tool === "edit_text" && !source.controls[pageIndex]?.span)
    return "Aucun texte remplaçable sur cette page avec la police et l’encodage d’origine.";
}
