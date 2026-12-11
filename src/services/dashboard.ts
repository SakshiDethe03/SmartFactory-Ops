import { api } from '../lib/api'
import type { DashboardSummary, Page, ProductionOrder, PurchaseOrder } from '../types/api'

export const dashboardService = {
  async summary() {
    const { data } = await api.get<DashboardSummary>('/dashboard/summary')
    return data
  },
  async productionOrders() {
    const { data } = await api.get<Page<ProductionOrder>>('/production-orders', { params: { page: 1, page_size: 5 } })
    return data.items
  },
  async purchaseOrders() {
    const { data } = await api.get<Page<PurchaseOrder>>('/purchase-orders', { params: { page: 1, page_size: 5 } })
    return data.items
  },
}
