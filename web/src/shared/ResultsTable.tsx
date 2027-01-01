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
    function measure() {
      if (box) setScrollable(box.scrollWidth > box.clientWidth);
    }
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
    >
      <table ref={table} aria-label={label}>
        {children}
      </table>
    </div>
  );
}
