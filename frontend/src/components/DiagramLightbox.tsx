import { X, ZoomIn, ZoomOut, RotateCcw } from "lucide-react";
import { useState } from "react";

interface Props {
  title: string;
  svg?: string | null;
  imageUrl?: string | null;
  onClose: () => void;
}

export function DiagramLightbox({ title, svg, imageUrl, onClose }: Props) {
  const [scale, setScale] = useState(1);

  return (
    <div
      className="fixed inset-0 z-50 flex flex-col bg-stone-950/90 p-3 backdrop-blur-xs sm:p-6"
      onClick={onClose}
    >
      <div
        className="mx-auto flex w-full max-w-5xl items-center justify-between gap-2 pb-3 text-white"
        onClick={(e) => e.stopPropagation()}
      >
        <h3 className="truncate text-sm font-semibold sm:text-base">{title}</h3>
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={() => setScale((s) => Math.max(0.75, +(s - 0.25).toFixed(2)))}
            className="rounded-lg bg-stone-800 p-2 text-stone-200 hover:bg-stone-700"
            aria-label="Zoom out"
          >
            <ZoomOut className="h-4 w-4" />
          </button>
          <span className="min-w-12 text-center text-xs font-semibold tabular-nums text-stone-300">
            {Math.round(scale * 100)}%
          </span>
          <button
            type="button"
            onClick={() => setScale((s) => Math.min(3, +(s + 0.25).toFixed(2)))}
            className="rounded-lg bg-stone-800 p-2 text-stone-200 hover:bg-stone-700"
            aria-label="Zoom in"
          >
            <ZoomIn className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={() => setScale(1)}
            className="rounded-lg bg-stone-800 p-2 text-stone-200 hover:bg-stone-700"
            aria-label="Reset zoom"
          >
            <RotateCcw className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={onClose}
            className="ml-1 rounded-lg bg-amber-600 p-2 text-white hover:bg-amber-500"
            aria-label="Close diagram"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>

      <div
        className="mx-auto flex w-full max-w-5xl flex-1 items-center justify-center overflow-auto rounded-2xl bg-white p-4"
        onClick={(e) => e.stopPropagation()}
      >
        <div
          style={{ transform: `scale(${scale})`, transformOrigin: "center center" }}
          className="transition-transform duration-150"
        >
          {svg ? (
            <div
              className="svg-lightbox-container min-w-[300px] sm:min-w-[640px]"
              dangerouslySetInnerHTML={{ __html: svg }}
            />
          ) : imageUrl ? (
            <img src={imageUrl} alt={title} className="max-h-[75vh] w-auto rounded-lg object-contain" />
          ) : null}
        </div>
      </div>
    </div>
  );
}
