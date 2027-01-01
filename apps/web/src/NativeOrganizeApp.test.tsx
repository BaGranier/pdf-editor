import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { App } from "./App";
import { open, type Source } from "./native/client";
import { navigationTool } from "./test/navigation";

vi.mock("./api/backend", async original => ({ ...await original<object>(), isDesktopRuntime: () => true }));
vi.mock("./native/profile", async original => ({ ...await original<object>(), native: true }));
vi.mock("./native/client", async original => ({
  ...await original<object>(), open: vi.fn(), release: vi.fn().mockResolvedValue(undefined),
}));
vi.mock("@tauri-apps/api/window", () => ({
  getCurrentWindow: () => ({ onCloseRequested: async () => () => undefined }),
}));
vi.mock("pdfjs-dist", () => ({
  GlobalWorkerOptions: {},
  AnnotationMode: { ENABLE: 1, ENABLE_FORMS: 2 },
  TextLayer: class { render = vi.fn().mockResolvedValue(undefined); cancel = vi.fn(); },
}));

function source(id: string, patch: Partial<Source> = {}) {
  const name = `${id}.pdf`;
  return {
    id, name, size: 4, revision: 0,
    file: new File(["%PDF"], name, { type: "application/pdf" }),
    rotations: [0, 0, 0], canDelete: [true, true, true], duplicablePages: [true, true, true],
    canDuplicate: true, canReorder: true, canInsertBlank: true, formLocked: null, editError: null,
    controls: [], task: { destroy: vi.fn().mockResolvedValue(undefined) },
    pdf: {
      numPages: 3, cleanup: vi.fn().mockResolvedValue(undefined),
      getPage: vi.fn().mockResolvedValue({
        view: [0, 0, 600, 800],
        rotate: 0,
        getViewport: ({ scale = 1, rotation = 0 }) => ({ width: 600 * scale, height: 800 * scale, scale, rotation, userUnit: 1, viewBox: [0, 0, 600, 800],
          transform: [scale, 0, 0, -scale, 0, 800 * scale],
          convertToPdfPoint: (x: number, y: number) => [x / scale, 800 - y / scale],
          convertToViewportPoint: (x: number, y: number) => [x * scale, (800 - y) * scale],
          convertToViewportRectangle: ([x0, y0, x1, y1]: number[]) => [x0 * scale, (800 - y0) * scale, x1 * scale, (800 - y1) * scale],
        }),
        getAnnotations: vi.fn().mockResolvedValue([]),
        streamTextContent: () => new ReadableStream(),
        render: () => ({ promise: Promise.resolve(), cancel: vi.fn() }),
      }),
    },
    ...patch,
  } as unknown as Source;
}

async function organize() {
  render(<App backendUrl="" />);
  fireEvent.click(screen.getByRole("button", { name: "Ouvrir un PDF" }));
  await waitFor(() => expect(document.querySelector(".document-select")).not.toBeNull());
  fireEvent.click(navigationTool("Organiser"));
  return screen.findByRole("region", { name: /Organiser les pages de/ });
}

const page = (panel: HTMLElement, n: number) => within(panel).getAllByTestId("organized-page")[n - 1];
const indices = (panel: HTMLElement) => within(panel).getAllByTestId("organized-page").map(p => p.dataset.sourcePageIndex);
const dirty = () => document.querySelectorAll('.document-select[aria-describedby^="document-dirty-"]');

it("duplicates a range, removes a copy and undoes and redoes a blank insertion per tab", async () => {
  vi.mocked(open).mockResolvedValueOnce(source("first")).mockResolvedValueOnce(source("second"));
  const panel = await organize();
  const select = (number: number, shiftKey = false) => fireEvent.click(
    within(page(panel, number)).getByRole("button", { name: `Sélectionner la page ${number}` }), { shiftKey },
  );
  select(1);
  select(3, true);
  expect(within(page(panel, 1)).getByRole("button", { name: "Supprimer la sélection" })).toBeDisabled();
  expect(screen.getByRole("button", { name: "Annuler" })).toBeDisabled();
  select(1);
  select(1);
  select(2, true);
  fireEvent.click(within(page(panel, 1)).getByRole("button", { name: "Dupliquer la sélection" }));
  expect(indices(panel)).toEqual(["0", "1", "0", "1", "2"]);
  expect(page(panel, 3)).toHaveAttribute("aria-selected", "true");
  fireEvent.click(screen.getByRole("button", { name: "Annuler" }));
  expect(indices(panel)).toEqual(["0", "1", "2"]);
  expect(dirty()).toHaveLength(0);
  fireEvent.click(screen.getByRole("button", { name: "Rétablir" }));
  expect(indices(panel)).toEqual(["0", "1", "0", "1", "2"]);
  fireEvent.click(within(page(panel, 3)).getByRole("button", { name: "Supprimer la page 3" }));
  expect(indices(panel)).toEqual(["0", "1", "1", "2"]);
  expect(page(panel, 3)).toHaveAttribute("aria-selected", "true");

  fireEvent.click(screen.getByRole("button", { name: "Annuler" }));
  expect(indices(panel)).toEqual(["0", "1", "0", "1", "2"]);
  fireEvent.click(screen.getByRole("button", { name: "Rétablir" }));
  expect(indices(panel)).toEqual(["0", "1", "1", "2"]);
  fireEvent.click(within(panel).getByRole("button", { name: "Insérer une page vierge" }));
  expect(within(page(panel, 4)).getByText("Page vierge")).toBeInTheDocument();
  expect(page(panel, 4)).toHaveAttribute("aria-selected", "true");
  fireEvent.click(screen.getByRole("button", { name: "Annuler" }));
  expect(within(panel).queryByText("Page vierge")).not.toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Rétablir" }));
  expect(within(panel).getByText("Page vierge")).toBeInTheDocument();
  expect(dirty()).toHaveLength(1);

  fireEvent.click(screen.getByRole("button", { name: "Ouvrir un PDF" }));
  await waitFor(() => expect(document.querySelectorAll(".document-select")).toHaveLength(2));
  fireEvent.click(navigationTool("Organiser"));
  const second = await screen.findByRole("region", { name: "Organiser les pages de second.pdf" });
  expect(indices(second)).toEqual(["0", "1", "2"]);
  expect(dirty()).toHaveLength(1);
});

