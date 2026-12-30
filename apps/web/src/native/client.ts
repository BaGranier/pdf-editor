import type { Item, Controls } from "./edits";
import { invoke } from "@tauri-apps/api/core";
import { decodeNativeOpen } from "../desktop/files";
import { loadPdfDocument } from "../pdf/documentLoading";
import type { OrganizedPage } from "../organize/pagePlan";
import type { ComposeInput, Failure, Publications, Ready } from "./contract";

export function message(error: unknown): string {
  if (error === "TextOverflow")
    return "Texte trop long pour la zone ou le texte d’origine. Réduisez le texte ou sa taille.";
  const messages: Partial<Record<Failure["code"], string>> = {
    InvalidPdf: "PDF invalide ou structure non prise en charge.",
    PermissionDenied: "Document protégé ou signé, ou accès refusé.",
    Unsupported:
      "Modification incompatible avec cette page. Vérifiez le format des champs, les caractères et les limites de la zone.",
    ResourceLimit: "Limite atteinte (12 onglets, 192 Mio au total, 96 Mio ou 3 000 pages par PDF, 1 Mio par plan).",
    Conflict: "Destination existante ou document indisponible. Choisissez un nouveau nom.",
    CommitUnknown:
      "Écriture incertaine. Vérifiez la destination avant toute reprise. Export bloqué pour cette session.",
    IntegrityFailed: "Le contrôle de la copie a échoué.",
    Io: "Erreur de lecture ou d’écriture. Choisissez un fichier local avec l’extension .pdf.",
    Cancelled: "Opération annulée.",
  };
  if (error === "TextOrientation") return "Le texte ajouté accepte les orientations par quarts de tour.";
  if (error === "InvalidFileName") return "Nom de fichier PDF invalide.";
  return messages[error as Failure["code"]] ?? "Échec du moteur natif ou de la vérification PDF.js.";
}

export async function connect() {
  const status =
    await invoke<Pick<Ready, "profile" | "ipc" | "engineBuild" | "capabilities">>("native_status");
  if (
    status.profile !== "native" ||
    status.ipc.major !== 1 ||
    status.ipc.minor !== 1 ||
    status.engineBuild !== "mupdf-1.27.2-rs-0.8.0" ||
    !(["compose", "forms", "annotations", "native-text"] as const).every((c) =>
      status.capabilities.includes(c),
    )
  )
    throw new Error();
  return status.engineBuild;
}

export function composeInput(
  pages: OrganizedPage[],
  revision: number,
  items: Item[] = [],
  lockForm = false,
  outputName?: string,
): ComposeInput & { changes: { occurrenceId: string; edit: Item["edit"] }[] } {
  const ownerId = pages.find(p => !p.id.includes("-import"))?.sourceDocumentId;
  if (!ownerId) throw "Conflict";
  return {
    ...(pages.some(p => p.sourceDocumentId !== ownerId) && { ownerId }),
    changes: items.map(({ pageId, edit }) => {
      if (!pages.some((p) => p.id === pageId)) throw "Conflict";
      return { occurrenceId: "p" + pageId.split(":page:")[1], edit };
    }),
    planVersion: 2,
    planRevision: revision,
    plan: {
      schemaVersion: 2,
      ...(lockForm && { formLocks: [{ sourceDocumentId: ownerId, locked: true }] }),
      ...(outputName !== undefined && { outputName }),
      saveToOutputDir: false,
      exportOptions: null,
      pages: pages.map(({ sourceDocumentId, sourcePageIndex, rotation }) => ({
        sourceDocumentId,
        sourcePageIndex,
        rotation,
      })),
    },
    occurrences: pages.map((page) => ({
      occurrenceId: "p" + page.id.split(":page:")[1],
      sourceId: page.sourceDocumentId,
      sourcePageIndex: page.sourcePageIndex,
      rotationDelta: page.rotation,
      requiredCapabilities: [],
    })),
  };
}

