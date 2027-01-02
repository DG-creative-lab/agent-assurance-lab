import { Menu, X } from "lucide-react";
import { useId, useLayoutEffect, useRef, type KeyboardEvent } from "react";

export function useDrawer(
  label: string,
  open: boolean,
  setOpen: (open: boolean) => void,
  visible = true,
) {
  const id = useId();
  const trigger = useRef<HTMLButtonElement>(null);
  const close = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLElement>(null);
  const restoreFocus = useRef(false);

  useLayoutEffect(() => {
    // The workspace stays mounted while the Lab owns focus. On return
    // its trigger is visible again, even if the drawer itself never opened.
    if (!visible) {
      restoreFocus.current = true;
      return;
    }
    if (!open) {
      if (restoreFocus.current || document.activeElement === document.body) {
        const button = trigger.current;
        if (button?.getClientRects().length) {
          // Restore focus in view. On an initial deep link, leave a conversation
          // at its latest message instead of focusing an offscreen control.
          const bounds = button.getBoundingClientRect();
          if (
            restoreFocus.current ||
            (bounds.top >= 0 && bounds.bottom <= window.innerHeight)
          )
            button.focus();
        } else if (restoreFocus.current)
          panel.current?.querySelector<HTMLElement>("button,select")?.focus();
      }
      restoreFocus.current = false;
      return;
    }
    restoreFocus.current = true;
    close.current?.focus();
    const mobile = window.matchMedia("(max-width: 980px)");
    function resize() {
      if (!mobile.matches) setOpen(false);
    }
    mobile.addEventListener("change", resize);
    return () => mobile.removeEventListener("change", resize);
  }, [open, setOpen, visible]);

  function onKeyDown(event: KeyboardEvent<HTMLElement>) {
    if (event.key === "Escape") {
      event.preventDefault();
      setOpen(false);
    }
    if (event.key !== "Tab") return;
    const controls = Array.from(
      event.currentTarget.querySelectorAll<HTMLElement>(
        "button:enabled,select:enabled,a[href],input:enabled,[tabindex]",
      ),
    ).filter((el) => el.tabIndex >= 0 && el.getClientRects().length);
    const current = controls.findIndex((el) => el === document.activeElement);
    event.preventDefault();
    controls[
      (current + (event.shiftKey ? -1 : 1) + controls.length) % controls.length
    ]?.focus();
  }
  return {
    trigger: (
      <button
        ref={trigger}
        className="hamburger"
        aria-label={label}
        aria-expanded={open}
        aria-controls={id}
        onClick={() => setOpen(true)}
      >
        <Menu />
      </button>
    ),
    backdrop: open && (
      <div className="veil" aria-hidden="true" onClick={() => setOpen(false)} />
    ),
    close: open && (
      <button
        className="drawerClose"
        aria-label="Close navigation"
        ref={close}
        onClick={() => setOpen(false)}
      >
        <X />
      </button>
    ),
    panel: {
      id,
      ref: panel,
      className: open ? "shown" : "",
      role: open ? "dialog" : undefined,
      "aria-modal": open || undefined,
      "aria-label": label,
      onKeyDown: open ? onKeyDown : undefined,
    },
  };
}
