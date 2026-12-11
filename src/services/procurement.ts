import { api } from '../lib/api'
import type {
  GoodsReceipt,
  GoodsReceiptCreate,
  Page,
  PurchaseOrder,
  PurchaseOrderCreate,
  PurchaseOrderUpdate,
  Supplier,
  SupplierCreate,
  SupplierUpdate,
} from '../types/api'

export const procurementService = {
  async listSuppliers(params?: { page?: number; page_size?: number; is_active?: boolean; search?: string }) {
    const { data } = await api.get<Page<Supplier>>('/suppliers', { params })
    return data
  },
  async createSupplier(payload: SupplierCreate) {
    const { data } = await api.post<Supplier>('/suppliers', payload)
    return data
  },
  async updateSupplier(id: number, payload: SupplierUpdate) {
    const { data } = await api.patch<Supplier>(`/suppliers/${id}`, payload)
    return data
  },
  async listPurchaseOrders(params?: { page?: number; page_size?: number; status?: string; search?: string }) {
    const { data } = await api.get<Page<PurchaseOrder>>('/purchase-orders', { params })
    return data
  },
  async createPurchaseOrder(payload: PurchaseOrderCreate) {
    const { data } = await api.post<PurchaseOrder>('/purchase-orders', payload)
    return data
  },
  async updatePurchaseOrder(id: number, payload: PurchaseOrderUpdate) {
    const { data } = await api.patch<PurchaseOrder>(`/purchase-orders/${id}`, payload)
    return data
  },
  async approvePurchaseOrder(id: number) {
    const { data } = await api.post<PurchaseOrder>(`/purchase-orders/${id}/approve`)
    return data
  },
  async cancelPurchaseOrder(id: number) {
    const { data } = await api.post<PurchaseOrder>(`/purchase-orders/${id}/cancel`)
    return data
  },
  async listGoodsReceipts(params?: { page?: number; page_size?: number; purchase_order_id?: number }) {
    const { data } = await api.get<Page<GoodsReceipt>>('/goods-receipts', { params })
    return data
  },
  async createGoodsReceipt(payload: GoodsReceiptCreate) {
    const { data } = await api.post<GoodsReceipt>('/goods-receipts', payload)
    return data
  },
}
