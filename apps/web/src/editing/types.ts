import type { ImageTransform } from "../images/imageDocument";
export const TEXT_FONT_FAMILIES = ["Helvetica", "Times", "Courier"] as const;

export type TextFontFamily = (typeof TEXT_FONT_FAMILIES)[number];

export type PdfRect = {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
};

export type AddTextStyle = {
  /** Legacy family is retained so persisted documents remain readable. */
  fontFamily: string;
  /** Stable registry identifier. Missing values are migrated from fontFamily. */
  fontRef?: string;
  fontSize: number;
  color: string;
  bold: boolean;
  fontStyle?: "normal" | "italic";
};

export const SHAPE_TYPES = ["rectangle", "square", "ellipse", "circle", "line"] as const;

export type ShapeType = (typeof SHAPE_TYPES)[number];

export type ShapeStyle = {
  strokeColor: string;
  strokeWidth: number;
  fillColor: string | null;
  /** Normalized opacity. Shapes created before this property are opaque. */
  opacity?: number;
};

export const ANNOTATION_COLORS = [
  "#111827", "#374151", "#6b7280", "#d1d5db",
  "#dc2626", "#ea580c", "#eab308", "#16a34a",
  "#0d9488", "#2563eb", "#1e3a8a", "#7c3aed",
  "#db2777", "#92400e", "#ffffff",
] as const;

export type PdfPoint = { x: number; y: number };
export type FreehandStyle = {
  color: string;
  strokeWidth: number;
  /** Normalized opacity. Stored edits created before this property are opaque. */
  opacity: number;
};
export type TextMarkupKind = "highlight" | "underline" | "strikeout";
export type PdfCommentType = "text" | "free_text" | "highlight" | "underline" | "strikeout" | "other";

export type EditingTool =
  | "watermark"
  | "visual_mask"
  | "stamp"
  | "redaction"
  | "select"
  | "add_text"
  | "edit_text"
  | "signature"
  | "shape_rectangle"
  | "shape_square"
  | "shape_circle"
  | "shape_arrow"
  | "shape_ellipse"
  | "shape_line"
  | "freehand"
  | "comment"
  | "link";

export type BasePdfEdit = {
  id: string;
  page: number;
  /** Native plan occurrence. An unassigned edit belongs to the original page. */
  occurrenceId?: string;
  rect: PdfRect;
};

export type TextAngle = 0 | 90 | 180 | 270;

export type AddTextEdit = BasePdfEdit & {
  type: "add_text";
  text: string;
  style: AddTextStyle;
  /** Counterclockwise in PDF space. Missing means 0° for existing edits. */
  orientation?: TextAngle;
  /** True until the user explicitly chooses a font size in the inspector. */
  autoSize?: boolean;
};

export type NativeTextSource = {
  sourceId: string;
  sourceText: string;
  sourceBBox: PdfRect;
  sourceOrigin: PdfPoint;
  sourceFontName?: string;
  sourceFontResourceId?: string;
  sourceFontSize: number;
  sourceColor: string;
  sourceRotation: 0 | 90 | 180 | 270;
  sourceFingerprint: string;
  editable: boolean;
  limitation?: "invisible_text" | "complex_transform" | "unsupported_writing_mode";
  limitationMessage?: string;
};

export type NativeTextEdit = BasePdfEdit & {
  type: "native_text";
  source: NativeTextSource;
  text: string;
  style: AddTextStyle;
  fontFallbackReason?: string;
};

export type SignatureEdit = BasePdfEdit & {
  type: "signature";
  imageId: string;
};

/** Fraction of the source bitmap, with a top-left origin; absent means full image. */
export type ImageCrop = { x: number; y: number; width: number; height: number };

export type ImageEdit = BasePdfEdit & {
  type: "image";
  imageId: string;
  crop?: ImageCrop;
  aspectLocked?: boolean;
};

export type LineGeometry = {
  lineStyle?: "line" | "arrow";
  start?: PdfPoint;
  end?: PdfPoint;
};

export type ShapeEdit = BasePdfEdit & {
  type: "shape";
  visualMask?: boolean;
  shapeType: ShapeType;
  lineStyle?: "line" | "arrow";
  start?: PdfPoint;
  end?: PdfPoint;
  style: ShapeStyle;
};

