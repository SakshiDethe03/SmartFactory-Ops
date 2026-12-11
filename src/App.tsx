import { type FormEvent, useEffect, useState } from 'react'
import {
  Activity, AlertTriangle, ArrowRight, ArrowUpRight, Bell, Boxes, BriefcaseBusiness,
  CalendarDays, CheckCircle2, ChevronDown, ChevronLeft, ChevronRight, CircleHelp, ClipboardCheck,
  Cog, Command, Download, Eye, EyeOff, Factory, FileBarChart, LayoutDashboard, Lock, LogIn,
  LogOut, Mail, Menu, MoreHorizontal, Plus, RefreshCw, Search, Settings, ShieldCheck,
  ShoppingCart, SlidersHorizontal, Sparkles, Users, Wrench,
} from 'lucide-react'
import {
  Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from 'recharts'
import { type ModalIntent, RecordModal } from './components/RecordModal'
import { authService } from './services/auth'
import { dashboardService } from './services/dashboard'
import { inventoryService } from './services/inventory'
import { maintenanceService } from './services/maintenance'
import { procurementService } from './services/procurement'
import { productionService } from './services/production'
import { qualityService } from './services/quality'
import { reportsService } from './services/reports'
import { usersService } from './services/users'
import { clearAuthSession, errorMessage, getAccessToken, getStoredUser } from './lib/api'
import type {
  BOM,
  DashboardSummary,
  Machine,
  MaintenanceLog,
  PaginationMeta,
  Product,
  ProductionOrder,
  PurchaseOrder,
  RawMaterial,
  RoleName,
  Supplier,
  User,
} from './types/api'

const navSections = [
  {
    label: 'Workspace',
    items: [
      { name: 'Dashboard', icon: LayoutDashboard },
      { name: 'Inventory', icon: Boxes },
      { name: 'Procurement', icon: ShoppingCart },
      { name: 'Production', icon: Factory },
      { name: 'Quality Control', icon: ClipboardCheck },
      { name: 'Machine Maintenance', icon: Wrench },
    ],
  },
  {
    label: 'Manage',
    items: [
      { name: 'Reports', icon: FileBarChart },
      { name: 'User Management', icon: Users },
      { name: 'Settings', icon: Settings },
    ],
  },
]

const chartData = [
  { day: 'Mon', plan: 310, output: 265 },
  { day: 'Tue', plan: 365, output: 330 },
  { day: 'Wed', plan: 330, output: 302 },
  { day: 'Thu', plan: 420, output: 375 },
  { day: 'Fri', plan: 390, output: 349 },
  { day: 'Sat', plan: 455, output: 408 },
  { day: 'Sun', plan: 415, output: 372 },
]

type Props = {
  summary?: DashboardSummary
  orders: ProductionOrder[]
  purchaseOrders: PurchaseOrder[]
  isMock: boolean
  userName: string
  onNavigate: (page: string) => void
  onRequestLogin?: () => void
}

function Dashboard({ summary, orders, purchaseOrders, isMock, userName, onNavigate, onRequestLogin }: Props) {
  const metrics = summary
  const orderCount = metrics
    ? Object.entries(metrics.production_quality.production_orders_by_status)
        .filter(([key]) => ['PLANNED', 'IN_PROGRESS'].includes(key))
        .reduce((sum, [, value]) => sum + value, 0)
    : null
  const totalInventory = metrics ? metrics.inventory.total_raw_materials + metrics.inventory.total_products : null
  const lowStock = metrics ? metrics.inventory.low_stock_raw_materials + metrics.inventory.low_stock_products : null
  const kpis = [
    { label: 'Total inventory', value: totalInventory?.toLocaleString() ?? '—', unit: 'active SKUs', detail: 'Raw materials & finished goods', icon: Boxes, tone: 'blue' },
    { label: 'Active production', value: orderCount?.toLocaleString() ?? '—', unit: 'orders', detail: 'Planned and in progress', icon: Factory, tone: 'violet' },
    { label: 'Low stock alerts', value: lowStock?.toLocaleString() ?? '—', unit: 'items', detail: 'At or below reorder level', icon: AlertTriangle, tone: 'amber' },
    { label: 'Open purchase orders', value: metrics?.procurement.open_purchase_orders_count.toLocaleString() ?? '—', unit: 'orders', detail: 'Awaiting fulfilment', icon: ShoppingCart, tone: 'green' },
  ]
  const production = metrics?.production_quality
  const maintenance = metrics?.maintenance
  const todayLabel = new Date()
    .toLocaleDateString('en-US', {
      weekday: 'long',
      month: 'long',
      day: 'numeric',
      year: 'numeric',
    })
    .toUpperCase()
  const firstName = userName.trim().split(/\s+/)[0] || 'Alex'

  return (
    <>
      <div className="welcome-row">
        <div>
          <p className="eyebrow">{todayLabel}</p>
          <h1>
            Good morning, {firstName} <span>✦</span>
          </h1>
          <p className="welcome-copy">Here’s what’s happening across your factory today.</p>
        </div>
        <button className="date-button">
          <CalendarDays size={16} /> Last 7 days <ChevronDown size={15} />
        </button>
      </div>
      {isMock && (
        <div className="source-note">
          <Sparkles size={14} /> Demo preview{' '}
          <span>Showing sample data. {onRequestLogin ? 'Sign in to load live ERP data.' : 'Live API metrics are unavailable.'}</span>
          {onRequestLogin && (
            <button className="source-note-action" onClick={onRequestLogin}>
              Sign in
            </button>
          )}
        </div>
      )}
      {metrics && !isMock && (
        <div className="source-note live">
          <span className="live-dot" /> Live data{' '}
          <span>Synced {new Date(metrics.generated_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
        </div>
      )}
      <div className="kpi-grid">
        {kpis.map((kpi, i) => (
          <div className="kpi-card" key={kpi.label}>
            <div className="kpi-top">
              <span className={`icon-tile ${kpi.tone}`}>
                <kpi.icon size={18} />
              </span>
              <button className="icon-button subtle">
                <MoreHorizontal size={18} />
              </button>
            </div>
            <div className="kpi-label">{kpi.label}</div>
            <div className="kpi-value">
              {kpi.value}
              <span>{kpi.unit}</span>
            </div>
            <div className="kpi-foot">
              <span className={`trend ${i === 2 ? 'negative' : ''}`}>
                <ArrowUpRight size={13} /> {metrics ? (i === 2 ? 'Review' : 'Live') : `${[12.8, 8.2, 3, 14.6][i]}%`}
              </span>
              <span>{kpi.detail}</span>
            </div>
          </div>
        ))}
      </div>
      <div className="main-grid">
        <section className="panel chart-panel">
          <div className="panel-header">
            <div>
              <h2>Production overview</h2>
              <p>Daily output against planned units</p>
            </div>
            <button className="select-button">
              This week <ChevronDown size={14} />
            </button>
          </div>
          <div className="chart-legend">
            <span>
              <i className="legend-dot navy" /> Actual output
            </span>
            <span>
              <i className="legend-dot pale" /> Planned output
            </span>
            <span className="sample-label">Illustrative trend</span>
            <span className="chart-summary">
              {production ? `${Number(production.production_yield_pct).toFixed(1)}%` : '—'} <small>yield</small>
            </span>
          </div>
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData} margin={{ top: 10, right: 8, left: -20, bottom: 0 }}>
                <defs>
                  <linearGradient id="actualFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#4054d8" stopOpacity={0.16} />
                    <stop offset="100%" stopColor="#4054d8" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid vertical={false} stroke="#edf0f5" />
                <XAxis dataKey="day" axisLine={false} tickLine={false} tick={{ fill: '#8c95a6', fontSize: 12 }} />
                <YAxis axisLine={false} tickLine={false} tick={{ fill: '#8c95a6', fontSize: 11 }} ticks={[0, 150, 300, 450, 600]} />
                <Tooltip
                  contentStyle={{
                    border: '1px solid #e9ecf2',
                    borderRadius: 10,
                    boxShadow: '0 8px 30px #16233d16',
                    fontSize: 12,
                  }}
                />
                <Area type="monotone" dataKey="plan" stroke="#d9dff1" strokeWidth={2} strokeDasharray="5 5" fill="none" name="Planned" />
                <Area type="monotone" dataKey="output" stroke="#4659d8" strokeWidth={2.5} fill="url(#actualFill)" name="Actual output" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
          <div className="chart-foot">
            <span>
              <span className="live-dot" /> Production running smoothly
            </span>
            <button className="text-link" onClick={() => onNavigate('Production')}>
              View production <ArrowRight size={14} />
            </button>
          </div>
        </section>
        <section className="panel inventory-panel">
          <div className="panel-header">
            <div>
              <h2>Inventory overview</h2>
              <p>Current stock distribution</p>
            </div>
            <button className="icon-button subtle">
              <MoreHorizontal size={18} />
            </button>
          </div>
          <div className="stock-total">
            <strong>{totalInventory?.toLocaleString() ?? '—'}</strong>
            <span>active items</span>
          </div>
          <div className="stock-bars">
            <div className="stock-bar">
              <div className="stock-bar-label">
                <span>
                  <i className="legend-dot navy" /> Raw materials
                </span>
                <b>{metrics?.inventory.total_raw_materials ?? '—'}</b>
              </div>
              <div className="bar-track">
                <i style={{ width: `${metrics ? Math.round((metrics.inventory.total_raw_materials / Math.max(totalInventory || 1, 1)) * 100) : 66}%` }} />
              </div>
            </div>
            <div className="stock-bar">
              <div className="stock-bar-label">
                <span>
                  <i className="legend-dot cyan" /> Finished goods
                </span>
                <b>{metrics?.inventory.total_products ?? '—'}</b>
              </div>
              <div className="bar-track cyan">
                <i style={{ width: `${metrics ? Math.round((metrics.inventory.total_products / Math.max(totalInventory || 1, 1)) * 100) : 34}%` }} />
              </div>
            </div>
          </div>
          <div className="inventory-alert" role="button" tabIndex={0} onClick={() => onNavigate('Inventory')}>
            <span className="alert-circle">
              <AlertTriangle size={15} />
            </span>
            <div>
              <strong>{lowStock ?? '—'} items need attention</strong>
              <span>Stock is below reorder threshold</span>
            </div>
            <ChevronRight size={16} />
          </div>
          <button className="text-link inventory-link" onClick={() => onNavigate('Inventory')}>
            View inventory <ArrowRight size={14} />
          </button>
        </section>
      </div>
      <div className="bottom-grid">
        <section className="panel table-panel">
          <div className="panel-header table-heading">
            <div>
              <h2>Recent production orders</h2>
              <p>Track your latest manufacturing runs</p>
            </div>
            <button className="text-link" onClick={() => onNavigate('Production')}>
              View all <ArrowRight size={14} />
            </button>
          </div>
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>ORDER</th>
                  <th>PRODUCT</th>
                  <th>PROGRESS</th>
                  <th>STATUS</th>
                </tr>
              </thead>
              <tbody>
                {(orders.length ? orders : isMock ? demoOrders : []).slice(0, 4).map((order) => {
                  const done = Math.min(100, Math.round((Number(order.quantity_produced) / Math.max(Number(order.quantity_planned), 1)) * 100))
                  return (
                    <tr key={order.order_number}>
                      <td className="order-id">{order.order_number}</td>
                      <td>
                        <div className="product-cell">
                          <span className="product-icon">
                            <Cog size={15} />
                          </span>
                          <span>
                            <b>{order.product_name}</b>
                            <small>{order.product_sku}</small>
                          </span>
                        </div>
                      </td>
                      <td>
                        <div className="progress-cell">
                          <div className="progress-track">
                            <i style={{ width: `${done}%` }} />
                          </div>
                          <span>{done}%</span>
                        </div>
                      </td>
                      <td>
                        <span
                          className={`status-pill ${
                            order.status === 'IN_PROGRESS'
                              ? 'status-blue'
                              : order.status === 'COMPLETED'
                                ? 'status-green'
                                : 'status-amber'
                          }`}
                        >
                          <i /> {order.status.replace('_', ' ')}
                        </span>
                      </td>
                    </tr>
                  )
                })}
                {!orders.length && !isMock && (
                  <tr>
                    <td colSpan={4} className="empty-cell">
                      No production orders returned by the API.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
          <div className="table-footer">
            {orders.length ? `Showing ${orders.length} recent orders` : isMock ? 'Sample preview orders' : 'No live orders'}{' '}
            <button onClick={() => onNavigate('Production')}>
              View all orders <ArrowRight size={13} />
            </button>
          </div>
        </section>
        <section className="panel activity-panel">
          <div className="panel-header">
            <div>
              <h2>Operational pulse</h2>
              <p>Key signals from your floor</p>
            </div>
            <button className="icon-button subtle">
              <MoreHorizontal size={18} />
            </button>
          </div>
          <div className="pulse-row">
            <span className="pulse-icon green">
              <ShieldCheck size={17} />
            </span>
            <div>
              <b>Quality pass rate</b>
              <small>Across inspected units</small>
            </div>
            <strong>{production ? `${production.quality_pass_rate_pct.toFixed(1)}%` : '98.6%'}</strong>
          </div>
          <div className="pulse-row">
            <span className="pulse-icon amber">
              <Wrench size={17} />
            </span>
            <div>
              <b>Maintenance alerts</b>
              <small>
                {maintenance?.overdue_maintenance_count ?? 2} overdue · {maintenance?.open_maintenance_logs ?? 5} open
              </small>
            </div>
            <strong className="alert-number">{maintenance ? maintenance.overdue_maintenance_count : 2}</strong>
          </div>
          <div className="pulse-row">
            <span className="pulse-icon blue">
              <BriefcaseBusiness size={17} />
            </span>
            <div>
              <b>Purchase orders</b>
              <small>{purchaseOrders.length ? `${purchaseOrders.length} recently updated` : 'Awaiting supplier delivery'}</small>
            </div>
            <strong>{metrics?.procurement.open_purchase_orders_count ?? '—'}</strong>
          </div>
          <div className="activity-callout">
            <span className="spark-icon">
              <Activity size={16} />
            </span>
            <div>
              <b>Operations are on track</b>
              <span>All core systems are reporting normally.</span>
            </div>
            <ChevronRight size={16} />
          </div>
        </section>
      </div>
    </>
  )
}

const demoOrders: ProductionOrder[] = [
  { id: 1, order_number: 'WO-2026-0842', product_id: 1, product_sku: 'ASM-2400', product_name: 'Hydraulic Pump Assembly', bom_id: 1, bom_version: '1.0', status: 'IN_PROGRESS', quantity_planned: 500, quantity_produced: 385, quantity_passed: 380, quantity_failed: 5, quantity_scrapped: 0, quantity_pending_qc: 0, created_at: '' },
  { id: 2, order_number: 'WO-2026-0841', product_id: 2, product_sku: 'VAL-0180', product_name: 'Pressure Control Valve', bom_id: 2, bom_version: '2.1', status: 'IN_PROGRESS', quantity_planned: 320, quantity_produced: 224, quantity_passed: 220, quantity_failed: 4, quantity_scrapped: 0, quantity_pending_qc: 0, created_at: '' },
  { id: 3, order_number: 'WO-2026-0840', product_id: 3, product_sku: 'MTR-5502', product_name: 'Servo Motor Unit', bom_id: 3, bom_version: '1.2', status: 'PLANNED', quantity_planned: 250, quantity_produced: 0, quantity_passed: 0, quantity_failed: 0, quantity_scrapped: 0, quantity_pending_qc: 0, created_at: '' },
  { id: 4, order_number: 'WO-2026-0839', product_id: 4, product_sku: 'BRG-0915', product_name: 'Industrial Bearing Set', bom_id: 4, bom_version: '1.0', status: 'COMPLETED', quantity_planned: 400, quantity_produced: 400, quantity_passed: 396, quantity_failed: 4, quantity_scrapped: 0, quantity_pending_qc: 0, created_at: '' },
]

type ModuleRecord = Record<string, unknown>

type SectionKey =
  | 'raw-materials'
  | 'products'
  | 'transactions'
  | 'purchase-orders'
  | 'suppliers'
  | 'goods-receipts'
  | 'production-orders'
  | 'boms'
  | 'quality-inspections'
  | 'machines'
  | 'maintenance-logs'
  | 'report-production-yield'
  | 'report-inventory-valuation'
  | 'report-quality-summary'
  | 'report-procurement'
  | 'report-maintenance-history'
  | 'users'
  | 'roles'

type DataSection = {
  key: SectionKey
  label: string
  url: string
  createLabel?: string
  readRoles?: RoleName[]
  writeRoles?: RoleName[]
}

const moduleSections: Record<string, DataSection[]> = {
  Inventory: [
    { key: 'raw-materials', label: 'Raw materials', url: '/inventory/raw-materials', createLabel: 'New raw material', writeRoles: ['Admin', 'Inventory Manager'] },
    { key: 'products', label: 'Finished goods', url: '/inventory/products', createLabel: 'New product', writeRoles: ['Admin', 'Inventory Manager'] },
    { key: 'transactions', label: 'Stock movements', url: '/inventory/transactions', readRoles: ['Admin', 'Inventory Manager', 'Production Manager', 'Quality Inspector'] },
  ],
  Procurement: [
    { key: 'purchase-orders', label: 'Purchase orders', url: '/purchase-orders', createLabel: 'New purchase order', readRoles: ['Admin', 'Inventory Manager', 'Production Manager', 'Quality Inspector'], writeRoles: ['Admin', 'Inventory Manager'] },
    { key: 'suppliers', label: 'Suppliers', url: '/suppliers', createLabel: 'New supplier', readRoles: ['Admin', 'Inventory Manager', 'Production Manager'], writeRoles: ['Admin', 'Inventory Manager'] },
    { key: 'goods-receipts', label: 'Goods receipts', url: '/goods-receipts', createLabel: 'New receipt (GRN)', readRoles: ['Admin', 'Inventory Manager', 'Quality Inspector'], writeRoles: ['Admin', 'Inventory Manager'] },
  ],
  Production: [
    { key: 'production-orders', label: 'Production orders', url: '/production-orders', createLabel: 'New work order', readRoles: ['Admin', 'Production Manager', 'Inventory Manager', 'Quality Inspector'], writeRoles: ['Admin', 'Production Manager'] },
    { key: 'boms', label: 'Bills of materials', url: '/boms', createLabel: 'New BOM', readRoles: ['Admin', 'Production Manager', 'Inventory Manager', 'Quality Inspector'], writeRoles: ['Admin', 'Production Manager'] },
  ],
  'Quality Control': [
    { key: 'quality-inspections', label: 'Inspections', url: '/quality-inspections', createLabel: 'New inspection', readRoles: ['Admin', 'Quality Inspector', 'Production Manager', 'Inventory Manager'], writeRoles: ['Admin', 'Quality Inspector'] },
  ],
  'Machine Maintenance': [
    { key: 'machines', label: 'Machines', url: '/maintenance/machines', createLabel: 'New machine', readRoles: ['Admin', 'Maintenance Manager', 'Production Manager'], writeRoles: ['Admin', 'Maintenance Manager'] },
    { key: 'maintenance-logs', label: 'Maintenance logs', url: '/maintenance/logs', createLabel: 'New maintenance log', readRoles: ['Admin', 'Maintenance Manager', 'Production Manager'], writeRoles: ['Admin', 'Maintenance Manager'] },
  ],
  Reports: [
    { key: 'report-production-yield', label: 'Production yield', url: '/reports/production-yield', readRoles: ['Admin', 'Production Manager', 'Quality Inspector'] },
    { key: 'report-inventory-valuation', label: 'Inventory valuation', url: '/reports/inventory-valuation', readRoles: ['Admin', 'Inventory Manager', 'Production Manager'] },
    { key: 'report-quality-summary', label: 'Quality summary', url: '/reports/quality-summary', readRoles: ['Admin', 'Quality Inspector', 'Production Manager'] },
    { key: 'report-procurement', label: 'Procurement', url: '/reports/procurement', readRoles: ['Admin', 'Inventory Manager'] },
    { key: 'report-maintenance-history', label: 'Maintenance history', url: '/reports/maintenance-history', readRoles: ['Admin', 'Maintenance Manager', 'Production Manager'] },
  ],
  'User Management': [
    { key: 'users', label: 'Users', url: '/users', createLabel: 'New user', readRoles: ['Admin'], writeRoles: ['Admin'] },
    { key: 'roles', label: 'Roles', url: '/roles' },
  ],
}

const pageCopy: Record<string, { description: string; icon: typeof Boxes }> = {
  Inventory: { description: 'Track raw materials, finished goods, and stock movements.', icon: Boxes },
  Procurement: { description: 'Manage suppliers, purchasing activity, and incoming receipts.', icon: ShoppingCart },
  Production: { description: 'Monitor work orders and the bills of materials behind them.', icon: Factory },
  'Quality Control': { description: 'Review inspection outcomes and quality records.', icon: ClipboardCheck },
  'Machine Maintenance': { description: 'Review machine status and maintenance work.', icon: Wrench },
  Reports: { description: 'Explore operational reports from your ERP data.', icon: FileBarChart },
  'User Management': { description: 'Review user accounts and assigned roles.', icon: Users },
}

function canAccessSection(section: DataSection, user: User | null): boolean {
  if (!user || !section.readRoles) return true
  return section.readRoles.includes(user.role.name as RoleName)
}

function canWriteSection(section: DataSection | undefined, user: User | null): boolean {
  if (!section || !user || !section.writeRoles) return false
  return section.writeRoles.includes(user.role.name as RoleName)
}

function extractRecords(data: unknown): ModuleRecord[] {
  if (Array.isArray(data)) return data.filter((row): row is ModuleRecord => !!row && typeof row === 'object')
  if (!data || typeof data !== 'object') return []
  const obj = data as Record<string, unknown>
  for (const key of ['items', 'rows', 'suppliers', 'records', 'results']) {
    if (Array.isArray(obj[key])) return (obj[key] as unknown[]).filter((row): row is ModuleRecord => !!row && typeof row === 'object')
  }
  const nested = Object.values(obj).find((value) => Array.isArray(value))
  if (Array.isArray(nested)) return nested.filter((row): row is ModuleRecord => !!row && typeof row === 'object')
  return [obj]
}

function extractReportSummary(data: unknown): Array<{ label: string; value: string }> {
  if (!data || typeof data !== 'object' || Array.isArray(data)) return []
  const obj = data as Record<string, unknown>
  return Object.entries(obj)
    .filter(([key, val]) => !Array.isArray(val) && val !== null && val !== undefined && key !== 'generated_at')
    .map(([key, val]) => ({
      label: key.replaceAll('_', ' '),
      value: String(val),
    }))
}

function displayValue(value: unknown) {
  if (value === null || value === undefined || value === '') return '—'
  if (typeof value === 'object') {
    if (Array.isArray(value)) return `${value.length} items`
    const obj = value as Record<string, unknown>
    if (typeof obj.name === 'string') return obj.name
    return 'Details available'
  }
  return String(value).replaceAll('_', ' ')
}

async function fetchSectionData(key: SectionKey, page: number): Promise<unknown> {
  const params = { page, page_size: 25 }
  switch (key) {
    case 'raw-materials':
      return inventoryService.listRawMaterials(params)
    case 'products':
      return inventoryService.listProducts(params)
    case 'transactions':
      return inventoryService.listTransactions(params)
    case 'purchase-orders':
      return procurementService.listPurchaseOrders(params)
    case 'suppliers':
      return procurementService.listSuppliers(params)
    case 'goods-receipts':
      return procurementService.listGoodsReceipts(params)
    case 'production-orders':
      return productionService.listOrders(params)
    case 'boms':
      return productionService.listBOMs(params)
    case 'quality-inspections':
      return qualityService.listInspections(params)
    case 'machines':
      return maintenanceService.listMachines(params)
    case 'maintenance-logs':
      return maintenanceService.listLogs(params)
    case 'users':
      return usersService.listUsers(params)
    case 'roles':
      return usersService.listRoles()
    case 'report-production-yield':
      return reportsService.get('/reports/production-yield')
    case 'report-inventory-valuation':
      return reportsService.get('/reports/inventory-valuation')
    case 'report-quality-summary':
      return reportsService.get('/reports/quality-summary')
    case 'report-procurement':
      return reportsService.get('/reports/procurement')
    case 'report-maintenance-history':
      return reportsService.get('/reports/maintenance-history')
  }
}

function createIntentForSection(key: SectionKey): ModalIntent | null {
  switch (key) {
    case 'raw-materials':
      return { kind: 'raw-material' }
    case 'products':
      return { kind: 'product' }
    case 'suppliers':
      return { kind: 'supplier' }
    case 'purchase-orders':
      return { kind: 'purchase-order' }
    case 'goods-receipts':
      return { kind: 'goods-receipt' }
    case 'boms':
      return { kind: 'bom' }
    case 'production-orders':
      return { kind: 'production-order' }
    case 'quality-inspections':
      return { kind: 'quality-inspection' }
    case 'machines':
      return { kind: 'machine' }
    case 'maintenance-logs':
      return { kind: 'maintenance-log' }
    case 'users':
      return { kind: 'user' }
    default:
      return null
  }
}

function SettingsView({ isAuthenticated, onRequestLogin }: { isAuthenticated: boolean; onRequestLogin: () => void }) {
  const [compactMode, setCompactMode] = useState(() => localStorage.getItem('sf_compact_mode') === 'true')
  const [emailAlerts, setEmailAlerts] = useState(() => localStorage.getItem('sf_email_alerts') !== 'false')
  const [lowStockAlerts, setLowStockAlerts] = useState(() => localStorage.getItem('sf_low_stock_alerts') !== 'false')
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [pwSaving, setPwSaving] = useState(false)
  const [pwError, setPwError] = useState('')
  const [pwSuccess, setPwSuccess] = useState('')

  const handleChangePassword = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setPwError('')
    setPwSuccess('')
    if (!currentPassword || newPassword.length < 8) {
      setPwError('Enter your current password and a new password of at least 8 characters.')
      return
    }
    setPwSaving(true)
    try {
      const res = await authService.changePassword(currentPassword, newPassword)
      setPwSuccess(res.message)
      setCurrentPassword('')
      setNewPassword('')
    } catch (cause) {
      setPwError(errorMessage(cause))
    } finally {
      setPwSaving(false)
    }
  }

  return (
    <section className="module-view">
      <div className="module-title">
        <span className="module-icon">
          <Settings size={21} />
        </span>
        <div>
          <h1>Settings</h1>
          <p>Personalize how SmartFactory works for you.</p>
        </div>
      </div>
      <div className="settings-grid">
        <section className="panel settings-card">
          <h2>Appearance</h2>
          <p>Choose a comfortable density for operational tables.</p>
          <button
            className={`setting-row ${compactMode ? 'setting-on' : ''}`}
            onClick={() => {
              const next = !compactMode
              setCompactMode(next)
              localStorage.setItem('sf_compact_mode', String(next))
            }}
          >
            <span>
              <b>Compact tables</b>
              <small>Reduce row height to see more records at once.</small>
            </span>
            <i className="toggle-switch" />
          </button>
        </section>
        <section className="panel settings-card">
          <h2>Notifications</h2>
          <p>Choose which operational reminders you want to see.</p>
          <button
            className={`setting-row ${emailAlerts ? 'setting-on' : ''}`}
            onClick={() => {
              const next = !emailAlerts
              setEmailAlerts(next)
              localStorage.setItem('sf_email_alerts', String(next))
            }}
          >
            <span>
              <b>Email notifications</b>
              <small>Receive updates about activity in your workspace.</small>
            </span>
            <i className="toggle-switch" />
          </button>
          <button
            className={`setting-row ${lowStockAlerts ? 'setting-on' : ''}`}
            onClick={() => {
              const next = !lowStockAlerts
              setLowStockAlerts(next)
              localStorage.setItem('sf_low_stock_alerts', String(next))
            }}
          >
            <span>
              <b>Low stock reminders</b>
              <small>Flag items at or below reorder levels.</small>
            </span>
            <i className="toggle-switch" />
          </button>
        </section>
        <section className="panel settings-card">
          <h2>Security</h2>
          <p>Update the password for your SmartFactory account.</p>
          {!isAuthenticated ? (
            <div className="module-notice">
              <CircleHelp size={16} />
              <span>Sign in to change your account password.</span>
              <button onClick={onRequestLogin}>Sign in</button>
            </div>
          ) : (
            <form className="erp-form" onSubmit={handleChangePassword}>
              {pwError && (
                <div className="module-error">
                  <AlertTriangle size={16} />
                  <span>{pwError}</span>
                </div>
              )}
              {pwSuccess && (
                <div className="module-success">
                  <CheckCircle2 size={16} />
                  <span>{pwSuccess}</span>
                </div>
              )}
              <label className="erp-field">
                <span>Current password</span>
                <input
                  type="password"
                  required
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  disabled={pwSaving}
                />
              </label>
              <label className="erp-field">
                <span>New password (min 8 chars)</span>
                <input
                  type="password"
                  required
                  minLength={8}
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  disabled={pwSaving}
                />
              </label>
              <div>
                <button type="submit" className="primary-action" disabled={pwSaving}>
                  {pwSaving ? 'Updating...' : 'Update password'}
                </button>
              </div>
            </form>
          )}
        </section>
      </div>
    </section>
  )
}

function ModulePage({
  page,
  user,
  onRequestLogin,
  onDataChanged,
}: {
  page: string
  user: User | null
  onRequestLogin: () => void
  onDataChanged: () => void
}) {
  const [sectionIndex, setSectionIndex] = useState(0)
  const [pageNumber, setPageNumber] = useState(1)
  const [meta, setMeta] = useState<PaginationMeta | null>(null)
  const [reportSummary, setReportSummary] = useState<Array<{ label: string; value: string }>>([])
  const [records, setRecords] = useState<ModuleRecord[]>([])
  const [loading, setLoading] = useState(false)
  const [busyKey, setBusyKey] = useState('')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')
  const [details, setDetails] = useState<ModuleRecord | null>(null)
  const [modalIntent, setModalIntent] = useState<ModalIntent | null>(null)
  const [refreshKey, setRefreshKey] = useState(0)
  const [query, setQuery] = useState('')
  const compactMode = localStorage.getItem('sf_compact_mode') === 'true'

  const allSections = moduleSections[page] || []
  const sections = allSections.filter((entry) => canAccessSection(entry, user))
  const section = sections[sectionIndex] || sections[0]
  const copy = pageCopy[page]
  const isAuthenticated = !!user
  const canWrite = isAuthenticated && canWriteSection(section, user)
  const createIntent = section ? createIntentForSection(section.key) : null

  useEffect(() => {
    setSectionIndex(0)
    setPageNumber(1)
    setQuery('')
    setSuccess('')
    setError('')
  }, [page])

  useEffect(() => {
    setPageNumber(1)
    setQuery('')
  }, [sectionIndex])

  useEffect(() => {
    if (!section) return
    if (!isAuthenticated) {
      setRecords([])
      setMeta(null)
      setReportSummary([])
      setLoading(false)
      setError('Sign in to load live records from the SmartFactory ERP API.')
      return
    }
    let mounted = true
    setLoading(true)
    setError('')
    fetchSectionData(section.key, pageNumber)
      .then((data) => {
        if (!mounted) return
        setRecords(extractRecords(data))
        if (data && typeof data === 'object' && !Array.isArray(data) && 'meta' in data) {
          setMeta((data as { meta: PaginationMeta }).meta)
        } else {
          setMeta(null)
        }
        setReportSummary(section.key.startsWith('report-') ? extractReportSummary(data) : [])
      })
      .catch((cause: unknown) => {
        if (mounted) setError(errorMessage(cause))
      })
      .finally(() => {
        if (mounted) setLoading(false)
      })
    return () => {
      mounted = false
    }
  }, [section?.key, pageNumber, refreshKey, isAuthenticated])

  if (page === 'Settings') {
    return <SettingsView isAuthenticated={isAuthenticated} onRequestLogin={onRequestLogin} />
  }

  const runRowAction = async (actionKey: string, action: () => Promise<unknown>, okMessage: string) => {
    setBusyKey(actionKey)
    setError('')
    setSuccess('')
    try {
      await action()
      setSuccess(okMessage)
      setRefreshKey((k) => k + 1)
      onDataChanged()
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setBusyKey('')
    }
  }

  const renderRowActions = (record: ModuleRecord) => {
    if (!section || !canWrite) return null
    const id = Number(record.id)
    switch (section.key) {
      case 'raw-materials':
        return (
          <>
            <button className="row-action" onClick={() => setModalIntent({ kind: 'raw-material', record: record as unknown as RawMaterial })}>
              Edit
            </button>
            <button className="row-action" onClick={() => setModalIntent({ kind: 'adjust-stock', itemType: 'RAW_MATERIAL', record: record as unknown as RawMaterial })}>
              Adjust
            </button>
          </>
        )
      case 'products':
        return (
          <>
            <button className="row-action" onClick={() => setModalIntent({ kind: 'product', record: record as unknown as Product })}>
              Edit
            </button>
            <button className="row-action" onClick={() => setModalIntent({ kind: 'adjust-stock', itemType: 'FINISHED_PRODUCT', record: record as unknown as Product })}>
              Adjust
            </button>
          </>
        )
      case 'suppliers':
        return (
          <button className="row-action" onClick={() => setModalIntent({ kind: 'supplier', record: record as unknown as Supplier })}>
            Edit
          </button>
        )
      case 'purchase-orders': {
        const po = record as unknown as PurchaseOrder
        return (
          <>
            {po.status === 'DRAFT' && (
              <>
                <button className="row-action" onClick={() => setModalIntent({ kind: 'purchase-order', record: po })}>
                  Edit
                </button>
                <button
                  className="row-action action-success"
                  disabled={busyKey === `po-app-${id}`}
                  onClick={() => runRowAction(`po-app-${id}`, () => procurementService.approvePurchaseOrder(id), `Approved PO ${po.po_number}.`)}
                >
                  Approve
                </button>
              </>
            )}
            {(po.status === 'DRAFT' || po.status === 'APPROVED') && (
              <button
                className="row-action action-danger"
                disabled={busyKey === `po-can-${id}`}
                onClick={() => runRowAction(`po-can-${id}`, () => procurementService.cancelPurchaseOrder(id), `Cancelled PO ${po.po_number}.`)}
              >
                Cancel
              </button>
            )}
          </>
        )
      }
      case 'boms':
        return (
          <button className="row-action" onClick={() => setModalIntent({ kind: 'bom', record: record as unknown as BOM })}>
            Edit
          </button>
        )
      case 'production-orders': {
        const wo = record as unknown as ProductionOrder
        return (
          <>
            {wo.status === 'PLANNED' && (
              <>
                <button
                  className="row-action action-success"
                  disabled={busyKey === `wo-start-${id}`}
                  onClick={() => runRowAction(`wo-start-${id}`, () => productionService.startOrder(id), `Started ${wo.order_number}.`)}
                >
                  Start
                </button>
                <button
                  className="row-action action-danger"
                  disabled={busyKey === `wo-can-${id}`}
                  onClick={() => runRowAction(`wo-can-${id}`, () => productionService.cancelOrder(id), `Cancelled ${wo.order_number}.`)}
                >
                  Cancel
                </button>
              </>
            )}
            {wo.status === 'IN_PROGRESS' && (
              <>
                {!wo.bom_consumed && (
                  <button className="row-action" onClick={() => setModalIntent({ kind: 'consume-materials', record: wo })}>
                    Consume
                  </button>
                )}
                <button className="row-action action-success" onClick={() => setModalIntent({ kind: 'complete-production', record: wo })}>
                  Complete
                </button>
              </>
            )}
          </>
        )
      }
      case 'machines':
        return (
          <button className="row-action" onClick={() => setModalIntent({ kind: 'machine', record: record as unknown as Machine })}>
            Edit
          </button>
        )
      case 'maintenance-logs': {
        const log = record as unknown as MaintenanceLog
        return (
          <>
            {log.status === 'SCHEDULED' && (
              <>
                <button
                  className="row-action action-success"
                  disabled={busyKey === `ml-start-${id}`}
                  onClick={() => runRowAction(`ml-start-${id}`, () => maintenanceService.startLog(id), `Started ${log.log_number}.`)}
                >
                  Start
                </button>
                <button
                  className="row-action action-danger"
                  disabled={busyKey === `ml-can-${id}`}
                  onClick={() => runRowAction(`ml-can-${id}`, () => maintenanceService.cancelLog(id), `Cancelled ${log.log_number}.`)}
                >
                  Cancel
                </button>
              </>
            )}
            {log.status === 'IN_PROGRESS' && (
              <button className="row-action action-success" onClick={() => setModalIntent({ kind: 'complete-maintenance', record: log })}>
                Complete
              </button>
            )}
          </>
        )
      }
      case 'users': {
        const target = record as unknown as User
        return (
          <>
            <button className="row-action" onClick={() => setModalIntent({ kind: 'user', record: target })}>
              Edit
            </button>
            {target.is_active && target.id !== user?.id && (
              <button
                className="row-action action-danger"
                disabled={busyKey === `usr-deact-${id}`}
                onClick={() => runRowAction(`usr-deact-${id}`, () => usersService.deactivateUser(id), `Deactivated ${target.username}.`)}
              >
                Deactivate
              </button>
            )}
          </>
        )
      }
      default:
        return null
    }
  }

  const filtered = records.filter((record) => JSON.stringify(record).toLowerCase().includes(query.toLowerCase()))
  const columns = filtered.length
    ? Object.keys(filtered[0])
        .filter((key) => !['items', 'consumptions', 'created_at', 'updated_at', 'description', 'notes', 'address', 'defect_notes', 'resolution_notes'].includes(key))
        .slice(0, 6)
    : []

  const exportCsv = () => {
    if (!filtered.length) return
    const csv = [
      columns.join(','),
      ...filtered.map((record) => columns.map((key) => `"${String(displayValue(record[key])).replaceAll('"', '""')}"`).join(',')),
    ].join('\n')
    const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv;charset=utf-8' }))
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = `${page.toLowerCase().replaceAll(' ', '-')}-${section?.label.toLowerCase().replaceAll(' ', '-') || 'data'}.csv`
    anchor.click()
    URL.revokeObjectURL(url)
  }

  const PageIcon = copy.icon
  return (
    <section className="module-view">
      <div className="module-heading">
        <div className="module-title">
          <span className="module-icon">
            <PageIcon size={21} />
          </span>
          <div>
            <h1>{page}</h1>
            <p>{copy.description}</p>
          </div>
        </div>
        <div className="module-actions">
          <button className="secondary-action" onClick={exportCsv} disabled={!filtered.length}>
            <Download size={16} /> Export CSV
          </button>
          {canWrite && createIntent && (
            <button
              className="primary-action"
              onClick={() => {
                setSuccess('')
                setModalIntent(createIntent)
              }}
            >
              <Plus size={16} /> {section?.createLabel || 'New record'}
            </button>
          )}
        </div>
      </div>

      <div className="module-toolbar">
        {sections.length > 1 && (
          <div className="section-tabs">
            {sections.map((entry, index) => (
              <button key={entry.url} className={sectionIndex === index ? 'selected' : ''} onClick={() => setSectionIndex(index)}>
                {entry.label}
              </button>
            ))}
          </div>
        )}
        <label className="module-search">
          <Search size={16} />
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder={`Search ${section?.label.toLowerCase() || page.toLowerCase()}...`}
          />
        </label>
        <button className="secondary-action refresh-action" onClick={() => setRefreshKey((key) => key + 1)}>
          <RefreshCw size={15} /> Refresh
        </button>
        <button
          className="filter-action"
          aria-label="Focus search"
          onClick={() => document.querySelector<HTMLInputElement>('.module-search input')?.focus()}
        >
          <SlidersHorizontal size={16} />
        </button>
      </div>

      {success && (
        <div className="module-success">
          <CheckCircle2 size={17} />
          <span>{success}</span>
          <button onClick={() => setSuccess('')} aria-label="Dismiss success">
            ×
          </button>
        </div>
      )}
      {error && (
        <div className="module-error">
          <AlertTriangle size={17} />
          <span>{error}</span>
          {isAuthenticated ? (
            <button onClick={() => setRefreshKey((key) => key + 1)}>Try again</button>
          ) : (
            <button onClick={onRequestLogin}>Sign in</button>
          )}
        </div>
      )}

      {reportSummary.length > 0 && (
        <div className="report-summary-strip">
          {reportSummary.map((item) => (
            <div className="report-stat" key={item.label}>
              <span>{item.label}</span>
              <b>{item.value}</b>
            </div>
          ))}
        </div>
      )}

      <div className={`panel module-table-panel ${compactMode ? 'compact-table' : ''}`}>
        <div className="module-table-heading">
          <div>
            <h2>{section?.label || page}</h2>
            <p>
              {meta ? `${meta.total} total records · page ${meta.page} of ${Math.max(meta.total_pages, 1)}` : `${records.length} records loaded from the ERP API`}
            </p>
          </div>
          <span className="api-live-tag">
            <span className="live-dot" /> API connected
          </span>
        </div>
        <div className="module-table-scroll">
          <table>
            <thead>
              <tr>
                {columns.map((column) => (
                  <th key={column}>{column.replaceAll('_', ' ').toUpperCase()}</th>
                ))}
                {columns.length > 0 && <th>ACTIONS</th>}
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td className="module-state" colSpan={Math.max(columns.length + 1, 1)}>
                    <span className="spinner" /> Loading {section?.label.toLowerCase()}...
                  </td>
                </tr>
              ) : error ? (
                <tr>
                  <td className="module-state" colSpan={Math.max(columns.length + 1, 1)}>
                    Could not load these records. Check the API connection and your account access.
                  </td>
                </tr>
              ) : !filtered.length ? (
                <tr>
                  <td className="module-state" colSpan={Math.max(columns.length + 1, 1)}>
                    {query ? 'No matching records. Try another search.' : 'No records found for this view.'}
                  </td>
                </tr>
              ) : (
                filtered.map((record, index) => (
                  <tr key={String(record.id ?? record.code ?? index)}>
                    {columns.map((column) => (
                      <td key={column}>{displayValue(record[column])}</td>
                    ))}
                    <td>
                      <div className="row-actions-group">
                        {renderRowActions(record)}
                        <button className="row-action" onClick={() => setDetails(record)}>
                          Details <ArrowRight size={14} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        <div className="module-table-footer">
          <span>Showing {filtered.length} of {meta ? meta.total : records.length} records</span>
          {meta && meta.total_pages > 1 ? (
            <div className="pagination-controls">
              <button disabled={pageNumber <= 1 || loading} onClick={() => setPageNumber((p) => Math.max(1, p - 1))}>
                Prev
              </button>
              <span>
                {pageNumber} / {meta.total_pages}
              </span>
              <button disabled={pageNumber >= meta.total_pages || loading} onClick={() => setPageNumber((p) => p + 1)}>
                Next
              </button>
            </div>
          ) : (
            <span>Source: FastAPI</span>
          )}
        </div>
      </div>

      {details && (
        <div className="details-overlay" onClick={() => setDetails(null)}>
          <section className="details-dialog" onClick={(event) => event.stopPropagation()}>
            <div className="panel-header">
              <div>
                <h2>Record details</h2>
                <p>Fields returned by the ERP API</p>
              </div>
              <button className="icon-button" onClick={() => setDetails(null)} aria-label="Close details">
                ×
              </button>
            </div>
            <pre>{JSON.stringify(details, null, 2)}</pre>
          </section>
        </div>
      )}

      {modalIntent && (
        <RecordModal
          intent={modalIntent}
          onClose={() => setModalIntent(null)}
          onSaved={(message) => {
            setModalIntent(null)
            setSuccess(message)
            setRefreshKey((k) => k + 1)
            onDataChanged()
          }}
        />
      )}
    </section>
  )
}

function LoginScreen({
  notice,
  onSuccess,
  onDemoPreview,
}: {
  notice: string
  onSuccess: (user: User) => void
  onDemoPreview: () => void
}) {
  const [identifier, setIdentifier] = useState('')
  const [password, setPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    const trimmed = identifier.trim()
    if (trimmed.length < 3) {
      setError('Enter your email address or username (at least 3 characters).')
      return
    }
    if (!password) {
      setError('Enter your password.')
      return
    }

    setSubmitting(true)
    setError('')
    try {
      const response = await authService.login(trimmed, password)
      onSuccess(response.user)
    } catch (cause: unknown) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="auth-shell">
      <div className="auth-card">
        <div className="auth-brand">
          <span className="brand-mark">
            <Factory size={20} />
          </span>
          <div className="auth-brand-copy">
            <b>smartfactory</b>
            <small>OPERATIONS CLOUD</small>
          </div>
        </div>
        <h1>Sign in to your workspace</h1>
        <p className="auth-subtitle">Authenticate with your SmartFactory ERP account to access live factory metrics and operations.</p>
        {notice && (
          <div className="auth-notice">
            <AlertTriangle size={16} />
            <span>{notice}</span>
          </div>
        )}
        {error && (
          <div className="auth-error">
            <AlertTriangle size={16} />
            <span>{error}</span>
          </div>
        )}
        <form className="auth-form" onSubmit={handleSubmit} noValidate>
          <label className="auth-field">
            <span>Email or username</span>
            <div className="auth-input-wrap">
              <Mail size={16} />
              <input
                type="text"
                autoComplete="username"
                placeholder="admin@smartfactory.com"
                value={identifier}
                onChange={(event) => setIdentifier(event.target.value)}
                disabled={submitting}
              />
            </div>
          </label>
          <label className="auth-field">
            <span>Password</span>
            <div className="auth-input-wrap">
              <Lock size={16} />
              <input
                type={showPassword ? 'text' : 'password'}
                autoComplete="current-password"
                placeholder="Enter your password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                disabled={submitting}
              />
              <button
                type="button"
                className="auth-visibility"
                onClick={() => setShowPassword((visible) => !visible)}
                aria-label={showPassword ? 'Hide password' : 'Show password'}
              >
                {showPassword ? <EyeOff size={16} /> : <Eye size={16} />}
              </button>
            </div>
          </label>
          <button type="submit" className="primary-action auth-submit" disabled={submitting}>
            {submitting ? (
              <>
                <span className="spinner auth-spinner" /> Signing in...
              </>
            ) : (
              <>
                <LogIn size={16} /> Sign in
              </>
            )}
          </button>
        </form>
        <div className="auth-divider">
          <span>or</span>
        </div>
        <button type="button" className="secondary-action auth-demo" onClick={onDemoPreview} disabled={submitting}>
          <Sparkles size={15} /> Explore demo preview
        </button>
      </div>
    </div>
  )
}

function App() {
  const [user, setUser] = useState<User | null>(() => (getAccessToken() ? getStoredUser() : null))
  const [demoMode, setDemoMode] = useState(false)
  const [authNotice, setAuthNotice] = useState('')
  const [active, setActive] = useState('Dashboard')
  const [summary, setSummary] = useState<DashboardSummary>()
  const [orders, setOrders] = useState<ProductionOrder[]>([])
  const [purchaseOrders, setPurchaseOrders] = useState<PurchaseOrder[]>([])
  const [loading, setLoading] = useState(false)
  const [apiError, setApiError] = useState('')
  const [dashboardRefreshKey, setDashboardRefreshKey] = useState(0)
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [searchOpen, setSearchOpen] = useState(false)
  const [profileOpen, setProfileOpen] = useState(false)
  const [globalSearch, setGlobalSearch] = useState('')
  const [notificationsOpen, setNotificationsOpen] = useState(false)

  useEffect(() => {
    const handleUnauthorized = () => {
      setUser(null)
      setDemoMode(false)
      setSummary(undefined)
      setOrders([])
      setPurchaseOrders([])
      setApiError('')
      setLoading(false)
      setAuthNotice('Your session has expired. Please sign in again.')
    }
    window.addEventListener('sf:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('sf:unauthorized', handleUnauthorized)
  }, [])

  useEffect(() => {
    if (!getAccessToken()) return
    let activeSession = true
    authService
      .me()
      .then((freshUser) => {
        if (activeSession) setUser(freshUser)
      })
      .catch(() => {
        // 401/403 handled by interceptor or login flow
      })
    return () => {
      activeSession = false
    }
  }, [])

  useEffect(() => {
    if (!user || !getAccessToken()) {
      setLoading(false)
      return
    }
    let live = true
    setLoading(true)
    setApiError('')
    const role = user.role.name as RoleName
    const canReadOrders = ['Admin', 'Production Manager', 'Inventory Manager', 'Quality Inspector'].includes(role)
    Promise.allSettled([
      dashboardService.summary(),
      canReadOrders ? dashboardService.productionOrders() : Promise.resolve([]),
      canReadOrders ? dashboardService.purchaseOrders() : Promise.resolve([]),
    ]).then((results) => {
      if (!live) return
      const [sum, production, procurement] = results
      if (sum.status === 'fulfilled') setSummary(sum.value)
      if (production.status === 'fulfilled') setOrders(production.value)
      if (procurement.status === 'fulfilled') setPurchaseOrders(procurement.value)
      const failure = results.find((result) => result.status === 'rejected')
      if (failure?.status === 'rejected') setApiError(errorMessage(failure.reason))
      setLoading(false)
    })
    return () => {
      live = false
    }
  }, [user?.id, user?.role?.name, dashboardRefreshKey])

  const logout = () => {
    authService.logout()
    setUser(null)
    setDemoMode(false)
    setSummary(undefined)
    setOrders([])
    setPurchaseOrders([])
    setApiError('')
    setAuthNotice('')
    setProfileOpen(false)
    setActive('Dashboard')
  }

  const requestLogin = () => {
    setDemoMode(false)
    setAuthNotice('')
    setProfileOpen(false)
  }

  if (!user && !demoMode) {
    return (
      <LoginScreen
        notice={authNotice}
        onSuccess={(authenticatedUser) => {
          setUser(authenticatedUser)
          setDemoMode(false)
          setAuthNotice('')
          setApiError('')
          setActive('Dashboard')
        }}
        onDemoPreview={() => {
          clearAuthSession()
          setAuthNotice('')
          setDemoMode(true)
        }}
      />
    )
  }

  const visibleNavSections = navSections.map((section) => ({
    ...section,
    items: section.items.filter((item) => {
      if (item.name === 'Dashboard' || item.name === 'Settings') return true
      const sectionsForPage = moduleSections[item.name] || []
      return sectionsForPage.some((entry) => canAccessSection(entry, user))
    }),
  }))

  const navigate = (page: string) => {
    setActive(page)
    setSidebarOpen(false)
    setProfileOpen(false)
    setSearchOpen(false)
  }
  const runGlobalSearch = () => {
    const match = [...visibleNavSections.flatMap((section) => section.items.map((item) => item.name)), 'Settings'].find((page) =>
      page.toLowerCase().includes(globalSearch.trim().toLowerCase()),
    )
    if (match) navigate(match)
  }
  const displayName = user?.full_name || 'Alex Morgan'
  const initials = displayName
    .split(' ')
    .map((part: string) => part[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  return (
    <div className="app-shell">
      {sidebarOpen && <button className="mobile-overlay" onClick={() => setSidebarOpen(false)} aria-label="Close navigation" />}
      <aside className={`sidebar ${sidebarOpen ? 'sidebar-open' : ''}`}>
        <div className="brand">
          <span className="brand-mark">
            <Factory size={20} />
          </span>
          <span className="brand-copy">
            <b>smartfactory</b>
            <small>OPERATIONS CLOUD</small>
          </span>
          <button className="sidebar-collapse">
            <ChevronLeft size={16} />
          </button>
        </div>
        <div className="plant-selector">
          <span className="plant-symbol">
            <Factory size={16} />
          </span>
          <span>
            <b>Northstar Works</b>
            <small>Manufacturing plant</small>
          </span>
          <ChevronDown size={14} />
        </div>
        <nav>
          {visibleNavSections.map((section) => (
            <div className="nav-section" key={section.label}>
              <span className="nav-label">{section.label}</span>
              {section.items.map((item) => (
                <button key={item.name} className={`nav-item ${active === item.name ? 'active' : ''}`} onClick={() => navigate(item.name)}>
                  <item.icon size={18} />
                  <span>{item.name}</span>
                  {item.name === 'Inventory' && summary && summary.inventory.low_stock_raw_materials + summary.inventory.low_stock_products > 0 && (
                    <i className="nav-badge">{summary.inventory.low_stock_raw_materials + summary.inventory.low_stock_products}</i>
                  )}
                </button>
              ))}
            </div>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="help-card">
            <span className="help-icon">
              <CircleHelp size={17} />
            </span>
            <span>
              <b>Need a hand?</b>
              <small>Visit the help center</small>
            </span>
            <ArrowRight size={14} />
          </div>
          <div className="sidebar-user">
            <span className="avatar">{initials}</span>
            <span className="user-details">
              <b>{displayName}</b>
              <small>{user?.role?.name || 'Demo Preview'}</small>
            </span>
            <button className="icon-button sidebar-menu" onClick={() => setProfileOpen(!profileOpen)} aria-label="Profile menu">
              <MoreHorizontal size={19} />
            </button>
          </div>
        </div>
      </aside>
      <main className="workspace">
        <header className="topbar">
          <div className="top-left">
            <button className="mobile-menu icon-button" onClick={() => setSidebarOpen(true)} aria-label="Open navigation">
              <Menu size={20} />
            </button>
            <div className="breadcrumbs">
              <span>Workspace</span>
              <ChevronRight size={13} />
              <b>{active}</b>
            </div>
          </div>
          <div className="top-actions">
            <button className="search-trigger" onClick={() => setSearchOpen(!searchOpen)}>
              <Search size={16} />
              <span>Search anything...</span>
              <kbd>
                <Command size={11} /> K
              </kbd>
            </button>
            <button className="top-icon" aria-label="Help" onClick={() => setNotificationsOpen(!notificationsOpen)}>
              <CircleHelp size={18} />
            </button>
            <button className="top-icon notification" aria-label="Notifications" onClick={() => setNotificationsOpen(!notificationsOpen)}>
              <Bell size={18} />
              <i />
            </button>
            <span className="top-divider" />
            <button className="profile-trigger" onClick={() => setProfileOpen(!profileOpen)}>
              <span className="avatar small-avatar">{initials}</span>
              <span className="profile-name">{displayName}</span>
              <ChevronDown size={14} />
            </button>
            {profileOpen && (
              <div className="profile-menu">
                <div className="profile-menu-head">
                  <b>{displayName}</b>
                  <span>{user?.email || 'demo@smartfactory.com'}</span>
                </div>
                <button onClick={() => navigate('Settings')}>
                  <Settings size={15} /> Account settings
                </button>
                {user ? (
                  <button className="logout-button" onClick={logout}>
                    <LogOut size={15} /> Log out
                  </button>
                ) : (
                  <button onClick={requestLogin}>
                    <LogIn size={15} /> Sign in
                  </button>
                )}
              </div>
            )}
            {searchOpen && (
              <div className="search-popover">
                <Search size={17} />
                <input
                  autoFocus
                  value={globalSearch}
                  placeholder="Search modules..."
                  onChange={(event) => setGlobalSearch(event.target.value)}
                  onKeyDown={(event) => {
                    if (event.key === 'Escape') setSearchOpen(false)
                    if (event.key === 'Enter') runGlobalSearch()
                  }}
                />
                <kbd onClick={runGlobalSearch}>ENTER</kbd>
              </div>
            )}
            {notificationsOpen && (
              <div className="profile-menu notification-menu">
                <div className="profile-menu-head">
                  <b>Notifications</b>
                  <span>Operational updates from your workspace</span>
                </div>
                <p>No new notifications.</p>
                <button onClick={() => navigate('Machine Maintenance')}>
                  <Wrench size={15} /> Open maintenance
                </button>
              </div>
            )}
          </div>
        </header>
        <div className="content">
          {active === 'Dashboard' ? (
            <Dashboard
              summary={summary}
              orders={orders}
              purchaseOrders={purchaseOrders}
              isMock={!user || !summary}
              userName={displayName}
              onNavigate={navigate}
              onRequestLogin={!user ? requestLogin : undefined}
            />
          ) : (
            <ModulePage
              page={active}
              user={user}
              onRequestLogin={requestLogin}
              onDataChanged={() => setDashboardRefreshKey((k) => k + 1)}
            />
          )}
          {loading && active === 'Dashboard' && (
            <div className="loading-status">
              <span className="spinner" /> Connecting to SmartFactory API...
            </div>
          )}
          {apiError && !loading && active === 'Dashboard' && (
            <div className="api-status">
              <AlertTriangle size={14} />
              {apiError} <button onClick={() => setDashboardRefreshKey((key) => key + 1)}>Retry</button>
            </div>
          )}
        </div>
        <footer className="page-footer">
          <span>
            <span className={summary ? 'live-dot' : 'offline-dot'} />
            {summary ? 'All systems operational' : 'Demo preview'}
          </span>
          <span>
            SmartFactory ERP <i /> v1.0.0
          </span>
        </footer>
      </main>
    </div>
  )
}

export default App
