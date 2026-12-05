import type { ApiResult, User } from './models';

export async function getUser(id: number): Promise<ApiResult<User>> {
  return {
    ok: true,
    data: { id, name: 'Alice', role: 'member' },
  };
}
