import React, { useEffect, useRef, useState } from "react";
import { Pause, Play, X } from "lucide-react";
import {
  between,
  period,
  pose,
  rectangle,
  rest,
  searchPose,
  type Layer,
  type Phase,
} from "./tess";

export function useIdentity() {
  const [studio, open] = useState(
    new URLSearchParams(location.search).has("studio"),
  );
  return {
    studio,
    open,
    close() {
      const url = new URL(location.href);
      url.searchParams.delete("studio");
      history.replaceState(null, "", url);
      open(false);
    },
  };
}

export function Tess({
  phase = "ready",
  size = "small",
  preview = false,
  paused = false,
  searchId = 0,
}: {
  phase?: Phase;
  size?: string;
  preview?: boolean;
  paused?: boolean;
  searchId?: number;
}) {
  const svg = useRef<SVGSVGElement>(null);
  const last = useRef(rest);
  const clock = useRef<{
    phase: Phase;
    searchId: number;
    elapsed: number;
    from: Layer[];
    finishedAt?: number;
  }>({ phase, searchId: 0, elapsed: 0, from: rest });
  useEffect(() => {
    const node = svg.current;
    if (!node) return;
    const changed =
      phase !== clock.current.phase || searchId !== clock.current.searchId;
    // Keep elapsed time when the request ends. Even a batched, instant
    // result gets the same short gesture, independently of result delivery.
    if (changed) {
      if (
        searchId &&
        phase === "ready" &&
        searchId === clock.current.searchId
      ) {
        clock.current.phase = phase;
        clock.current.finishedAt = clock.current.elapsed;
      } else {
        clock.current = {
          phase,
          searchId,
          elapsed: 0,
          from: last.current,
          finishedAt: searchId && phase === "ready" ? 0 : undefined,
        };
      }
    }
    const time = clock.current;
    const draw = (layers: Layer[]) => {
      last.current = layers;
      layers.forEach((layer, i) => {
        const rect = node.children[i];
        for (const [attr, value] of Object.entries(rectangle(layer)))
          rect?.setAttribute(attr, String(value));
      });
    };
    if (!preview && !searchId && size === "small" && phase === "ready") {
      draw(rest);
      return;
    }
    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const still = () =>
      draw(
        phase === "ready" || phase === "reply"
          ? rest
          : pose(phase, period[phase] * 0.34),
      );
    if (paused) {
      if (changed) {
        time.elapsed =
          phase === "ready" || phase === "reply" ? 0 : period[phase] * 0.34;
        time.from = rest;
        still();
      }
      return;
    }
    let frame = 0,
      previous: number | null = null,
      visible = true;
    function tick(now: number) {
      if (previous != null)
        time.elapsed += Math.min(now - previous, 64) * (searchId ? 1.6 : 1);
      previous = now;
      if (
        !preview &&
        !searchId &&
        (phase === "reply" || phase === "ready") &&
        time.elapsed >= period[phase]
      ) {
        draw(rest);
        return;
      }
      const target = searchId
        ? searchPose(time.elapsed, time.finishedAt)
        : pose(phase, time.elapsed);
      const u = Math.min(1, time.elapsed / 380);
      draw(u < 1 ? between(time.from, target, u * u * (3 - 2 * u)) : target);
      if (searchId && time.elapsed > 0 && target === rest) return;
      frame = requestAnimationFrame(tick);
    }
    function sync() {
      cancelAnimationFrame(frame);
      previous = null;
      if (motion.matches) still();
      else if (visible && !document.hidden) frame = requestAnimationFrame(tick);
    }
    const observer = new IntersectionObserver(([entry]) => {
      visible = !!entry?.isIntersecting;
      sync();
    });
    observer.observe(node);
    motion.addEventListener("change", sync);
    document.addEventListener("visibilitychange", sync);
    sync();
    return () => {
      cancelAnimationFrame(frame);
      observer.disconnect();
      motion.removeEventListener("change", sync);
      document.removeEventListener("visibilitychange", sync);
    };
  }, [phase, paused, preview, size, searchId]);
  return (
    <svg
      ref={svg}
      aria-hidden="true"
      className={"tess " + size}
      viewBox="0 0 48 48"
      stroke="currentColor"
    >
      {rest.map((layer, i) => (
        <rect key={i} {...rectangle(layer)} vectorEffect="non-scaling-stroke" />
      ))}
    </svg>
  );
}

const states = {
  ready: "Ready",
  thinking: "Thinking",
  searching: "Searching",
  reply: "Reply",
};

export function BrandStudio({
  brand,
}: {
  brand: ReturnType<typeof useIdentity>;
}) {
  const modal = useRef<HTMLDialogElement>(null);
  const [phase, setPhase] = useState<Phase>("searching");
  const [paused, pause] = useState(false);
  useEffect(() => {
    modal.current?.showModal();
  }, []);
  return (
    <dialog
      className="studio"
      ref={modal}
      aria-label="Tess in motion"
      onCancel={brand.close}
    >
      <header>
        <h3>Tess in motion</h3>
        <button
          type="button"
          onClick={() => pause(!paused)}
          className="playMotion"
          aria-label={paused ? "Play motion" : "Pause motion"}
        >
          {paused ? <Play /> : <Pause />}
        </button>
        <button type="button" onClick={brand.close} aria-label="Close">
          <X />
        </button>
      </header>
      <div className="motionStage">
        <Tess phase={phase} size="study" preview paused={paused} />
      </div>
      <div className="poses" role="group" aria-label="Preview activity">
        {Object.keys(states)
          .filter((key): key is Phase => Object.hasOwn(period, key))
          .map((key) => (
            <button
              type="button"
              key={key}
              aria-pressed={phase === key}
              onClick={() => setPhase(key)}
            >
              {states[key]}
            </button>
          ))}
      </div>
    </dialog>
  );
}