export type FreehandEdit = BasePdfEdit & {
  type: "freehand";
  points: PdfPoint[];
  style: FreehandStyle;
};

export type TextMarkupEdit = BasePdfEdit & {
  type: "text_markup";
  kind: TextMarkupKind;
  rects: PdfRect[];
  color: string;
};

/** A native PDF annotation imported from the source or created locally. */
export type PdfCommentEdit = BasePdfEdit & {
  nativeNote?: { id: number; original: string };
  type: "comment";
  commentType: PdfCommentType;
  rects?: PdfRect[];
  content: string;
  author?: string;
  createdAt?: string;
  modifiedAt?: string;
  /** Source comments are readable and preserved by page copying, local notes are exported. */
  source: "pdf" | "local";
  /** Retain metadata in the sidebar without repainting hidden PDF appearances. */
  appearanceHidden?: boolean;
};

/** A lightweight value delta for an interactive AcroForm field. */
export type PdfFormEdit = BasePdfEdit & {
  type: "form_field";
  fieldName: string;
  value: string | string[];
};

/** A document delta which asks the export engine to mark AcroForm fields ReadOnly. */
export type PdfFormLockEdit = BasePdfEdit & {
  type: "form_lock";
  locked: true;
};

export type PdfFormStateEdit = PdfFormEdit | PdfFormLockEdit;

export type StampEdit = BasePdfEdit & {
  type: "stamp";
  purpose?: "watermark";
  groupId?: string;
  watermarkScale?: number;
  /** Missing is the historical single inscription. All tile lengths are native PDF points. */
  watermarkMode?: "single" | "tiled";
  tile?: { horizontalGapPt: number; verticalGapPt: number; offsetXPt: number; offsetYPt: number };
  offsetX?: number;
  offsetY?: number;
  /** Missing means historical fixed-size / no-background rendering. */
  layoutVersion?: 2;
  fontSizeMode?: "fit" | "manual";
  linkedColors?: boolean;
  textColor?: string;
  borderColor?: string;
  fillColor?: string;
  textOpacity?: number;
  borderOpacity?: number;
  fillOpacity?: number;
  borderWidth?: number;
  paddingRatio?: number;
  align?: "left" | "center" | "right";
  text: string;
  imageId?: string;
  fontFamily: TextFontFamily;
  fontSize: number;
  color: string;
  opacity: number;
  rotation: number;
  border: boolean;
  createdAt?: string;
};

export type RedactionEdit = BasePdfEdit & { type: "redaction" };

export type ImageBackgroundEdit = BasePdfEdit & { type: "image_background"; transforms: ImageTransform[] };

export type LinkDestination =
  | { kind: "uri"; url: string }
  | { kind: "internal"; pageIndex: number; x?: number; y?: number };

/** A null destination removes the identified source annotation. */
export type PdfLinkEdit = BasePdfEdit & {
  type: "link";
  areas?: PdfRect[];
  destination: LinkDestination | null;
  sourceXref?: number;
  label?: string;
};

export type PdfEdit = PdfLinkEdit | ImageBackgroundEdit | StampEdit | RedactionEdit | AddTextEdit | NativeTextEdit | SignatureEdit | ImageEdit | ShapeEdit | FreehandEdit | TextMarkupEdit | PdfCommentEdit | PdfFormStateEdit;

export type SignatureImage = {
  strokes?: [number, number][][];
  id: string;
  mimeType: "image/png" | "image/jpeg";
  dataUrl: string;
  width: number;
  height: number;
};

export const DEFAULT_TEXT_STYLE: AddTextStyle = {
  fontFamily: "Helvetica",
  fontRef: "pdf-standard:helvetica:400:normal",
  fontSize: 18,
  color: "#111827",
  bold: false,
};

export const DEFAULT_SHAPE_STYLE: ShapeStyle = {
  strokeColor: "#2563eb",
  strokeWidth: 2,
  fillColor: null,
  opacity: 1,
};

export const DEFAULT_FREEHAND_STYLE: FreehandStyle = {
  color: "#2563eb",
  strokeWidth: 3,
  opacity: 1,
};
