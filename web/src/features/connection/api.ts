import * as z from "zod/mini";
import { post, validate } from "../../shared/api";

const token = z.string().check(z.minLength(1));
const link = z.object({
  url: z.string().check(z.startsWith("https://openrouter.ai/auth?")),
  ticket: token,
  channel: token,
});
const finish = z.strictObject({ ticket: token, state: token, code: token });
export const beginConnection = () => post("connect/begin", {}, link);
export const finishConnection = (values: z.infer<typeof finish>) =>
  post("connect/finish", validate(finish, values), z.object({ handle: token }));
export const forgetConnection = (value: string) =>
  post("connect/forget", { token: validate(token, value) }, z.strictObject({}));
