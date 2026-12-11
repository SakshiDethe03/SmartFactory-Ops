import { api } from '../lib/api'
import type { Page, QualityInspection, QualityInspectionCreate } from '../types/api'

export const qualityService = {
  async listInspections(params?: { page?: number; page_size?: number; production_order_id?: number; result?: string }) {
    const { data } = await api.get<Page<QualityInspection>>('/quality-inspections', { params })
    return data
  },
  async createInspection(payload: QualityInspectionCreate) {
    const { data } = await api.post<QualityInspection>('/quality-inspections', payload)
    return data
  },
}
