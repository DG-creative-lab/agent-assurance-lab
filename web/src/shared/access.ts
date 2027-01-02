import { createContext, useContext } from "react";
import * as z from "zod/mini";

export const context = z.string().check(z.regex(/^[a-f0-9]{64}$/));
export const rights = z.object({
  context,
  actor: z.string().check(z.minLength(1)),
  settings: z.boolean(),
  prepare: z.boolean(),
  validate: z.boolean(),
  upload: z.boolean(),
  download: z.boolean(),
  export: z.boolean(),
});

// Populated only by a checked hosted open. The pilot keeps its own controls.
export const WorkspaceAccess = createContext<
  z.infer<typeof rights> | undefined
>(undefined);
export function useWorkspaceAccess() {
  return useContext(WorkspaceAccess);
}