it("reports an out-of-contract outline and refuses all three actions before history", async () => {
  vi.mocked(open).mockResolvedValueOnce(source("outside", {
    canDelete: [false, false, false], duplicablePages: [false, false, false],
    canInsertBlank: false, organizationRestriction: "outlines",
  }));
  const panel = await organize();
  for (const label of ["Supprimer la page 1", "Dupliquer la page 1", "Insérer une page vierge"]) {
    const button = within(panel).getByRole("button", { name: label });
    expect(button).toBeDisabled();
    expect(button).toHaveAccessibleDescription(/signet/);
    fireEvent.click(button);
  }
  expect(indices(panel)).toEqual(["0", "1", "2"]);
  expect(screen.getByRole("button", { name: "Annuler" })).toBeDisabled();
  expect(dirty()).toHaveLength(0);
});

it("keeps text added to a duplicate off the original page", async () => {
  vi.mocked(open).mockResolvedValueOnce(source("copy-text"));
  const panel = await organize();
  fireEvent.click(within(page(panel, 1)).getByRole("button", { name: "Dupliquer la page 1" }));
  fireEvent.click(navigationTool("Revenir à la lecture"));
  fireEvent.click(navigationTool("Ajouter du texte"));
  const duplicate = document.querySelector<HTMLElement>('.pdf-page[data-page-number="2"]')!;
  const layer = await waitFor(() => {
    const target = duplicate.querySelector<HTMLElement>(".pdf-edit-layer");
    expect(target).toBeInTheDocument();
    return target!;
  });
  vi.spyOn(layer, "getBoundingClientRect").mockReturnValue(new DOMRect(0, 0, 600, 800));
  fireEvent.click(layer, { clientX: 48, clientY: 72 });
  const textbox = await within(duplicate).findByRole("textbox");
  fireEvent.change(textbox, { target: { value: "COPY-7" } });
  fireEvent.blur(textbox);
  expect(textbox).toHaveValue("COPY-7");
  fireEvent.click(screen.getByRole("button", { name: "Aller à la page 1" }));
  const original = await waitFor(() => {
    const target = document.querySelector<HTMLElement>('.pdf-page[data-page-number="1"] .pdf-edit-layer');
    expect(target).toBeInTheDocument();
    return target!;
  });
  expect(within(original).queryByRole("textbox")).toBeNull();
  fireEvent.click(navigationTool("Organiser"));
  const updated = await screen.findByRole("region", { name: /Organiser les pages de/ });
  expect(await within(page(updated, 2)).findByText("COPY-7")).toBeVisible();
  expect(within(page(updated, 1)).queryByText("COPY-7")).toBeNull();
  fireEvent.click(within(page(updated, 2)).getByRole("button", { name: "Tourner la page 2 vers la droite" }));
  expect(await within(page(updated, 2)).findByText("COPY-7")).toBeVisible();
  fireEvent.click(within(page(updated, 2)).getByRole("button", { name: "Déplacer la page 2 vers la gauche" }));
  expect(await within(page(updated, 1)).findByText("COPY-7")).toBeVisible();
  expect(within(page(updated, 2)).queryByText("COPY-7")).toBeNull();
  fireEvent.click(screen.getByRole("button", { name: "Annuler" }));
  expect(await within(page(updated, 2)).findByText("COPY-7")).toBeVisible();
  fireEvent.click(screen.getByRole("button", { name: "Rétablir" }));
  expect(await within(page(updated, 1)).findByText("COPY-7")).toBeVisible();
});
