export type DecimalValue = string | number

export type RoleName =
  | 'Admin'
  | 'Inventory Manager'
  | 'Production Manager'
  | 'Quality Inspector'
  | 'Maintenance Manager'

export interface Role {
  id: number
  name: RoleName | string
  description?: string | null
}

export interface User {
  id: number
  email: string
  username: string
  full_name: string
  role: Role
  is_active: boolean
  created_at?: string
  updated_at?: string
}

export interface UserCreate {
  email: string
  username: string
  full_name: string
  password: string
  role_name: RoleName
  is_active?: boolean
}

export interface UserUpdate {
  full_name?: string
  role_name?: RoleName
  is_active?: boolean
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
  user: User
}

export interface MessageResponse {
  message: string
}

export interface PaginationMeta {
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface Page<T> {
  items: T[]
  meta: PaginationMeta
}

export type AdjustmentDirection = 'IN' | 'OUT'
export type InventoryItemType = 'RAW_MATERIAL' | 'FINISHED_PRODUCT'
export type InventoryTransactionType =
  | 'RECEIPT'
  | 'CONSUMPTION'
  | 'PRODUCTION_OUTPUT'
  | 'ADJUSTMENT_IN'
  | 'ADJUSTMENT_OUT'
  | 'SCRAP'
  | 'RETURN'

export interface RawMaterial {
  id: number
  sku: string
  name: string
  description?: string | null
  category?: string | null
  unit_of_measure: string
  reorder_level: DecimalValue
  unit_cost: DecimalValue
  current_stock: DecimalValue
  is_low_stock: boolean
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface RawMaterialCreate {
  sku: string
  name: string
  description?: string | null
  category?: string | null
  unit_of_measure?: string
  reorder_level?: DecimalValue
  unit_cost?: DecimalValue
  initial_stock?: DecimalValue
  is_active?: boolean
}

export interface RawMaterialUpdate {
  name?: string
  description?: string | null
  category?: string | null
  unit_of_measure?: string
  reorder_level?: DecimalValue
  unit_cost?: DecimalValue
  is_active?: boolean
}

export interface Product {
  id: number
  sku: string
  name: string
  description?: string | null
  category?: string | null
  unit_of_measure: string
  minimum_stock_level: DecimalValue
  standard_cost: DecimalValue
  selling_price: DecimalValue
  current_stock: DecimalValue
  is_low_stock: boolean
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface ProductCreate {
  sku: string
  name: string
  description?: string | null
  category?: string | null
  unit_of_measure?: string
  minimum_stock_level?: DecimalValue
  standard_cost?: DecimalValue
  selling_price?: DecimalValue
  initial_stock?: DecimalValue
  is_active?: boolean
}

export interface ProductUpdate {
  name?: string
  description?: string | null
  category?: string | null
  unit_of_measure?: string
  minimum_stock_level?: DecimalValue
  standard_cost?: DecimalValue
  selling_price?: DecimalValue
  is_active?: boolean
}

export interface StockAdjustmentRequest {
  direction: AdjustmentDirection
  quantity: DecimalValue
  notes: string
  idempotency_key?: string | null
}

export interface InventoryTransaction {
  id: number
  item_type: InventoryItemType
  raw_material_id?: number | null
  product_id?: number | null
  transaction_type: InventoryTransactionType
  quantity: DecimalValue
  quantity_before: DecimalValue
  quantity_after: DecimalValue
  reference_type?: string | null
  reference_id?: number | null
  idempotency_key?: string | null
  notes?: string | null
  performed_by_id?: number | null
  created_at: string
}

export interface Supplier {
  id: number
  code: string
  name: string
  contact_person?: string | null
  email?: string | null
  phone?: string | null
  address?: string | null
  payment_terms?: string | null
  lead_time_days: number
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface SupplierCreate {
  code: string
  name: string
  contact_person?: string | null
  email?: string | null
  phone?: string | null
  address?: string | null
  payment_terms?: string | null
  lead_time_days?: number
  is_active?: boolean
}

export interface SupplierUpdate {
  name?: string
  contact_person?: string | null
  email?: string | null
  phone?: string | null
  address?: string | null
  payment_terms?: string | null
  lead_time_days?: number
  is_active?: boolean
}

export type PurchaseOrderStatus =
  | 'DRAFT'
  | 'APPROVED'
  | 'PARTIALLY_RECEIVED'
  | 'RECEIVED'
  | 'CANCELLED'

export interface PurchaseOrderItem {
  id: number
  raw_material_id: number
  raw_material_sku: string
  raw_material_name: string
  unit_of_measure: string
  quantity_ordered: DecimalValue
  quantity_received: DecimalValue
  quantity_remaining: DecimalValue
  unit_price: DecimalValue
  line_total: DecimalValue
}

export interface PurchaseOrderItemCreate {
  raw_material_id: number
  quantity_ordered: DecimalValue
  unit_price?: DecimalValue | null
}

export interface PurchaseOrder {
  id: number
  po_number: string
  supplier_id: number
  supplier_code: string
  supplier_name: string
  status: PurchaseOrderStatus
  order_date: string
  expected_delivery_date?: string | null
  total_amount: DecimalValue
  notes?: string | null
  created_by_id?: number | null
  approved_by_id?: number | null
  approved_at?: string | null
  items?: PurchaseOrderItem[]
  created_at: string
  updated_at?: string
}

export interface PurchaseOrderCreate {
  po_number?: string | null
  supplier_id: number
  order_date?: string | null
  expected_delivery_date?: string | null
  notes?: string | null
  items: PurchaseOrderItemCreate[]
}

export interface PurchaseOrderUpdate {
  expected_delivery_date?: string | null
  notes?: string | null
  items?: PurchaseOrderItemCreate[]
}

export interface GoodsReceiptItem {
  id: number
  purchase_order_item_id: number
  raw_material_id: number
  raw_material_sku: string
  raw_material_name: string
  unit_of_measure: string
  quantity_received: DecimalValue
  unit_cost: DecimalValue
}

export interface GoodsReceipt {
  id: number
  receipt_number: string
  purchase_order_id: number
  po_number: string
  received_by_id?: number | null
  received_at: string
  idempotency_key?: string | null
  notes?: string | null
  items: GoodsReceiptItem[]
  created_at: string
  updated_at: string
}

export interface GoodsReceiptCreate {
  receipt_number?: string | null
  purchase_order_id: number
  idempotency_key?: string | null
  notes?: string | null
  items: { purchase_order_item_id: number; quantity_received: DecimalValue }[]
}

export interface BOMItem {
  id: number
  raw_material_id: number
  raw_material_sku: string
  raw_material_name: string
  unit_of_measure: string
  quantity_per_unit: DecimalValue
  notes?: string | null
}

export interface BOMItemCreate {
  raw_material_id: number
  quantity_per_unit: DecimalValue
  notes?: string | null
}

export interface BOM {
  id: number
  product_id: number
  product_sku: string
  product_name: string
  version: string
  name: string
  is_active: boolean
  notes?: string | null
  created_by_id?: number | null
  items: BOMItem[]
  created_at: string
  updated_at: string
}

export interface BOMCreate {
  product_id: number
  version?: string
  name: string
  is_active?: boolean
  notes?: string | null
  items: BOMItemCreate[]
}

export interface BOMUpdate {
  name?: string
  is_active?: boolean
  notes?: string | null
  items?: BOMItemCreate[]
}

export type ProductionOrderStatus = 'PLANNED' | 'IN_PROGRESS' | 'COMPLETED' | 'CANCELLED'

export interface MaterialConsumption {
  id: number
  production_order_id: number
  raw_material_id: number
  raw_material_sku: string
  raw_material_name: string
  unit_of_measure: string
  quantity_consumed: DecimalValue
  consumed_by_id?: number | null
  consumed_at: string
  idempotency_key?: string | null
  notes?: string | null
}

export interface ProductionOrder {
  id: number
  order_number: string
  product_id: number
  product_sku: string
  product_name: string
  bom_id: number
  bom_version: string
  status: ProductionOrderStatus
  quantity_planned: DecimalValue
  quantity_produced: DecimalValue
  quantity_passed: DecimalValue
  quantity_failed: DecimalValue
  quantity_scrapped: DecimalValue
  quantity_pending_qc: DecimalValue
  bom_consumed?: boolean
  planned_start_date?: string | null
  planned_end_date?: string | null
  started_at?: string | null
  completed_at?: string | null
  notes?: string | null
  created_by_id?: number | null
  consumptions?: MaterialConsumption[]
  created_at: string
  updated_at?: string
}

export interface ProductionOrderCreate {
  order_number?: string | null
  product_id: number
  bom_id: number
  quantity_planned: DecimalValue
  planned_start_date?: string | null
  planned_end_date?: string | null
  notes?: string | null
}

export interface ConsumeMaterialsRequest {
  items?: { raw_material_id: number; quantity: DecimalValue }[] | null
  idempotency_key?: string | null
  notes?: string | null
}

export interface ProductionCompleteRequest {
  quantity_produced: DecimalValue
  notes?: string | null
}

export type QualityInspectionResult = 'PASSED' | 'PARTIAL_PASS' | 'FAILED'

export interface QualityInspection {
  id: number
  inspection_number: string
  production_order_id: number
  production_order_number: string
  product_id: number
  product_sku: string
  product_name: string
  inspector_id?: number | null
  quantity_inspected: DecimalValue
  quantity_passed: DecimalValue
  quantity_failed: DecimalValue
  quantity_scrapped: DecimalValue
  result: QualityInspectionResult
  defect_notes?: string | null
  idempotency_key?: string | null
  inspected_at: string
  created_at: string
  updated_at: string
}

export interface QualityInspectionCreate {
  inspection_number?: string | null
  production_order_id: number
  quantity_inspected: DecimalValue
  quantity_passed: DecimalValue
  quantity_failed?: DecimalValue
  quantity_scrapped?: DecimalValue
  defect_notes?: string | null
  idempotency_key?: string | null
}

export type MachineStatus = 'OPERATIONAL' | 'UNDER_MAINTENANCE' | 'OUT_OF_SERVICE'
export type MaintenanceType = 'PREVENTIVE' | 'CORRECTIVE' | 'BREAKDOWN' | 'CALIBRATION'
export type MaintenancePriority = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'
export type MaintenanceLogStatus = 'SCHEDULED' | 'IN_PROGRESS' | 'COMPLETED' | 'CANCELLED'

export interface Machine {
  id: number
  machine_code: string
  name: string
  machine_type: string
  location?: string | null
  manufacturer?: string | null
  model_number?: string | null
  serial_number?: string | null
  status: MachineStatus
  purchase_date?: string | null
  last_maintenance_date?: string | null
  next_maintenance_date?: string | null
  is_active: boolean
  notes?: string | null
  created_at: string
  updated_at: string
}

export interface MachineCreate {
  machine_code: string
  name: string
  machine_type: string
  location?: string | null
  manufacturer?: string | null
  model_number?: string | null
  serial_number?: string | null
  status?: MachineStatus
  purchase_date?: string | null
  last_maintenance_date?: string | null
  next_maintenance_date?: string | null
  is_active?: boolean
  notes?: string | null
}

export interface MachineUpdate {
  name?: string
  machine_type?: string
  location?: string | null
  manufacturer?: string | null
  model_number?: string | null
  status?: MachineStatus
  next_maintenance_date?: string | null
  is_active?: boolean
  notes?: string | null
}

export interface MaintenanceLog {
  id: number
  log_number: string
  machine_id: number
  machine_code: string
  machine_name: string
  maintenance_type: MaintenanceType
  priority: MaintenancePriority
  status: MaintenanceLogStatus
  title: string
  description?: string | null
  scheduled_date?: string | null
  started_at?: string | null
  completed_at?: string | null
  downtime_hours: DecimalValue
  cost: DecimalValue
  performed_by_id?: number | null
  resolution_notes?: string | null
  created_at: string
  updated_at: string
}

export interface MaintenanceLogCreate {
  log_number?: string | null
  machine_id: number
  maintenance_type: MaintenanceType
  priority?: MaintenancePriority
  title: string
  description?: string | null
  scheduled_date?: string | null
}

export interface MaintenanceLogCompleteRequest {
  downtime_hours?: DecimalValue
  cost?: DecimalValue
  resolution_notes: string
  next_maintenance_date?: string | null
  machine_status_after?: MachineStatus
}

export interface DashboardSummary {
  generated_at: string
  inventory: {
    total_raw_materials: number
    low_stock_raw_materials: number
    raw_material_inventory_value: DecimalValue
    total_products: number
    low_stock_products: number
    finished_goods_inventory_value: DecimalValue
  }
  procurement: {
    total_active_suppliers: number
    purchase_orders_by_status: Record<string, number>
    open_purchase_orders_count: number
    open_purchase_orders_value: DecimalValue
  }
  production_quality: {
    production_orders_by_status: Record<string, number>
    total_units_planned: DecimalValue
    total_units_produced: DecimalValue
    total_units_inspected: DecimalValue
    total_units_passed: DecimalValue
    total_units_failed: DecimalValue
    total_units_scrapped: DecimalValue
    quality_pass_rate_pct: number
    production_yield_pct: number
  }
  maintenance: {
    total_active_machines: number
    machines_by_status: Record<string, number>
    open_maintenance_logs: number
    overdue_maintenance_count: number
    total_downtime_hours: DecimalValue
    total_maintenance_cost: DecimalValue
  }
}
