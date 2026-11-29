import { CheckCircle2, AlertTriangle, X } from "lucide-react";
import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react";

type Tone = "ok" | "err";
interface ToastItem {
  id: number;
  tone: Tone;
  text: string;
}

const ToastCtx = createContext<(tone: Tone, text: string) => void>(() => {});
export const useToast = () => useContext(ToastCtx);

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);
  const nextId = useRef(0);
  const dismiss = (id: number) => setItems((cur) => cur.filter((t) => t.id !== id));
  const push = useCallback((tone: Tone, text: string) => {
    const id = nextId.current++;
    setItems((cur) => [...cur, { id, tone, text }]);
    if (tone === "ok") setTimeout(() => dismiss(id), 5000);
  }, []);
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {items.map((t) => (
          <div key={t.id} className="toast" style={{ background: `var(--${t.tone}-bg)`, color: `var(--${t.tone})` }}>
            {t.tone === "ok" ? <CheckCircle2 size={20} strokeWidth={1.5} /> : <AlertTriangle size={20} strokeWidth={1.5} />}
            <span style={{ flex: 1 }}>{t.text}</span>
            <button aria-label="Dismiss message" onClick={() => dismiss(t.id)}>
              <X size={16} />
            </button>
          </div>
        ))}
      </div>
    </ToastCtx.Provider>
  );
}

export function Modal({ title, onClose, children }: { title: string; onClose: () => void; children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const previous = document.activeElement as HTMLElement | null;
    ref.current?.querySelector<HTMLElement>("input,button")?.focus();
    return () => previous?.focus();
  }, []);
  const onKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Escape") onClose();
    if (e.key !== "Tab" || !ref.current) return;
    const focusable = ref.current.querySelectorAll<HTMLElement>("button:not(:disabled),input,select,textarea,a[href]");
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (e.shiftKey && document.activeElement === first) {
      e.preventDefault();
      last?.focus();
    } else if (!e.shiftKey && document.activeElement === last) {
      e.preventDefault();
      first?.focus();
    }
  };
  return (
    <div className="scrim" onKeyDown={onKeyDown}>
      <div ref={ref} className="modal stack-sm" role="dialog" aria-modal="true" aria-labelledby="modal-title">
        <h2 id="modal-title">{title}</h2>
        {children}
      </div>
    </div>
  );
}
