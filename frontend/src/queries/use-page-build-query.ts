import { useQuery } from '@tanstack/vue-query';
import { pageKeys } from '@/queries/keys';
import { getPageBuild, type PageBuild } from '@/service/api/page';
import type { AppError } from '@/service/error';

/** The build the service serves, as server state; read when the page opens and through `refetch`. */
export function usePageBuildQuery() {
  return useQuery<PageBuild, AppError>({
    queryKey: pageKeys.build(),
    queryFn: ({ signal }) => getPageBuild(signal)
  });
}
