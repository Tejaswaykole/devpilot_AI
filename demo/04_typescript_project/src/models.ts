export interface User {
  id: number;
  name: string;
  role: 'admin' | 'member';
}

export interface ApiResult<T> {
  ok: boolean;
  data: T;
}
