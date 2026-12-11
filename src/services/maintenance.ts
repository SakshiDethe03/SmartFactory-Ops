import { api } from '../lib/api'
import type {
  Machine,
  MachineCreate,
  MachineUpdate,
  MaintenanceLog,
  MaintenanceLogCompleteRequest,
  MaintenanceLogCreate,
  Page,
} from '../types/api'

export const maintenanceService = {
  async listMachines(params?: { page?: number; page_size?: number; status?: string; search?: string }) {
    const { data } = await api.get<Page<Machine>>('/maintenance/machines', { params })
    return data
  },
  async createMachine(payload: MachineCreate) {
    const { data } = await api.post<Machine>('/maintenance/machines', payload)
    return data
  },
  async updateMachine(id: number, payload: MachineUpdate) {
    const { data } = await api.patch<Machine>(`/maintenance/machines/${id}`, payload)
    return data
  },
  async listLogs(params?: { page?: number; page_size?: number; machine_id?: number; status?: string }) {
    const { data } = await api.get<Page<MaintenanceLog>>('/maintenance/logs', { params })
    return data
  },
  async createLog(payload: MaintenanceLogCreate) {
    const { data } = await api.post<MaintenanceLog>('/maintenance/logs', payload)
    return data
  },
  async startLog(id: number) {
    const { data } = await api.post<MaintenanceLog>(`/maintenance/logs/${id}/start`)
    return data
  },
  async completeLog(id: number, payload: MaintenanceLogCompleteRequest) {
    const { data } = await api.post<MaintenanceLog>(`/maintenance/logs/${id}/complete`, payload)
    return data
  },
  async cancelLog(id: number) {
    const { data } = await api.post<MaintenanceLog>(`/maintenance/logs/${id}/cancel`)
    return data
  },
}
