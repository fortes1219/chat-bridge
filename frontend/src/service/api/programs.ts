import type { InferContractRouterOutputs } from '@orpc/contract';
import { request } from '@/service/request';
import { parseContract } from '@/service/error';
import { ProgramModelsSchema, ProgramStateSchema } from '@/service/schema/program';
import type { contract } from '@/service/contract';

type ProgramsOutputs = InferContractRouterOutputs<typeof contract>['programs'];

/**
 * One program's login state, inferred from the contract; `ProgramStateSchema` still checks it at
 * run time. Other layers import the type from here.
 */
export type ProgramState = ProgramsOutputs['getPrograms'][number];
export type Program = ProgramState['program'];
/** The models one program offers, its default first. */
export type ProgramModels = ProgramsOutputs['getModels'][number];
/** A model a program offers. */
export type ModelOption = ProgramModels['models'][number];

/** Whether Claude Code and Codex are each installed and logged in, read without starting a model. */
export async function getPrograms(signal?: AbortSignal): Promise<ProgramState[]> {
  const data = await request<unknown>({
    url: '/chat/programs',
    method: 'GET',
    signal
  });
  return parseContract(ProgramStateSchema.array(), data);
}

/** The models Claude Code and Codex each offer, read without starting a model. */
export async function getModels(signal?: AbortSignal): Promise<ProgramModels[]> {
  const data = await request<unknown>({
    url: '/chat/models',
    method: 'GET',
    signal
  });
  return parseContract(ProgramModelsSchema.array(), data);
}
