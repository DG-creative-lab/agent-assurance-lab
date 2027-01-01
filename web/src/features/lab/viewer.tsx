import { Component, type ComponentType, type ReactNode } from "react";
import * as z from "zod/mini";
import type { save } from "../../shared/format";
export type LabApi = (
  action:
    | "catalogue"
    | "lab-history"
    | "lab-release"
    | "lab-recording"
    | "study"
    | "replay"
    | "routes"
    | "lab"
    | "memory",
  body?: unknown,
) => Promise<unknown>;
export type Controls = {
  api: LabApi;
  save: typeof save;
  setStudy: (id: string) => void;
  canRun: boolean;
};
export type Viewer = ComponentType<Controls & { data: unknown }>;
export const unavailable = (
  <p role="alert">
    Recording unavailable. Return to Evaluations to choose a study.
  </p>
);

export function register<T extends object>(
  schema: z.ZodMiniType<T>,
  View: ComponentType<NoInfer<T> & Controls>,
): Viewer {
  return function Recording({ data, ...controls }) {
    const result = schema.safeParse(data);
    if (!result.success) return unavailable;
    return <View {...result.data} {...controls} />;
  };
}
export class RecordingBoundary extends Component<{ children: ReactNode }> {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    return this.state.failed ? unavailable : this.props.children;
  }
}

const verdict = z.enum(["supports", "contradicts", "insufficient"]);
const text = z.string().check(z.minLength(1));
export const reader = z.object({
  run: z
    .array(
      z.object({
        case: text,
        elapsed_ms: z.number().check(z.nonnegative()),
        claim: text,
        product: text,
        passage: text,
        expected: verdict,
        literal: verdict,
        assessment: z.object({ verdict, message: text, quote: z.string() }),
      }),
    )
    .check(
      z.minLength(1),
      z.refine((rows) => new Set(rows.map((r) => r.case)).size === rows.length),
    ),
});
export type ReaderRecording = z.infer<typeof reader>;
export const skills = z.object({ studyId: text, studyJson: text });
export const release = z.object({
  name: text,
  version: text,
  digest: text,
  packaged: z.boolean(),
});
export type ReleaseInfo = z.infer<typeof release>;
