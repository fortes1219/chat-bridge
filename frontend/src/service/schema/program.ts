import { z } from 'zod';

/** The two programs that can answer, named as the service names them. */
export const ProgramSchema = z.enum(['claude-code', 'codex']);

/** A program's login state. `unknown` means the state could not be read; it is never a login. */
export const LoginSchema = z.enum(['logged in', 'not logged in', 'not installed', 'unknown']);

/** The id a question names a model by, as the service checks it. */
export const MODEL_ID_PATTERN = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;

/** A model a program offers: the id a question names it by and the program's name for it. */
export const ModelOptionSchema = z
  .object({
    id: z.string().regex(MODEL_ID_PATTERN),
    name: z.string()
  })
  .strict();

/**
 * `GET /chat/programs`: one program's login state. Only the state: the program's own status text can
 * name the account, so the service never sends it.
 */
export const ProgramStateSchema = z
  .object({
    program: ProgramSchema,
    state: LoginSchema
  })
  .strict();

/**
 * `GET /chat/models`: the models one program offers, its default first. Apart from the login states,
 * which a page opened earlier checks strictly: one more field there and that page would refuse them.
 */
export const ProgramModelsSchema = z
  .object({
    program: ProgramSchema,
    models: z.array(ModelOptionSchema)
  })
  .strict();
