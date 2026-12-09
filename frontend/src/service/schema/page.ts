import { z } from 'zod';

/**
 * `GET /page/build`: the build of the page the service serves now, named by the sources it was made
 * from; none when the service cannot tell.
 */
export const PageBuildSchema = z
  .object({
    build: z.string().nullable()
  })
  .strict();
