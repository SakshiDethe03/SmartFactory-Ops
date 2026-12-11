import { api } from '../lib/api'
import type {
  BOM,
  BOMCreate,
  BOMUpdate,
  ConsumeMaterialsRequest,
  Page,
  ProductionCompleteRequest,
  ProductionOrder,
  ProductionOrderCreate,
} from '../types/api'

export const productionService = {
  async listBOMs(params?: { page?: number; page_size?: number; product_id?: number; is_active?: boolean }) {
    const { data } = await api.get<Page<BOM>>('/boms', { params })
    return data
  },
  async createBOM(payload: BOMCreate) {
    const { data } = await api.post<BOM>('/boms', payload)
    return data
  },
  async updateBOM(id: number, payload: BOMUpdate) {
    const { data } = await api.patch<BOM>(`/boms/${id}`, payload)
    return data
  },
  async listOrders(params?: { page?: number; page_size?: number; status?: string; search?: string }) {
    const { data } = await api.get<Page<ProductionOrder>>('/production-orders', { params })
    return data
  },
  async createOrder(payload: ProductionOrderCreate) {
    const { data } = await api.post<ProductionOrder>('/production-orders', payload)
    return data
  },
  async startOrder(id: number) {
    const { data } = await api.post<ProductionOrder>(`/production-orders/${id}/start`)
    return data
  },
  async consumeMaterials(id: number, payload: ConsumeMaterialsRequest = {}) {
    const { data } = await api.post<ProductionOrder>(`/production-orders/${id}/consume-materials`, payload)
    return data
  },
  async completeOrder(id: number, payload: ProductionCompleteRequest) {
    const { data } = await api.post<ProductionOrder>(`/production-orders/${id}/complete`, payload)
    return data
  },
  async cancelOrder(id: number) {
    const { data } = await api.post<ProductionOrder>(`/production-orders/${id}/cancel`)
    return data
  },
}
