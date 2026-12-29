/**
 * Nativer HTML5 `<dialog>` Wrapper gemäß Modern Web Guidance:
 * - Öffnet modal via `showModal()` (native Focus-Trap, Top-Layer, Esc-Dismiss, Fokus-Rückgabe).
 * - Setzt bewusst KEIN `role="dialog"`, KEIN `aria-modal` und KEIN `body { overflow: hidden }`.
 * - Unterstützt `closedby="any"` mit Bounding-Box-Fallback für Browser ohne natives `closedBy` (z. B. Safari).
 */

import { useEffect, useId, useRef, type PointerEvent, type ReactNode } from "react";
import { X } from "lucide-react";

interface NativeModalDialogProps {
  open: boolean;
  title: string;
  closeLabel: string;
  onClose: () => void;
  maxWidthClass?: string;
  children: ReactNode;
}

export function NativeModalDialog({
  open,
  title,
  closeLabel,
  onClose,
  maxWidthClass = "max-w-2xl",
  children,
}: NativeModalDialogProps) {
  const dialogRef = useRef<HTMLDialogElement | null>(null);
  const pressedOutsideRef = useRef<boolean>(false);
  const titleId = useId();

  useEffect(() => {
    const dialog = dialogRef.current;
    if (!dialog) return;

    if (open && !dialog.open) {
      dialog.showModal();
    } else if (!open && dialog.open) {
      dialog.returnValue = "";
      dialog.close();
    }
  }, [open]);

  const isPointerOutside = (event: PointerEvent<HTMLDialogElement>): boolean => {
    const dialog = dialogRef.current;
    if (!dialog) return false;
    const rect = dialog.getBoundingClientRect();
    return (
      event.clientX < rect.left ||
      event.clientX > rect.right ||
      event.clientY < rect.top ||
      event.clientY > rect.bottom
    );
  };

  const handlePointerDown = (event: PointerEvent<HTMLDialogElement>): void => {
    pressedOutsideRef.current = isPointerOutside(event);
  };

  const handlePointerUp = (event: PointerEvent<HTMLDialogElement>): void => {
    if (pressedOutsideRef.current && isPointerOutside(event)) {
      onClose();
    }
    pressedOutsideRef.current = false;
  };

  // Neue HTML-Attribute wie `closedby` typsicher ohne `any` über Record übergeben
  const progressiveAttrs: Record<string, string> = { closedby: "any" };

  return (
    <dialog
      ref={dialogRef}
      aria-labelledby={titleId}
      onClose={() => {
        if (dialogRef.current) {
          dialogRef.current.returnValue = "";
        }
        onClose();
      }}
      onPointerDown={handlePointerDown}
      onPointerUp={handlePointerUp}
      className={`w-[calc(100%-2rem)] ${maxWidthClass} rounded-xl border border-slate-200 bg-white p-0 text-slate-900 shadow-2xl open:flex open:flex-col`}
      {...progressiveAttrs}
    >
      <div className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
        <h1 id={titleId} className="text-lg font-semibold text-slate-900">
          {title}
        </h1>
        <button
          type="button"
          onClick={onClose}
          aria-label={closeLabel}
          className="rounded-lg p-1.5 text-slate-500 transition-colors hover:bg-slate-100 hover:text-slate-900"
        >
          <X className="h-5 w-5" />
        </button>
      </div>
      <div className="overflow-y-auto px-6 py-5">{children}</div>
    </dialog>
  );
}
