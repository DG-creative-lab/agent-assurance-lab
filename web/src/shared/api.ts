import * as z from "zod/mini";

type Failure =
  | "cancelled"
  | "unavailable"
  | "denied"
  | "conflict"
  | "invalid"
  | "unknown-outcome";
export class ApiError extends Error {
  constructor(
    readonly kind: Failure,
    message: string,
  ) {
    super(message);
  }
}

export function validate<T>(schema: z.ZodMiniType<T>, value: unknown): T {
  const result = schema.safeParse(value);
  if (!result.success)
    throw new ApiError(
      "invalid",
      "Unexpected workspace data. Reload to try again.",
    );
  return result.data;
}

type Options = {
  readOnly?: boolean;
  preserveText?: boolean;
  encoded?: boolean;
  signal?: AbortSignal;
  headers?: Record<string, string>;
};
const rejected = z.object({ error: z.string() });
function interrupted({ readOnly, signal }: Options): never {
  if (!readOnly)
    throw new ApiError(
      "unknown-outcome",
      "The outcome is unknown. Check the latest activity before trying again.",
    );
  if (signal?.aborted) throw new ApiError("cancelled", "Request cancelled.");
  throw new ApiError(
    "unavailable",
    "Workspace unavailable. Check your connection.",
  );
}

// One attempt only. A missing response to a write cannot prove that it failed.
export async function post<T>(
  path: string,
  body: unknown,
  schema: z.ZodMiniType<T>,
  options: Options = {},
): Promise<T> {
  const payload = options.encoded
    ? validate(z.string(), body)
    : JSON.stringify(body);
  let response: Response;
  let data: unknown;
  try {
    response = await fetch("/api/" + path, {
      method: "POST",
      headers: { ...options.headers, "Content-Type": "application/json" },
      body: payload,
      signal: options.signal,
      redirect: "error",
    });
    if (response.status === 403 || response.status === 401)
      throw new ApiError("denied", "This project or method is unavailable");
    if (response.status === 409)
      throw new ApiError(
        "conflict",
        "Project changed. Reload before continuing.",
      );
    if (response.status >= 500) interrupted(options);
    data =
      response.ok && options.preserveText
        ? await response.text()
        : await response.json();
  } catch (error) {
    if (error instanceof ApiError) throw error;
    interrupted(options);
  }
  if (options.signal?.aborted) interrupted(options);
  if (!response.ok) {
    const parsed = rejected.safeParse(data);
    const message = parsed.success
      ? parsed.data.error
      : "The workspace rejected the request.";
    throw new ApiError(
      message.startsWith("Project changed") ? "conflict" : "invalid",
      message,
    );
  }
  const result = schema.safeParse(data);
  if (!result.success) {
    if (!options.readOnly) interrupted(options);
    throw new ApiError(
      "invalid",
      "This response is unavailable. Reload the workspace.",
    );
  }
  return result.data;
}