export async function save(pages: OrganizedPage[], revision: number, items: Item[] = [], lockForm = false, outputName?: string) {
  const { primary, secondary } = await invoke<Publications>("native_compose", {
    ipc: [1, 1],
    input: JSON.stringify(composeInput(pages, revision, items, lockForm, outputName)),
  });
  if (
    secondary?.state !== "none" ||
    primary?.state !== "committed" ||
    !primary.intent ||
    !Number.isSafeInteger(primary.observedLength) ||
    primary.observedLength <= 0 ||
    !/^[0-9a-f]{64}$/.test(primary.observedSha256) ||
    primary.intent.revision !== revision ||
    primary.observedLength !== primary.intent.expectedLength ||
    primary.observedSha256 !== primary.intent.expectedSha256
  )
    throw "CommitUnknown";
}

export function release(id: string) {
  return invoke("native_release", { id });
}

type OrganizationRestriction = "catalog" | "pageObjects" | "labels" | "destinations" | "outlines" | "annotations";

export async function open() {
  const frame = await invoke<ArrayBuffer | number[] | { existing: string }>("native_open");
  if ("existing" in frame) return frame;
  const { files } = decodeNativeOpen(frame);
  const { documentId: id, file } = files[0];
  let task: ReturnType<typeof loadPdfDocument> | undefined;
  try {
    task = loadPdfDocument(new Uint8Array(await file.arrayBuffer()));
    const pdf = await task.promise;
    const { rotations, canReorder, canInsertBlank, organizationRestriction, editError, canDelete, canDuplicate, duplicablePages, importablePages, acceptsImports, controls, formLocked } = await invoke<{
      rotations: number[];
      canReorder: boolean;
      canInsertBlank?: boolean;
      organizationRestriction?: OrganizationRestriction | null;
      canDelete: boolean[];
      canDuplicate: boolean;
      duplicablePages?: boolean[];
      acceptsImports?: boolean;
      importablePages?: boolean[];
      formLocked: boolean | null;
      controls: (Controls | null)[];
      editError: "Unsupported" | "PermissionDenied" | null;
    }>("native_info", { id });
    if (pdf.numPages !== rotations.length || canDelete.length !== rotations.length) throw "IntegrityFailed";
    for (const [index, angle] of rotations.entries()) {
      if ((await pdf.getPage(index + 1)).rotate !== angle) throw "IntegrityFailed";
    }
    return {
      id,
      file,
      canReorder,
      canInsertBlank,
      organizationRestriction,
      revision: 0,
      task,
      pdf,
      rotations,
      canDelete,
      canDuplicate,
      acceptsImports, importablePages,
      duplicablePages: duplicablePages ?? rotations.map(() => canDuplicate),
      formLocked,
      controls,
      editError,
      name: file.name,
      size: file.size,
    };
  } catch (error) {
    await Promise.allSettled([release(id), task?.destroy()]);
    throw error;
  }
}

export type Source = Exclude<Awaited<ReturnType<typeof open>>, { existing: string }>;

export async function preview(source: Source, pages: OrganizedPage[], revision: number, items: Item[] = [], lockForm = false, outputName?: string) {
  const input = JSON.stringify(composeInput(pages, revision, items, lockForm, outputName));
  const frame = await invoke<ArrayBuffer | number[]>("native_preview", { input });
  const task = loadPdfDocument(new Uint8Array(frame));
  try {
    const pdf = await task.promise;
    if (pdf.numPages !== pages.length) throw "IntegrityFailed";
    for (const [i, page] of pages.entries()) {
      if (
        (await pdf.getPage(i + 1)).rotate !==
        ((page.importRotation ?? source.rotations[page.sourcePageIndex]) + page.rotation) % 360
      )
        throw "IntegrityFailed";
    }
    await invoke("native_accept", { input });
    return { pdf, task };
  } catch (error) {
    await task.destroy();
    throw error;
  }
}

// The preview already contains the plan order and rotations.
export function displayed(page: OrganizedPage): OrganizedPage {
  return { ...page, sourcePageIndex: page.displayPageNumber - 1, rotation: 0 };
}
