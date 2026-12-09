import { oc } from '@orpc/contract';
import { ProgramModelsSchema, ProgramStateSchema } from '@/service/schema/program';

/**
 * Login states and models, each read without starting a model (oRPC, types only: nothing calls it at
 * run time).
 */
export const programsContract = {
  getPrograms: oc
    .route({
      method: 'GET',
      path: '/chat/programs',
      summary: 'Whether Claude Code and Codex are each installed and logged in'
    })
    .output(ProgramStateSchema.array()),
  getModels: oc
    .route({
      method: 'GET',
      path: '/chat/models',
      summary: 'The models Claude Code and Codex each offer, the default first'
    })
    .output(ProgramModelsSchema.array())
};
