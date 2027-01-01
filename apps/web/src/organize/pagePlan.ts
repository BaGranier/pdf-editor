export type PageRotation = 0 | 90 | 180 | 270;

/**
 * A page in the local export plan. A deleted page is simply absent from `pages`:
 * this makes the array directly usable as the future backend export payload.
 */
export type OrganizedPage = {
  id: string;
  sourceDocumentId: string;
  sourceDocumentName: string;
  sourcePageIndex: number;
  displayPageNumber: number;
  rotation: PageRotation;
  importRotation?: number;
};

export type OrganizePagePlan = {
  sourceDocumentId: string;
  pages: OrganizedPage[];
};

export type SourceDocumentInfo = {
  fileName: string;
  pageCount: number;
};

export function originalPageId(documentId: string, pageNumber: number): string {
  return `${documentId}:page:${pageNumber - 1}`;
}

export function createInitialPagePlan(
  sourceDocumentId: string,
  sourceDocumentName: string,
  pageCount: number,
): OrganizePagePlan {
  return {
    sourceDocumentId,
    pages: Array.from({ length: pageCount }, (_, sourcePageIndex) => ({
      id: originalPageId(sourceDocumentId, sourcePageIndex + 1),
      sourceDocumentId,
      sourceDocumentName,
      sourcePageIndex,
      displayPageNumber: sourcePageIndex + 1,
      rotation: 0,
    })),
  };
}

export function renumberOrganizedPages(pages: OrganizedPage[]): OrganizedPage[] {
  return pages.map((page, index) => ({ ...page, displayPageNumber: index + 1 }));
}

export function moveOrganizedPageByIndex(
  pages: OrganizedPage[],
  fromIndex: number,
  toIndex: number,
): OrganizedPage[] {
  if (
    fromIndex < 0 ||
    toIndex < 0 ||
    fromIndex >= pages.length ||
    toIndex >= pages.length ||
    fromIndex === toIndex
  ) {
    return pages;
  }

  const nextPages = [...pages];
  const [movedPage] = nextPages.splice(fromIndex, 1);
  nextPages.splice(toIndex, 0, movedPage);
  return renumberOrganizedPages(nextPages);
}

export function rotatePage(rotation: PageRotation, delta: -90 | 90): PageRotation {
  return (((rotation + delta + 360) % 360) as PageRotation);
}

export function isNativeBlank(page: OrganizedPage): boolean {
  return page.id.startsWith(`${page.sourceDocumentId}:page:${page.sourcePageIndex}-blank`);
}

export function isNativeCopy(page: OrganizedPage): boolean {
  return page.id.startsWith(`${page.sourceDocumentId}:page:${page.sourcePageIndex}-copy`);
}

export function isNativeOriginal(page: OrganizedPage): boolean {
  return page.id === `${page.sourceDocumentId}:page:${page.sourcePageIndex}`;
}

export function insertOrganizedPages(
  pages: OrganizedPage[],
  sources: OrganizedPage[],
  after: number,
  create: (page: OrganizedPage) => OrganizedPage,
): OrganizedPage[] {
  return renumberOrganizedPages([
    ...pages.slice(0, after + 1),
    ...sources.map(create),
    ...pages.slice(after + 1),
  ]);
}

export function isPlanModified(plan: OrganizePagePlan, originalPageCount: number): boolean {
  if (plan.pages.length !== originalPageCount) {
    return true;
  }

  return plan.pages.some(
    (page, index) =>
      page.sourceDocumentId !== plan.sourceDocumentId ||
      page.sourcePageIndex !== index ||
      isNativeBlank(page) || isNativeCopy(page) ||
      page.rotation !== 0,
  );
}

export function isValidPagePlanForDocument(
  plan: OrganizePagePlan,
  documentId: string,
  sourceDocuments: Record<string, SourceDocumentInfo>,
): boolean {
  if (plan.sourceDocumentId !== documentId) {
    return false;
  }

  const pageIds = new Set<string>();

  return plan.pages.every((page, index) => {
    const sourceDocument = sourceDocuments[page.sourceDocumentId];

    if (
      pageIds.has(page.id) ||
      !sourceDocument ||
      page.sourceDocumentName !== sourceDocument.fileName ||
      !Number.isInteger(page.sourcePageIndex) ||
      page.sourcePageIndex < 0 ||
      page.sourcePageIndex >= sourceDocument.pageCount ||
      page.displayPageNumber !== index + 1 ||
      !isPageRotation(page.rotation)
    ) {
      return false;
    }

    pageIds.add(page.id);
    return true;
  });
}

export function hydratePlanSourceNames(
  plan: OrganizePagePlan,
  sourceDocuments: Record<string, SourceDocumentInfo>,
): OrganizePagePlan {
  return {
    ...plan,
    pages: plan.pages.map((page) => ({
      ...page,
      sourceDocumentName: sourceDocuments[page.sourceDocumentId]?.fileName ?? page.sourceDocumentName ?? "",
    })),
  };
}

function isPageRotation(rotation: number): rotation is PageRotation {
  return rotation === 0 || rotation === 90 || rotation === 180 || rotation === 270;
}

// Future merge/insert support: pages may already point to a different source document.
// The backend only needs the ordered `pages` array plus access to the referenced source PDFs.
