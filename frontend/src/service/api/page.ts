import type { InferContractRouterOutputs } from '@orpc/contract';
import { request } from '@/service/request';
import { parseContract } from '@/service/error';
import { PageBuildSchema } from '@/service/schema/page';
import type { contract } from '@/service/contract';

/** The build the service serves, inferred from the contract; none when it cannot tell. */
export type PageBuild = InferContractRouterOutputs<typeof contract>['page']['getPageBuild']['build'];

/** Which build of the page the service serves now. */
export async function getPageBuild(signal?: AbortSignal): Promise<PageBuild> {
  const data = await request<unknown>({ url: '/page/build', method: 'GET', signal });
  return parseContract(PageBuildSchema, data).build;
}
