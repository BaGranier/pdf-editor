import { native, unsupported } from "../native/profile";
import { useLocale } from "../viewer/locale";
import { importLocalImage } from "../images/importImage";
import {
  useRef,
  useState,
  type ChangeEvent,
  type PointerEvent,
} from "react";

export type SignatureImageDraft = {
  strokes?: [number, number][][];
  mimeType: "image/png" | "image/jpeg";
  dataUrl: string;
  width: number;
  height: number;
};

type SignatureDialogProps = {
  onCancel: () => void;
  onConfirm: (image: SignatureImageDraft) => void;
};

const DRAWING_WIDTH = 900;
const DRAWING_HEIGHT = 300;
export function SignatureDialog({ onCancel, onConfirm }: SignatureDialogProps) {
  const { t: localize } = useLocale();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const strokes = useRef<[number, number][][]>([]);
  const drawingRef = useRef(false);
  const [mode, setMode] = useState<"draw" | "import">("draw");
  const [hasDrawing, setHasDrawing] = useState(false);
  const [importedImage, setImportedImage] =
    useState<SignatureImageDraft | null>(null);
  const [error, setError] = useState<string | null>(null);

  const getCanvasPoint = (event: PointerEvent<HTMLCanvasElement>) => {
    const canvas = event.currentTarget;
    const bounds = canvas.getBoundingClientRect();
    return {
      x: ((event.clientX - bounds.left) / Math.max(bounds.width, 1)) * canvas.width,
      y: ((event.clientY - bounds.top) / Math.max(bounds.height, 1)) * canvas.height,
    };
  };

  const startDrawing = (event: PointerEvent<HTMLCanvasElement>) => {
    if (event.button !== 0 && event.pointerType !== "touch") {
      return;
    }
    const context = event.currentTarget.getContext("2d");

    if (!context) {
      setError("La zone de dessin n'est pas disponible.");
      return;
    }

    const point = getCanvasPoint(event);
    event.currentTarget.setPointerCapture?.(event.pointerId);
    strokes.current.push([[point.x / DRAWING_WIDTH, 1 - point.y / DRAWING_HEIGHT]]);
    context.beginPath();
    context.moveTo(point.x, point.y);
    context.lineCap = "round";
    context.lineJoin = "round";
    context.lineWidth = 7;
    context.strokeStyle = "#111111";
    drawingRef.current = true;
    setHasDrawing(true);
    setError(null);
  };

  const continueDrawing = (event: PointerEvent<HTMLCanvasElement>) => {
    if (!drawingRef.current) {
      return;
    }
    const context = event.currentTarget.getContext("2d");

    if (!context) {
      return;
    }

    const point = getCanvasPoint(event);
    strokes.current[strokes.current.length - 1]?.push([Math.max(0, Math.min(1, point.x / DRAWING_WIDTH)), Math.max(0, Math.min(1, 1 - point.y / DRAWING_HEIGHT))]);
    context.lineTo(point.x, point.y);
    context.stroke();
  };

  const stopDrawing = (event: PointerEvent<HTMLCanvasElement>) => {
    if (!drawingRef.current) {
      return;
    }
    drawingRef.current = false;
    event.currentTarget.getContext("2d")?.closePath();
    event.currentTarget.releasePointerCapture?.(event.pointerId);
  };

  const clearDrawing = () => {
    const canvas = canvasRef.current;
    canvas?.getContext("2d")?.clearRect(0, 0, canvas.width, canvas.height);
    drawingRef.current = false;
    strokes.current = [];
    setHasDrawing(false);
    setError(null);
  };

  const importImage = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = "";

    if (!file) {
      return;
    }
    void importLocalImage(file).then((image) => {
      setImportedImage(image);
      setError(null);
    }).catch((error: unknown) => setError(error instanceof Error ? error.message : "Image invalide."));
  };

  const confirm = () => {
    if (mode === "draw") {
      const canvas = canvasRef.current;
      if (!canvas || !hasDrawing) {
        return;
      }
      if (native && !strokes.current.some(path => path.length >= 2)) {
        setError("Tracez une signature avant de valider.");
        return;
      }
      onConfirm({
        ...(native ? { strokes: strokes.current.filter(path => path.length >= 2) } : {}),
        mimeType: "image/png",
        dataUrl: canvas.toDataURL("image/png"),
        width: canvas.width,
        height: canvas.height,
      });
      return;
    }
    if (importedImage) {
      onConfirm(importedImage);
    }
  };

  const canConfirm = mode === "draw" ? hasDrawing : importedImage !== null;

  return (
    <div className="signature-dialog-backdrop" role="presentation">
      <section
        className="signature-dialog"
        role="dialog"
        aria-modal="true"
        aria-labelledby="signature-dialog-title"
      >
        <header>
          <h2 id="signature-dialog-title">{localize("Ajouter une signature visuelle")}</h2>
          <p>
            {localize("La signature reste locale. Elle ne constitue pas une signature électronique ou cryptographique.")}
          </p>
        </header>
        <div className="signature-dialog__tabs" role="tablist" aria-label={localize("Source de la signature")}>
          <button
            type="button"
            role="tab"
            aria-selected={mode === "draw"}
            onClick={() => {
              setMode("draw");
              setError(null);
            }}
          >
            {localize("Dessiner")}
          </button>
          <button
            type="button"
            role="tab"
            {...unsupported}
            aria-selected={mode === "import"}
            onClick={() => {
              setMode("import");
              setError(null);
            }}
          >
            {localize("Importer")}
          </button>
        </div>
        <div className="signature-dialog__body">
          {mode === "draw" ? (
            <>
              <canvas
                ref={canvasRef}
                className="signature-drawing-canvas"
                width={DRAWING_WIDTH}
                height={DRAWING_HEIGHT}
                aria-label={localize("Zone de dessin de la signature")}
                onPointerDown={startDrawing}
                onPointerMove={continueDrawing}
                onPointerUp={stopDrawing}
                onPointerCancel={stopDrawing}
                onPointerLeave={stopDrawing}
              />
              <button type="button" onClick={clearDrawing} disabled={!hasDrawing}>
                {localize("Effacer et recommencer")}
              </button>
            </>
          ) : (
            <>
              <label className="signature-import-picker">
                {localize("Choisir une image PNG ou JPEG")}
                <input
                  type="file"
                  accept="image/png,image/jpeg,.png,.jpg,.jpeg"
                  aria-label={localize("Importer une image de signature")}
                  onChange={importImage}
                />
              </label>
              {importedImage ? (
                <img
                  className="signature-import-preview"
                  src={importedImage.dataUrl}
                  alt={localize("Aperçu de la signature importée")}
                />
              ) : null}
            </>
          )}
          {error ? <p className="signature-dialog__error" role="alert">{localize(error)}</p> : null}
          <p className="signature-dialog__warning">
            {localize("L'ajout d'une signature visuelle peut invalider ou altérer la validation cryptographique d'un PDF déjà signé numériquement.")}
          </p>
        </div>
        <footer>
          <button type="button" onClick={onCancel}>{localize("Annuler")}</button>
          <button type="button" onClick={confirm} disabled={!canConfirm}>
            {localize("Valider la signature")}
          </button>
        </footer>
      </section>
    </div>
  );
}
