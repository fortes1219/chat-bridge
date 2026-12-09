import { oc } from '@orpc/contract';
import { PageBuildSchema } from '@/service/schema/page';

/** The page's own build (oRPC, types only: nothing calls it at run time). */
export const pageContract = {
  getPageBuild: oc
    .route({
      method: 'GET',
      path: '/page/build',
      summary: 'Which build of the page the service serves now'
    })
    .output(PageBuildSchema)
};
