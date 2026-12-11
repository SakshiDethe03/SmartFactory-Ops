import { api } from '../lib/api'
import type { Page, Role, User, UserCreate, UserUpdate } from '../types/api'

export const usersService = {
  async listRoles() {
    const { data } = await api.get<Role[]>('/roles')
    return data
  },
  async listUsers(params?: { page?: number; page_size?: number; search?: string; is_active?: boolean }) {
    const { data } = await api.get<Page<User>>('/users', { params })
    return data
  },
  async createUser(payload: UserCreate) {
    const { data } = await api.post<User>('/users', payload)
    return data
  },
  async updateUser(id: number, payload: UserUpdate) {
    const { data } = await api.patch<User>(`/users/${id}`, payload)
    return data
  },
  async deactivateUser(id: number) {
    const { data } = await api.delete<User>(`/users/${id}`)
    return data
  },
}
