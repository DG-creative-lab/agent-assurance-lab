import { useLayoutEffect, useRef, useState, type ReactNode } from "react";

type Props = { label: string; className: string; children: ReactNode };

export function ResultsTable({ label, className, children }: Props) {
  const region = useRef<HTMLDivElement>(null);
  const table = useRef<HTMLTableElement>(null);
  const [scrollable, setScrollable] = useState(false);

  useLayoutEffect(() => {
    const box = region.current;
    const content = table.current;
    if (!box || !content) return;
    const measure = () => setScrollable(box.scrollWidth > box.clientWidth);
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(box);
    observer.observe(content);
    return () => observer.disconnect();
  }, []);

  return (
    <div
      className={className + " resultsRegion"}
      ref={region}
      role="region"
      aria-label={label}
      tabIndex={scrollable ? 0 : undefined}
      onKeyDown={(event) => {
        // WebKit can focus a scroll region without scrolling it on arrow keys.
        if (
          !scrollable ||
          event.target !== event.currentTarget ||
          event.defaultPrevented ||
          event.ctrlKey ||
          event.metaKey ||
          event.altKey ||
          event.shiftKey
        )
          return;
        if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
        event.preventDefault();
        const box = event.currentTarget;
        box.scrollLeft +=
          ((event.key === "ArrowRight" ? 1 : -1) * box.clientWidth) / 2;
      }}
    >
      <table ref={table} aria-label={label}>
        {children}
      </table>
    </div>
  );
}
