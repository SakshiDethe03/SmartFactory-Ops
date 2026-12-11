import { api } from '../lib/api'
import type {
  InventoryTransaction,
  Page,
  Product,
  ProductCreate,
  ProductUpdate,
  RawMaterial,
  RawMaterialCreate,
  RawMaterialUpdate,
  StockAdjustmentRequest,
} from '../types/api'

export const inventoryService = {
  async listRawMaterials(params?: { page?: number; page_size?: number; search?: string; low_stock_only?: boolean }) {
    const { data } = await api.get<Page<RawMaterial>>('/inventory/raw-materials', { params })
    return data
  },
  async createRawMaterial(payload: RawMaterialCreate) {
    const { data } = await api.post<RawMaterial>('/inventory/raw-materials', payload)
    return data
  },
  async updateRawMaterial(id: number, payload: RawMaterialUpdate) {
    const { data } = await api.patch<RawMaterial>(`/inventory/raw-materials/${id}`, payload)
    return data
  },
  async adjustRawMaterial(id: number, payload: StockAdjustmentRequest) {
    const { data } = await api.post<InventoryTransaction>(`/inventory/raw-materials/${id}/adjust`, payload)
    return data
  },
  async listProducts(params?: { page?: number; page_size?: number; search?: string; low_stock_only?: boolean }) {
    const { data } = await api.get<Page<Product>>('/inventory/products', { params })
    return data
  },
  async createProduct(payload: ProductCreate) {
    const { data } = await api.post<Product>('/inventory/products', payload)
    return data
  },
  async updateProduct(id: number, payload: ProductUpdate) {
    const { data } = await api.patch<Product>(`/inventory/products/${id}`, payload)
    return data
  },
  async adjustProduct(id: number, payload: StockAdjustmentRequest) {
    const { data } = await api.post<InventoryTransaction>(`/inventory/products/${id}/adjust`, payload)
    return data
  },
  async listTransactions(params?: { page?: number; page_size?: number }) {
    const { data } = await api.get<Page<InventoryTransaction>>('/inventory/transactions', { params })
    return data
  },
}
