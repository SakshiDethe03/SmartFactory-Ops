import { api } from '../lib/api'

export const reportsService = {
  async get(path: string) {
    const { data } = await api.get<Record<string, unknown>>(path)
    return data
  },
}
