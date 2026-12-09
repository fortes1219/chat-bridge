import { useQuery } from '@tanstack/vue-query';
import { programKeys } from '@/queries/keys';
import { getModels, type ProgramModels } from '@/service/api/programs';
import type { AppError } from '@/service/error';

/** The models each program offers, as server state; read once per visit. */
export function useModelsQuery() {
  return useQuery<ProgramModels[], AppError>({
    queryKey: programKeys.models(),
    queryFn: ({ signal }) => getModels(signal)
  });
}
