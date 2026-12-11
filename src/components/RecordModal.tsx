import { type FormEvent, useEffect, useState } from 'react'
import { AlertTriangle, Plus, Trash2 } from 'lucide-react'
import { errorMessage } from '../lib/api'
import { inventoryService } from '../services/inventory'
import { maintenanceService } from '../services/maintenance'
import { procurementService } from '../services/procurement'
import { productionService } from '../services/production'
import { qualityService } from '../services/quality'
import { usersService } from '../services/users'
import type {
  AdjustmentDirection,
  BOM,
  Machine,
  MachineStatus,
  MaintenanceLog,
  MaintenancePriority,
  MaintenanceType,
  Product,
  ProductionOrder,
  PurchaseOrder,
  RawMaterial,
  RoleName,
  Supplier,
  User,
} from '../types/api'

export type ModalIntent =
  | { kind: 'raw-material'; record?: RawMaterial }
  | { kind: 'product'; record?: Product }
  | { kind: 'adjust-stock'; itemType: 'RAW_MATERIAL' | 'FINISHED_PRODUCT'; record: RawMaterial | Product }
  | { kind: 'supplier'; record?: Supplier }
  | { kind: 'purchase-order'; record?: PurchaseOrder }
  | { kind: 'goods-receipt' }
  | { kind: 'bom'; record?: BOM }
  | { kind: 'production-order' }
  | { kind: 'consume-materials'; record: ProductionOrder }
  | { kind: 'complete-production'; record: ProductionOrder }
  | { kind: 'quality-inspection' }
  | { kind: 'machine'; record?: Machine }
  | { kind: 'maintenance-log' }
  | { kind: 'complete-maintenance'; record: MaintenanceLog }
  | { kind: 'user'; record?: User }

type FormProps = {
  onClose: () => void
  onSaved: (message: string) => void
}

const ROLE_OPTIONS: RoleName[] = [
  'Admin',
  'Inventory Manager',
  'Production Manager',
  'Quality Inspector',
  'Maintenance Manager',
]

function ModalFrame({
  title,
  subtitle,
  error,
  submitting,
  submitLabel,
  onClose,
  onSubmit,
  children,
}: {
  title: string
  subtitle: string
  error: string
  submitting: boolean
  submitLabel: string
  onClose: () => void
  onSubmit: (event: FormEvent<HTMLFormElement>) => void
  children: React.ReactNode
}) {
  return (
    <div className="details-overlay" onClick={onClose}>
      <section className="details-dialog modal-form-dialog" onClick={(event) => event.stopPropagation()}>
        <div className="panel-header">
          <div>
            <h2>{title}</h2>
            <p>{subtitle}</p>
          </div>
          <button type="button" className="icon-button" onClick={onClose} aria-label="Close modal">
            ×
          </button>
        </div>
        {error && (
          <div className="module-error modal-error">
            <AlertTriangle size={16} />
            <span>{error}</span>
          </div>
        )}
        <form className="erp-form" onSubmit={onSubmit}>
          {children}
          <div className="erp-form-actions">
            <button type="button" className="secondary-action" onClick={onClose} disabled={submitting}>
              Cancel
            </button>
            <button type="submit" className="primary-action" disabled={submitting}>
              {submitting ? 'Saving...' : submitLabel}
            </button>
          </div>
        </form>
      </section>
    </div>
  )
}

function RawMaterialForm({ record, onClose, onSaved }: FormProps & { record?: RawMaterial }) {
  const isEdit = !!record
  const [sku, setSku] = useState(record?.sku || '')
  const [name, setName] = useState(record?.name || '')
  const [category, setCategory] = useState(record?.category || '')
  const [uom, setUom] = useState(record?.unit_of_measure || 'kg')
  const [reorderLevel, setReorderLevel] = useState(String(record?.reorder_level ?? '0'))
  const [unitCost, setUnitCost] = useState(String(record?.unit_cost ?? '0'))
  const [initialStock, setInitialStock] = useState('0')
  const [description, setDescription] = useState(record?.description || '')
  const [isActive, setIsActive] = useState(record?.is_active ?? true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      if (isEdit && record) {
        await inventoryService.updateRawMaterial(record.id, {
          name: name.trim(),
          category: category.trim() || null,
          unit_of_measure: uom.trim(),
          reorder_level: reorderLevel,
          unit_cost: unitCost,
          description: description.trim() || null,
          is_active: isActive,
        })
        onSaved(`Updated raw material ${record.sku}.`)
      } else {
        const created = await inventoryService.createRawMaterial({
          sku: sku.trim(),
          name: name.trim(),
          category: category.trim() || null,
          unit_of_measure: uom.trim(),
          reorder_level: reorderLevel,
          unit_cost: unitCost,
          initial_stock: initialStock,
          description: description.trim() || null,
          is_active: isActive,
        })
        onSaved(`Created raw material ${created.sku}.`)
      }
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <ModalFrame
      title={isEdit ? `Edit ${record?.sku}` : 'New raw material'}
      subtitle={isEdit ? 'Update raw material metadata and reorder thresholds' : 'Register a raw material SKU in inventory'}
      error={error}
      submitting={submitting}
      submitLabel={isEdit ? 'Save changes' : 'Create raw material'}
      onClose={onClose}
      onSubmit={handleSubmit}
    >
      <div className="erp-form-grid">
        {!isEdit && (
          <label className="erp-field">
            <span>SKU *</span>
            <input required minLength={2} maxLength={64} value={sku} onChange={(e) => setSku(e.target.value)} placeholder="RM-STEEL-01" />
          </label>
        )}
        <label className="erp-field">
          <span>Name *</span>
          <input required minLength={2} maxLength={150} value={name} onChange={(e) => setName(e.target.value)} placeholder="Cold Rolled Steel Sheet" />
        </label>
        <label className="erp-field">
          <span>Category</span>
          <input maxLength={80} value={category} onChange={(e) => setCategory(e.target.value)} placeholder="Metals" />
        </label>
        <label className="erp-field">
          <span>Unit of measure *</span>
          <input required minLength={1} maxLength={32} value={uom} onChange={(e) => setUom(e.target.value)} placeholder="kg" />
        </label>
        <label className="erp-field">
          <span>Reorder level</span>
          <input type="number" min="0" step="0.0001" value={reorderLevel} onChange={(e) => setReorderLevel(e.target.value)} />
        </label>
        <label className="erp-field">
          <span>Unit cost</span>
          <input type="number" min="0" step="0.0001" value={unitCost} onChange={(e) => setUnitCost(e.target.value)} />
        </label>
        {!isEdit && (
          <label className="erp-field">
            <span>Initial stock</span>
            <input type="number" min="0" step="0.0001" value={initialStock} onChange={(e) => setInitialStock(e.target.value)} />
          </label>
        )}
      </div>
      <label className="erp-field">
        <span>Description</span>
        <textarea rows={2} value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Optional specification notes" />
      </label>
      <label className="erp-checkbox">
        <input type="checkbox" checked={isActive} onChange={(e) => setIsActive(e.target.checked)} />
        <span>Active SKU</span>
      </label>
    </ModalFrame>
  )
}

function ProductForm({ record, onClose, onSaved }: FormProps & { record?: Product }) {
  const isEdit = !!record
  const [sku, setSku] = useState(record?.sku || '')
  const [name, setName] = useState(record?.name || '')
  const [category, setCategory] = useState(record?.category || '')
  const [uom, setUom] = useState(record?.unit_of_measure || 'pcs')
  const [minStock, setMinStock] = useState(String(record?.minimum_stock_level ?? '0'))
  const [standardCost, setStandardCost] = useState(String(record?.standard_cost ?? '0'))
  const [sellingPrice, setSellingPrice] = useState(String(record?.selling_price ?? '0'))
  const [initialStock, setInitialStock] = useState('0')
  const [description, setDescription] = useState(record?.description || '')
  const [isActive, setIsActive] = useState(record?.is_active ?? true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      if (isEdit && record) {
        await inventoryService.updateProduct(record.id, {
          name: name.trim(),
          category: category.trim() || null,
          unit_of_measure: uom.trim(),
          minimum_stock_level: minStock,
          standard_cost: standardCost,
          selling_price: sellingPrice,
          description: description.trim() || null,
          is_active: isActive,
        })
        onSaved(`Updated product ${record.sku}.`)
      } else {
        const created = await inventoryService.createProduct({
          sku: sku.trim(),
          name: name.trim(),
          category: category.trim() || null,
          unit_of_measure: uom.trim(),
          minimum_stock_level: minStock,
          standard_cost: standardCost,
          selling_price: sellingPrice,
          initial_stock: initialStock,
          description: description.trim() || null,
          is_active: isActive,
        })
        onSaved(`Created product ${created.sku}.`)
      }
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <ModalFrame
      title={isEdit ? `Edit ${record?.sku}` : 'New finished product'}
      subtitle={isEdit ? 'Update finished good pricing and thresholds' : 'Register a finished product SKU'}
      error={error}
      submitting={submitting}
      submitLabel={isEdit ? 'Save changes' : 'Create product'}
      onClose={onClose}
      onSubmit={handleSubmit}
    >
      <div className="erp-form-grid">
        {!isEdit && (
          <label className="erp-field">
            <span>SKU *</span>
            <input required minLength={2} maxLength={64} value={sku} onChange={(e) => setSku(e.target.value)} placeholder="FG-PUMP-100" />
          </label>
        )}
        <label className="erp-field">
          <span>Name *</span>
          <input required minLength={2} maxLength={150} value={name} onChange={(e) => setName(e.target.value)} placeholder="Hydraulic Pump Assembly" />
        </label>
        <label className="erp-field">
          <span>Category</span>
          <input maxLength={80} value={category} onChange={(e) => setCategory(e.target.value)} placeholder="Assemblies" />
        </label>
        <label className="erp-field">
          <span>Unit of measure *</span>
          <input required minLength={1} maxLength={32} value={uom} onChange={(e) => setUom(e.target.value)} placeholder="pcs" />
        </label>
        <label className="erp-field">
          <span>Minimum stock level</span>
          <input type="number" min="0" step="0.0001" value={minStock} onChange={(e) => setMinStock(e.target.value)} />
        </label>
        <label className="erp-field">
          <span>Standard cost</span>
          <input type="number" min="0" step="0.0001" value={standardCost} onChange={(e) => setStandardCost(e.target.value)} />
        </label>
        <label className="erp-field">
          <span>Selling price</span>
          <input type="number" min="0" step="0.0001" value={sellingPrice} onChange={(e) => setSellingPrice(e.target.value)} />
        </label>
        {!isEdit && (
          <label className="erp-field">
            <span>Initial stock</span>
            <input type="number" min="0" step="0.0001" value={initialStock} onChange={(e) => setInitialStock(e.target.value)} />
          </label>
        )}
      </div>
      <label className="erp-field">
        <span>Description</span>
        <textarea rows={2} value={description} onChange={(e) => setDescription(e.target.value)} placeholder="Optional specification notes" />
      </label>
      <label className="erp-checkbox">
        <input type="checkbox" checked={isActive} onChange={(e) => setIsActive(e.target.checked)} />
        <span>Active product</span>
      </label>
    </ModalFrame>
  )
}

function StockAdjustForm({
  itemType,
  record,
  onClose,
  onSaved,
}: FormProps & { itemType: 'RAW_MATERIAL' | 'FINISHED_PRODUCT'; record: RawMaterial | Product }) {
  const [direction, setDirection] = useState<AdjustmentDirection>('IN')
  const [quantity, setQuantity] = useState('')
  const [notes, setNotes] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      const payload = { direction, quantity, notes: notes.trim() }
      if (itemType === 'RAW_MATERIAL') {
        await inventoryService.adjustRawMaterial(record.id, payload)
      } else {
        await inventoryService.adjustProduct(record.id, payload)
      }
      onSaved(`Adjusted stock for ${record.sku} (${direction} ${quantity}).`)
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <ModalFrame
      title={`Adjust stock: ${record.sku}`}
      subtitle={`${record.name} · Current stock: ${record.current_stock} ${record.unit_of_measure}`}
      error={error}
      submitting={submitting}
      submitLabel="Apply adjustment"
      onClose={onClose}
      onSubmit={handleSubmit}
    >
      <div className="erp-form-grid">
        <label className="erp-field">
          <span>Direction *</span>
          <select value={direction} onChange={(e) => setDirection(e.target.value as AdjustmentDirection)}>
            <option value="IN">Stock IN (+)</option>
            <option value="OUT">Stock OUT (-)</option>
          </select>
        </label>
        <label className="erp-field">
          <span>Quantity ({record.unit_of_measure}) *</span>
          <input type="number" required min="0.0001" step="0.0001" value={quantity} onChange={(e) => setQuantity(e.target.value)} placeholder="10" />
        </label>
      </div>
      <label className="erp-field">
        <span>Reason / Audit notes *</span>
        <textarea required minLength={3} maxLength={500} rows={3} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Cycle count reconciliation" />
      </label>
    </ModalFrame>
  )
}

function SupplierForm({ record, onClose, onSaved }: FormProps & { record?: Supplier }) {
  const isEdit = !!record
  const [code, setCode] = useState(record?.code || '')
  const [name, setName] = useState(record?.name || '')
  const [contactPerson, setContactPerson] = useState(record?.contact_person || '')
  const [email, setEmail] = useState(record?.email || '')
  const [phone, setPhone] = useState(record?.phone || '')
  const [paymentTerms, setPaymentTerms] = useState(record?.payment_terms || '')
  const [leadTimeDays, setLeadTimeDays] = useState(String(record?.lead_time_days ?? 0))
  const [address, setAddress] = useState(record?.address || '')
  const [isActive, setIsActive] = useState(record?.is_active ?? true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      if (isEdit && record) {
        await procurementService.updateSupplier(record.id, {
          name: name.trim(),
          contact_person: contactPerson.trim() || null,
          email: email.trim() || null,
          phone: phone.trim() || null,
          payment_terms: paymentTerms.trim() || null,
          lead_time_days: Number(leadTimeDays) || 0,
          address: address.trim() || null,
          is_active: isActive,
        })
        onSaved(`Updated supplier ${record.code}.`)
      } else {
        const created = await procurementService.createSupplier({
          code: code.trim(),
          name: name.trim(),
          contact_person: contactPerson.trim() || null,
          email: email.trim() || null,
          phone: phone.trim() || null,
          payment_terms: paymentTerms.trim() || null,
          lead_time_days: Number(leadTimeDays) || 0,
          address: address.trim() || null,
          is_active: isActive,
        })
        onSaved(`Created supplier ${created.code}.`)
      }
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <ModalFrame
      title={isEdit ? `Edit supplier ${record?.code}` : 'New supplier'}
      subtitle={isEdit ? 'Update supplier contact and lead-time details' : 'Register a raw material supplier'}
      error={error}
      submitting={submitting}
      submitLabel={isEdit ? 'Save changes' : 'Create supplier'}
      onClose={onClose}
      onSubmit={handleSubmit}
    >
      <div className="erp-form-grid">
        {!isEdit && (
          <label className="erp-field">
            <span>Supplier code *</span>
            <input required minLength={2} maxLength={64} value={code} onChange={(e) => setCode(e.target.value)} placeholder="SUP-001" />
          </label>
        )}
        <label className="erp-field">
          <span>Company name *</span>
          <input required minLength={2} maxLength={150} value={name} onChange={(e) => setName(e.target.value)} placeholder="Apex Metals Corp" />
        </label>
        <label className="erp-field">
          <span>Contact person</span>
          <input maxLength={120} value={contactPerson} onChange={(e) => setContactPerson(e.target.value)} placeholder="Jordan Lee" />
        </label>
        <label className="erp-field">
          <span>Email</span>
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="orders@apexmetals.com" />
        </label>
        <label className="erp-field">
          <span>Phone</span>
          <input maxLength={40} value={phone} onChange={(e) => setPhone(e.target.value)} placeholder="+1 555 0140" />
        </label>
        <label className="erp-field">
          <span>Payment terms</span>
          <input maxLength={100} value={paymentTerms} onChange={(e) => setPaymentTerms(e.target.value)} placeholder="Net 30" />
        </label>
        <label className="erp-field">
          <span>Lead time (days)</span>
          <input type="number" min="0" value={leadTimeDays} onChange={(e) => setLeadTimeDays(e.target.value)} />
        </label>
      </div>
      <label className="erp-field">
        <span>Address</span>
        <textarea rows={2} value={address} onChange={(e) => setAddress(e.target.value)} placeholder="Industrial Park Rd" />
      </label>
      <label className="erp-checkbox">
        <input type="checkbox" checked={isActive} onChange={(e) => setIsActive(e.target.checked)} />
        <span>Active supplier</span>
      </label>
    </ModalFrame>
  )
}

function PurchaseOrderForm({ record, onClose, onSaved }: FormProps & { record?: PurchaseOrder }) {
  const isEdit = !!record
  const [suppliers, setSuppliers] = useState<Supplier[]>([])
  const [materials, setMaterials] = useState<RawMaterial[]>([])
  const [supplierId, setSupplierId] = useState(record ? String(record.supplier_id) : '')
  const [poNumber, setPoNumber] = useState(record?.po_number || '')
  const [orderDate, setOrderDate] = useState(record?.order_date || '')
  const [expectedDate, setExpectedDate] = useState(record?.expected_delivery_date || '')
  const [notes, setNotes] = useState(record?.notes || '')
  const [lines, setLines] = useState<Array<{ raw_material_id: string; quantity_ordered: string; unit_price: string }>>(
    record?.items?.length
      ? record.items.map((item) => ({
          raw_material_id: String(item.raw_material_id),
          quantity_ordered: String(item.quantity_ordered),
          unit_price: String(item.unit_price),
        }))
      : [{ raw_material_id: '', quantity_ordered: '10', unit_price: '' }],
  )
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([
      procurementService.listSuppliers({ page: 1, page_size: 100, is_active: true }),
      inventoryService.listRawMaterials({ page: 1, page_size: 100 }),
    ])
      .then(([supPage, matPage]) => {
        setSuppliers(supPage.items)
        setMaterials(matPage.items)
        if (!isEdit && supPage.items.length && !supplierId) {
          setSupplierId(String(supPage.items[0].id))
        }
        if (!isEdit && matPage.items.length) {
          setLines((prev) => prev.map((line) => (line.raw_material_id ? line : { ...line, raw_material_id: String(matPage.items[0].id) })))
        }
      })
      .catch((cause) => setError(errorMessage(cause)))
  }, [isEdit])

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      const items = lines.map((line) => ({
        raw_material_id: Number(line.raw_material_id),
        quantity_ordered: line.quantity_ordered,
        ...(line.unit_price.trim() !== '' ? { unit_price: line.unit_price } : {}),
      }))
      if (isEdit && record) {
        await procurementService.updatePurchaseOrder(record.id, {
          expected_delivery_date: expectedDate || null,
          notes: notes.trim() || null,
          items,
        })
        onSaved(`Updated purchase order ${record.po_number}.`)
      } else {
        const created = await procurementService.createPurchaseOrder({
          ...(poNumber.trim() ? { po_number: poNumber.trim() } : {}),
          supplier_id: Number(supplierId),
          ...(orderDate ? { order_date: orderDate } : {}),
          expected_delivery_date: expectedDate || null,
          notes: notes.trim() || null,
          items,
        })
        onSaved(`Created purchase order ${created.po_number}.`)
      }
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <ModalFrame
      title={isEdit ? `Edit ${record?.po_number}` : 'New purchase order'}
      subtitle={isEdit ? 'Modify DRAFT purchase order quantities or dates' : 'Create a DRAFT purchase order for raw materials'}
      error={error}
      submitting={submitting}
      submitLabel={isEdit ? 'Save PO' : 'Create PO'}
      onClose={onClose}
      onSubmit={handleSubmit}
    >
      <div className="erp-form-grid">
        {!isEdit && (
          <>
            <label className="erp-field">
              <span>Supplier *</span>
              <select required value={supplierId} onChange={(e) => setSupplierId(e.target.value)}>
                <option value="">Select supplier...</option>
                {suppliers.map((s) => (
                  <option key={s.id} value={s.id}>{s.name} ({s.code})</option>
                ))}
              </select>
            </label>
            <label className="erp-field">
              <span>PO number (optional)</span>
              <input value={poNumber} onChange={(e) => setPoNumber(e.target.value)} placeholder="Auto-generated if blank" />
            </label>
            <label className="erp-field">
              <span>Order date</span>
              <input type="date" value={orderDate} onChange={(e) => setOrderDate(e.target.value)} />
            </label>
          </>
        )}
        <label className="erp-field">
          <span>Expected delivery</span>
          <input type="date" value={expectedDate} onChange={(e) => setExpectedDate(e.target.value)} />
        </label>
      </div>
      <div className="erp-line-section">
        <div className="erp-line-head">
          <span>Line items *</span>
          <button
            type="button"
            className="row-action"
            onClick={() => setLines([...lines, { raw_material_id: materials[0] ? String(materials[0].id) : '', quantity_ordered: '10', unit_price: '' }])}
          >
            <Plus size={14} /> Add line
          </button>
        </div>
        {lines.map((line, index) => (
          <div className="erp-line-row" key={index}>
            <select
              required
              value={line.raw_material_id}
              onChange={(e) => setLines(lines.map((row, idx) => (idx === index ? { ...row, raw_material_id: e.target.value } : row)))}
            >
              <option value="">Raw material...</option>
              {materials.map((m) => (
                <option key={m.id} value={m.id}>{m.name} ({m.sku})</option>
              ))}
            </select>
            <input
              type="number"
              required
              min="0.0001"
              step="0.0001"
              placeholder="Qty"
              value={line.quantity_ordered}
              onChange={(e) => setLines(lines.map((row, idx) => (idx === index ? { ...row, quantity_ordered: e.target.value } : row)))}
            />
            <input
              type="number"
              min="0"
              step="0.0001"
              placeholder="Unit price (opt)"
              value={line.unit_price}
              onChange={(e) => setLines(lines.map((row, idx) => (idx === index ? { ...row, unit_price: e.target.value } : row)))}
            />
            {lines.length > 1 && (
              <button type="button" className="icon-button" onClick={() => setLines(lines.filter((_, idx) => idx !== index))} aria-label="Remove line">
                <Trash2 size={14} />
              </button>
            )}
          </div>
        ))}
      </div>
      <label className="erp-field">
        <span>Notes</span>
        <textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Optional delivery instructions" />
      </label>
    </ModalFrame>
  )
}

function GoodsReceiptForm({ onClose, onSaved }: FormProps) {
  const [openPOs, setOpenPOs] = useState<PurchaseOrder[]>([])
  const [poId, setPoId] = useState('')
  const [receiptNumber, setReceiptNumber] = useState('')
  const [notes, setNotes] = useState('')
  const [quantities, setQuantities] = useState<Record<number, string>>({})
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    procurementService
      .listPurchaseOrders({ page: 1, page_size: 100 })
      .then((page) => {
        const eligible = page.items.filter((po) => po.status === 'APPROVED' || po.status === 'PARTIALLY_RECEIVED')
        setOpenPOs(eligible)
        if (eligible.length) {
          const first = eligible[0]
          setPoId(String(first.id))
          const initial: Record<number, string> = {}
          for (const item of first.items || []) {
            if (Number(item.quantity_remaining) > 0) initial[item.id] = String(item.quantity_remaining)
          }
          setQuantities(initial)
        }
      })
      .catch((cause) => setError(errorMessage(cause)))
  }, [])

  const selectedPO = openPOs.find((po) => String(po.id) === poId)

  const selectPO = (nextId: string) => {
    setPoId(nextId)
    const found = openPOs.find((po) => String(po.id) === nextId)
    const nextQty: Record<number, string> = {}
    for (const item of found?.items || []) {
      if (Number(item.quantity_remaining) > 0) nextQty[item.id] = String(item.quantity_remaining)
    }
    setQuantities(nextQty)
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (!selectedPO) {
      setError('Select an approved purchase order to receive goods against.')
      return
    }
    const items = (selectedPO.items || [])
      .filter((item) => Number(quantities[item.id] || 0) > 0)
      .map((item) => ({
        purchase_order_item_id: item.id,
        quantity_received: quantities[item.id],
      }))
    if (!items.length) {
      setError('Enter a positive received quantity for at least one line item.')
      return
    }
    setSubmitting(true)
    setError('')
    try {
      const created = await procurementService.createGoodsReceipt({
        ...(receiptNumber.trim() ? { receipt_number: receiptNumber.trim() } : {}),
        purchase_order_id: selectedPO.id,
        notes: notes.trim() || null,
        items,
      })
      onSaved(`Recorded goods receipt ${created.receipt_number}.`)
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <ModalFrame
      title="New goods receipt (GRN)"
      subtitle="Receive raw materials against an APPROVED or PARTIALLY RECEIVED purchase order"
      error={error}
      submitting={submitting}
      submitLabel="Record receipt"
      onClose={onClose}
      onSubmit={handleSubmit}
    >
      <div className="erp-form-grid">
        <label className="erp-field">
          <span>Purchase order *</span>
          <select required value={poId} onChange={(e) => selectPO(e.target.value)}>
            <option value="">{openPOs.length ? 'Select PO...' : 'No approved POs available'}</option>
            {openPOs.map((po) => (
              <option key={po.id} value={po.id}>{po.po_number} · {po.supplier_name} ({po.status})</option>
            ))}
          </select>
        </label>
        <label className="erp-field">
          <span>GRN number (optional)</span>
          <input value={receiptNumber} onChange={(e) => setReceiptNumber(e.target.value)} placeholder="Auto-generated if blank" />
        </label>
      </div>
      {selectedPO && (
        <div className="erp-line-section">
          <div className="erp-line-head"><span>Items to receive</span></div>
          {(selectedPO.items || []).filter((item) => Number(item.quantity_remaining) > 0).map((item) => (
            <div className="erp-line-row erp-grn-row" key={item.id}>
              <span><b>{item.raw_material_name}</b> <small>({item.raw_material_sku} · Rem: {item.quantity_remaining} {item.unit_of_measure})</small></span>
              <input
                type="number"
                min="0"
                max={String(item.quantity_remaining)}
                step="0.0001"
                value={quantities[item.id] ?? ''}
                onChange={(e) => setQuantities({ ...quantities, [item.id]: e.target.value })}
              />
            </div>
          ))}
        </div>
      )}
      <label className="erp-field">
        <span>Notes</span>
        <textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Carrier / inspection notes" />
      </label>
    </ModalFrame>
  )
}

function BOMForm({ record, onClose, onSaved }: FormProps & { record?: BOM }) {
  const isEdit = !!record
  const [products, setProducts] = useState<Product[]>([])
  const [materials, setMaterials] = useState<RawMaterial[]>([])
  const [productId, setProductId] = useState(record ? String(record.product_id) : '')
  const [version, setVersion] = useState(record?.version || '1.0')
  const [name, setName] = useState(record?.name || '')
  const [notes, setNotes] = useState(record?.notes || '')
  const [isActive, setIsActive] = useState(record?.is_active ?? true)
  const [lines, setLines] = useState<Array<{ raw_material_id: string; quantity_per_unit: string }>>(
    record?.items?.length
      ? record.items.map((item) => ({
          raw_material_id: String(item.raw_material_id),
          quantity_per_unit: String(item.quantity_per_unit),
        }))
      : [{ raw_material_id: '', quantity_per_unit: '1' }],
  )
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([
      inventoryService.listProducts({ page: 1, page_size: 100 }),
      inventoryService.listRawMaterials({ page: 1, page_size: 100 }),
    ])
      .then(([prodPage, matPage]) => {
        setProducts(prodPage.items)
        setMaterials(matPage.items)
        if (!isEdit && prodPage.items.length && !productId) setProductId(String(prodPage.items[0].id))
        if (!isEdit && matPage.items.length) {
          setLines((prev) => prev.map((line) => (line.raw_material_id ? line : { ...line, raw_material_id: String(matPage.items[0].id) })))
        }
      })
      .catch((cause) => setError(errorMessage(cause)))
  }, [isEdit])

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      const items = lines.map((line) => ({
        raw_material_id: Number(line.raw_material_id),
        quantity_per_unit: line.quantity_per_unit,
      }))
      if (isEdit && record) {
        await productionService.updateBOM(record.id, {
          name: name.trim(),
          is_active: isActive,
          notes: notes.trim() || null,
          items,
        })
        onSaved(`Updated BOM ${record.name} (v${record.version}).`)
      } else {
        const created = await productionService.createBOM({
          product_id: Number(productId),
          version: version.trim() || '1.0',
          name: name.trim(),
          is_active: isActive,
          notes: notes.trim() || null,
          items,
        })
        onSaved(`Created BOM ${created.name} (v${created.version}).`)
      }
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <ModalFrame
      title={isEdit ? `Edit BOM: ${record?.name}` : 'New bill of materials'}
      subtitle="Define raw material quantities required per finished unit"
      error={error}
      submitting={submitting}
      submitLabel={isEdit ? 'Save BOM' : 'Create BOM'}
      onClose={onClose}
      onSubmit={handleSubmit}
    >
      <div className="erp-form-grid">
        {!isEdit && (
          <>
            <label className="erp-field">
              <span>Finished product *</span>
              <select required value={productId} onChange={(e) => setProductId(e.target.value)}>
                <option value="">Select product...</option>
                {products.map((p) => (
                  <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>
                ))}
              </select>
            </label>
            <label className="erp-field">
              <span>Version *</span>
              <input required minLength={1} maxLength={32} value={version} onChange={(e) => setVersion(e.target.value)} placeholder="1.0" />
            </label>
          </>
        )}
        <label className="erp-field">
          <span>BOM name *</span>
          <input required minLength={2} maxLength={150} value={name} onChange={(e) => setName(e.target.value)} placeholder="Standard Pump Recipe" />
        </label>
      </div>
      <div className="erp-line-section">
        <div className="erp-line-head">
          <span>Component materials *</span>
          <button
            type="button"
            className="row-action"
            onClick={() => setLines([...lines, { raw_material_id: materials[0] ? String(materials[0].id) : '', quantity_per_unit: '1' }])}
          >
            <Plus size={14} /> Add component
          </button>
        </div>
        {lines.map((line, index) => (
          <div className="erp-line-row" key={index}>
            <select
              required
              value={line.raw_material_id}
              onChange={(e) => setLines(lines.map((row, idx) => (idx === index ? { ...row, raw_material_id: e.target.value } : row)))}
            >
              <option value="">Raw material...</option>
              {materials.map((m) => (
                <option key={m.id} value={m.id}>{m.name} ({m.sku})</option>
              ))}
            </select>
            <input
              type="number"
              required
              min="0.0001"
              step="0.0001"
              placeholder="Qty / unit"
              value={line.quantity_per_unit}
              onChange={(e) => setLines(lines.map((row, idx) => (idx === index ? { ...row, quantity_per_unit: e.target.value } : row)))}
            />
            {lines.length > 1 && (
              <button type="button" className="icon-button" onClick={() => setLines(lines.filter((_, idx) => idx !== index))} aria-label="Remove component">
                <Trash2 size={14} />
              </button>
            )}
          </div>
        ))}
      </div>
      <label className="erp-field">
        <span>Notes</span>
        <textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} />
      </label>
      <label className="erp-checkbox">
        <input type="checkbox" checked={isActive} onChange={(e) => setIsActive(e.target.checked)} />
        <span>Active BOM</span>
      </label>
    </ModalFrame>
  )
}

function ProductionOrderForm({ onClose, onSaved }: FormProps) {
  const [products, setProducts] = useState<Product[]>([])
  const [boms, setBoms] = useState<BOM[]>([])
  const [productId, setProductId] = useState('')
  const [bomId, setBomId] = useState('')
  const [quantityPlanned, setQuantityPlanned] = useState('10')
  const [orderNumber, setOrderNumber] = useState('')
  const [startDate, setStartDate] = useState('')
  const [endDate, setEndDate] = useState('')
  const [notes, setNotes] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([
      inventoryService.listProducts({ page: 1, page_size: 100 }),
      productionService.listBOMs({ page: 1, page_size: 100, is_active: true }),
    ])
      .then(([prodPage, bomPage]) => {
        setProducts(prodPage.items)
        setBoms(bomPage.items)
        if (prodPage.items.length) {
          const firstProd = prodPage.items[0].id
          setProductId(String(firstProd))
          const matchBom = bomPage.items.find((b) => b.product_id === firstProd)
          if (matchBom) setBomId(String(matchBom.id))
        }
      })
      .catch((cause) => setError(errorMessage(cause)))
  }, [])

  const productBoms = boms.filter((b) => String(b.product_id) === productId)

  const onProductChange = (nextProdId: string) => {
    setProductId(nextProdId)
    const match = boms.find((b) => String(b.product_id) === nextProdId)
    setBomId(match ? String(match.id) : '')
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      const created = await productionService.createOrder({
        ...(orderNumber.trim() ? { order_number: orderNumber.trim() } : {}),
        product_id: Number(productId),
        bom_id: Number(bomId),
        quantity_planned: quantityPlanned,
        planned_start_date: startDate || null,
        planned_end_date: endDate || null,
        notes: notes.trim() || null,
      })
      onSaved(`Created production order ${created.order_number}.`)
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <ModalFrame
      title="New production order"
      subtitle="Schedule a manufacturing run in PLANNED status"
      error={error}
      submitting={submitting}
      submitLabel="Create work order"
      onClose={onClose}
      onSubmit={handleSubmit}
    >
      <div className="erp-form-grid">
        <label className="erp-field">
          <span>Product *</span>
          <select required value={productId} onChange={(e) => onProductChange(e.target.value)}>
            <option value="">Select product...</option>
            {products.map((p) => (
              <option key={p.id} value={p.id}>{p.name} ({p.sku})</option>
            ))}
          </select>
        </label>
        <label className="erp-field">
          <span>Active BOM *</span>
          <select required value={bomId} onChange={(e) => setBomId(e.target.value)}>
            <option value="">{productBoms.length ? 'Select BOM...' : 'No active BOM for product'}</option>
            {productBoms.map((b) => (
              <option key={b.id} value={b.id}>{b.name} (v{b.version})</option>
            ))}
          </select>
        </label>
        <label className="erp-field">
          <span>Quantity planned *</span>
          <input type="number" required min="0.0001" step="0.0001" value={quantityPlanned} onChange={(e) => setQuantityPlanned(e.target.value)} />
        </label>
        <label className="erp-field">
          <span>Order number (optional)</span>
          <input value={orderNumber} onChange={(e) => setOrderNumber(e.target.value)} placeholder="Auto-generated if blank" />
        </label>
        <label className="erp-field">
          <span>Planned start date</span>
          <input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
        </label>
        <label className="erp-field">
          <span>Planned end date</span>
          <input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
        </label>
      </div>
      <label className="erp-field">
        <span>Notes</span>
        <textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} />
      </label>
    </ModalFrame>
  )
}

function ConsumeMaterialsForm({ record, onClose, onSaved }: FormProps & { record: ProductionOrder }) {
  const [notes, setNotes] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      await productionService.consumeMaterials(record.id, { notes: notes.trim() || null })
      onSaved(`Consumed BOM materials for ${record.order_number}.`)
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <ModalFrame
      title={`Consume materials: ${record.order_number}`}
      subtitle={`Deduct full BOM requirements for ${record.quantity_planned} planned units of ${record.product_name}`}
      error={error}
      submitting={submitting}
      submitLabel="Consume BOM materials"
      onClose={onClose}
      onSubmit={handleSubmit}
    >
      <label className="erp-field">
        <span>Consumption notes</span>
        <textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Issued to production floor" />
      </label>
    </ModalFrame>
  )
}

function CompleteProductionForm({ record, onClose, onSaved }: FormProps & { record: ProductionOrder }) {
  const [quantityProduced, setQuantityProduced] = useState(String(record.quantity_planned))
  const [notes, setNotes] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      await productionService.completeOrder(record.id, {
        quantity_produced: quantityProduced,
        notes: notes.trim() || null,
      })
      onSaved(`Completed production order ${record.order_number}.`)
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <ModalFrame
      title={`Complete order: ${record.order_number}`}
      subtitle={`${record.product_name} · Planned: ${record.quantity_planned}`}
      error={error}
      submitting={submitting}
      submitLabel="Mark completed"
      onClose={onClose}
      onSubmit={handleSubmit}
    >
      <label className="erp-field">
        <span>Quantity produced *</span>
        <input type="number" required min="0.0001" step="0.0001" value={quantityProduced} onChange={(e) => setQuantityProduced(e.target.value)} />
      </label>
      <label className="erp-field">
        <span>Completion notes</span>
        <textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} placeholder="Ready for QC inspection" />
      </label>
    </ModalFrame>
  )
}

function QualityInspectionForm({ onClose, onSaved }: FormProps) {
  const [orders, setOrders] = useState<ProductionOrder[]>([])
  const [orderId, setOrderId] = useState('')
  const [inspectionNumber, setInspectionNumber] = useState('')
  const [inspected, setInspected] = useState('')
  const [passed, setPassed] = useState('')
  const [failed, setFailed] = useState('0')
  const [scrapped, setScrapped] = useState('0')
  const [defectNotes, setDefectNotes] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    productionService
      .listOrders({ page: 1, page_size: 100, status: 'COMPLETED' })
      .then((page) => {
        const pending = page.items.filter((o) => Number(o.quantity_pending_qc) > 0)
        setOrders(pending)
        if (pending.length) {
          setOrderId(String(pending[0].id))
          setInspected(String(pending[0].quantity_pending_qc))
          setPassed(String(pending[0].quantity_pending_qc))
        }
      })
      .catch((cause) => setError(errorMessage(cause)))
  }, [])

  const onOrderChange = (nextId: string) => {
    setOrderId(nextId)
    const found = orders.find((o) => String(o.id) === nextId)
    if (found) {
      setInspected(String(found.quantity_pending_qc))
      setPassed(String(found.quantity_pending_qc))
      setFailed('0')
      setScrapped('0')
    }
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    if (Number(passed || 0) + Number(failed || 0) + Number(scrapped || 0) !== Number(inspected || 0)) {
      setError('Passed + Failed + Scrapped must equal Quantity Inspected.')
      return
    }
    setSubmitting(true)
    setError('')
    try {
      const created = await qualityService.createInspection({
        ...(inspectionNumber.trim() ? { inspection_number: inspectionNumber.trim() } : {}),
        production_order_id: Number(orderId),
        quantity_inspected: inspected,
        quantity_passed: passed,
        quantity_failed: failed || '0',
        quantity_scrapped: scrapped || '0',
        defect_notes: defectNotes.trim() || null,
      })
      onSaved(`Recorded inspection ${created.inspection_number} (${created.result}).`)
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <ModalFrame
      title="New quality inspection"
      subtitle="Inspect completed production output and release passed units into stock"
      error={error}
      submitting={submitting}
      submitLabel="Submit inspection"
      onClose={onClose}
      onSubmit={handleSubmit}
    >
      <div className="erp-form-grid">
        <label className="erp-field">
          <span>Completed order *</span>
          <select required value={orderId} onChange={(e) => onOrderChange(e.target.value)}>
            <option value="">{orders.length ? 'Select production order...' : 'No orders pending QC'}</option>
            {orders.map((o) => (
              <option key={o.id} value={o.id}>{o.order_number} · {o.product_name} (Pending: {o.quantity_pending_qc})</option>
            ))}
          </select>
        </label>
        <label className="erp-field">
          <span>Inspection # (optional)</span>
          <input value={inspectionNumber} onChange={(e) => setInspectionNumber(e.target.value)} placeholder="Auto-generated if blank" />
        </label>
        <label className="erp-field">
          <span>Quantity inspected *</span>
          <input type="number" required min="0.0001" step="0.0001" value={inspected} onChange={(e) => setInspected(e.target.value)} />
        </label>
        <label className="erp-field">
          <span>Quantity passed *</span>
          <input type="number" required min="0" step="0.0001" value={passed} onChange={(e) => setPassed(e.target.value)} />
        </label>
        <label className="erp-field">
          <span>Quantity failed</span>
          <input type="number" min="0" step="0.0001" value={failed} onChange={(e) => setFailed(e.target.value)} />
        </label>
        <label className="erp-field">
          <span>Quantity scrapped</span>
          <input type="number" min="0" step="0.0001" value={scrapped} onChange={(e) => setScrapped(e.target.value)} />
        </label>
      </div>
      <label className="erp-field">
        <span>Defect / inspection notes</span>
        <textarea rows={2} value={defectNotes} onChange={(e) => setDefectNotes(e.target.value)} />
      </label>
    </ModalFrame>
  )
}

function MachineForm({ record, onClose, onSaved }: FormProps & { record?: Machine }) {
  const isEdit = !!record
  const [machineCode, setMachineCode] = useState(record?.machine_code || '')
  const [name, setName] = useState(record?.name || '')
  const [machineType, setMachineType] = useState(record?.machine_type || '')
  const [location, setLocation] = useState(record?.location || '')
  const [manufacturer, setManufacturer] = useState(record?.manufacturer || '')
  const [modelNumber, setModelNumber] = useState(record?.model_number || '')
  const [serialNumber, setSerialNumber] = useState(record?.serial_number || '')
  const [status, setStatus] = useState<MachineStatus>(record?.status || 'OPERATIONAL')
  const [nextMaintenanceDate, setNextMaintenanceDate] = useState(record?.next_maintenance_date || '')
  const [notes, setNotes] = useState(record?.notes || '')
  const [isActive, setIsActive] = useState(record?.is_active ?? true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      if (isEdit && record) {
        await maintenanceService.updateMachine(record.id, {
          name: name.trim(),
          machine_type: machineType.trim(),
          location: location.trim() || null,
          manufacturer: manufacturer.trim() || null,
          model_number: modelNumber.trim() || null,
          status,
          next_maintenance_date: nextMaintenanceDate || null,
          is_active: isActive,
          notes: notes.trim() || null,
        })
        onSaved(`Updated machine ${record.machine_code}.`)
      } else {
        const created = await maintenanceService.createMachine({
          machine_code: machineCode.trim(),
          name: name.trim(),
          machine_type: machineType.trim(),
          location: location.trim() || null,
          manufacturer: manufacturer.trim() || null,
          model_number: modelNumber.trim() || null,
          serial_number: serialNumber.trim() || null,
          status,
          next_maintenance_date: nextMaintenanceDate || null,
          is_active: isActive,
          notes: notes.trim() || null,
        })
        onSaved(`Registered machine ${created.machine_code}.`)
      }
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <ModalFrame
      title={isEdit ? `Edit machine ${record?.machine_code}` : 'New machine'}
      subtitle="Register or update factory equipment"
      error={error}
      submitting={submitting}
      submitLabel={isEdit ? 'Save machine' : 'Register machine'}
      onClose={onClose}
      onSubmit={handleSubmit}
    >
      <div className="erp-form-grid">
        {!isEdit && (
          <label className="erp-field">
            <span>Machine code *</span>
            <input required minLength={2} maxLength={64} value={machineCode} onChange={(e) => setMachineCode(e.target.value)} placeholder="MCH-CNC-01" />
          </label>
        )}
        <label className="erp-field">
          <span>Name *</span>
          <input required minLength={2} maxLength={150} value={name} onChange={(e) => setName(e.target.value)} placeholder="5-Axis CNC Mill" />
        </label>
        <label className="erp-field">
          <span>Machine type *</span>
          <input required minLength={2} maxLength={80} value={machineType} onChange={(e) => setMachineType(e.target.value)} placeholder="CNC" />
        </label>
        <label className="erp-field">
          <span>Status</span>
          <select value={status} onChange={(e) => setStatus(e.target.value as MachineStatus)}>
            <option value="OPERATIONAL">OPERATIONAL</option>
            <option value="UNDER_MAINTENANCE">UNDER_MAINTENANCE</option>
            <option value="OUT_OF_SERVICE">OUT_OF_SERVICE</option>
          </select>
        </label>
        <label className="erp-field">
          <span>Location</span>
          <input maxLength={120} value={location} onChange={(e) => setLocation(e.target.value)} placeholder="Bay A" />
        </label>
        <label className="erp-field">
          <span>Manufacturer</span>
          <input maxLength={120} value={manufacturer} onChange={(e) => setManufacturer(e.target.value)} />
        </label>
        <label className="erp-field">
          <span>Model number</span>
          <input maxLength={80} value={modelNumber} onChange={(e) => setModelNumber(e.target.value)} />
        </label>
        {!isEdit && (
          <label className="erp-field">
            <span>Serial number</span>
            <input maxLength={80} value={serialNumber} onChange={(e) => setSerialNumber(e.target.value)} />
          </label>
        )}
        <label className="erp-field">
          <span>Next maintenance</span>
          <input type="date" value={nextMaintenanceDate} onChange={(e) => setNextMaintenanceDate(e.target.value)} />
        </label>
      </div>
      <label className="erp-field">
        <span>Notes</span>
        <textarea rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} />
      </label>
      <label className="erp-checkbox">
        <input type="checkbox" checked={isActive} onChange={(e) => setIsActive(e.target.checked)} />
        <span>Active machine</span>
      </label>
    </ModalFrame>
  )
}

function MaintenanceLogForm({ onClose, onSaved }: FormProps) {
  const [machines, setMachines] = useState<Machine[]>([])
  const [machineId, setMachineId] = useState('')
  const [logNumber, setLogNumber] = useState('')
  const [maintenanceType, setMaintenanceType] = useState<MaintenanceType>('PREVENTIVE')
  const [priority, setPriority] = useState<MaintenancePriority>('MEDIUM')
  const [title, setTitle] = useState('')
  const [scheduledDate, setScheduledDate] = useState('')
  const [description, setDescription] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    maintenanceService
      .listMachines({ page: 1, page_size: 100 })
      .then((page) => {
        setMachines(page.items)
        if (page.items.length) setMachineId(String(page.items[0].id))
      })
      .catch((cause) => setError(errorMessage(cause)))
  }, [])

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      const created = await maintenanceService.createLog({
        ...(logNumber.trim() ? { log_number: logNumber.trim() } : {}),
        machine_id: Number(machineId),
        maintenance_type: maintenanceType,
        priority,
        title: title.trim(),
        description: description.trim() || null,
        scheduled_date: scheduledDate || null,
      })
      onSaved(`Created maintenance log ${created.log_number}.`)
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <ModalFrame
      title="New maintenance log"
      subtitle="Schedule preventive maintenance or report a breakdown"
      error={error}
      submitting={submitting}
      submitLabel="Create log"
      onClose={onClose}
      onSubmit={handleSubmit}
    >
      <div className="erp-form-grid">
        <label className="erp-field">
          <span>Machine *</span>
          <select required value={machineId} onChange={(e) => setMachineId(e.target.value)}>
            <option value="">Select machine...</option>
            {machines.map((m) => (
              <option key={m.id} value={m.id}>{m.name} ({m.machine_code})</option>
            ))}
          </select>
        </label>
        <label className="erp-field">
          <span>Type *</span>
          <select value={maintenanceType} onChange={(e) => setMaintenanceType(e.target.value as MaintenanceType)}>
            <option value="PREVENTIVE">PREVENTIVE</option>
            <option value="CORRECTIVE">CORRECTIVE</option>
            <option value="BREAKDOWN">BREAKDOWN</option>
            <option value="CALIBRATION">CALIBRATION</option>
          </select>
        </label>
        <label className="erp-field">
          <span>Priority</span>
          <select value={priority} onChange={(e) => setPriority(e.target.value as MaintenancePriority)}>
            <option value="LOW">LOW</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="HIGH">HIGH</option>
            <option value="CRITICAL">CRITICAL</option>
          </select>
        </label>
        <label className="erp-field">
          <span>Scheduled date</span>
          <input type="date" value={scheduledDate} onChange={(e) => setScheduledDate(e.target.value)} />
        </label>
        <label className="erp-field">
          <span>Log number (optional)</span>
          <input value={logNumber} onChange={(e) => setLogNumber(e.target.value)} placeholder="Auto-generated if blank" />
        </label>
      </div>
      <label className="erp-field">
        <span>Title *</span>
        <input required minLength={3} maxLength={150} value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Quarterly spindle calibration" />
      </label>
      <label className="erp-field">
        <span>Description</span>
        <textarea rows={2} value={description} onChange={(e) => setDescription(e.target.value)} />
      </label>
    </ModalFrame>
  )
}

function CompleteMaintenanceForm({ record, onClose, onSaved }: FormProps & { record: MaintenanceLog }) {
  const [downtimeHours, setDowntimeHours] = useState('0')
  const [cost, setCost] = useState('0')
  const [resolutionNotes, setResolutionNotes] = useState('')
  const [nextDate, setNextDate] = useState('')
  const [statusAfter, setStatusAfter] = useState<MachineStatus>('OPERATIONAL')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      await maintenanceService.completeLog(record.id, {
        downtime_hours: downtimeHours || '0',
        cost: cost || '0',
        resolution_notes: resolutionNotes.trim(),
        next_maintenance_date: nextDate || null,
        machine_status_after: statusAfter,
      })
      onSaved(`Completed maintenance log ${record.log_number}.`)
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <ModalFrame
      title={`Complete maintenance: ${record.log_number}`}
      subtitle={`${record.machine_name} · ${record.title}`}
      error={error}
      submitting={submitting}
      submitLabel="Complete maintenance"
      onClose={onClose}
      onSubmit={handleSubmit}
    >
      <div className="erp-form-grid">
        <label className="erp-field">
          <span>Downtime (hours)</span>
          <input type="number" min="0" step="0.01" value={downtimeHours} onChange={(e) => setDowntimeHours(e.target.value)} />
        </label>
        <label className="erp-field">
          <span>Cost</span>
          <input type="number" min="0" step="0.01" value={cost} onChange={(e) => setCost(e.target.value)} />
        </label>
        <label className="erp-field">
          <span>Machine status after</span>
          <select value={statusAfter} onChange={(e) => setStatusAfter(e.target.value as MachineStatus)}>
            <option value="OPERATIONAL">OPERATIONAL</option>
            <option value="UNDER_MAINTENANCE">UNDER_MAINTENANCE</option>
            <option value="OUT_OF_SERVICE">OUT_OF_SERVICE</option>
          </select>
        </label>
        <label className="erp-field">
          <span>Next maintenance date</span>
          <input type="date" value={nextDate} onChange={(e) => setNextDate(e.target.value)} />
        </label>
      </div>
      <label className="erp-field">
        <span>Resolution notes *</span>
        <textarea required minLength={3} maxLength={1000} rows={3} value={resolutionNotes} onChange={(e) => setResolutionNotes(e.target.value)} placeholder="Replaced bearing and verified calibration" />
      </label>
    </ModalFrame>
  )
}

function UserForm({ record, onClose, onSaved }: FormProps & { record?: User }) {
  const isEdit = !!record
  const [email, setEmail] = useState(record?.email || '')
  const [username, setUsername] = useState(record?.username || '')
  const [fullName, setFullName] = useState(record?.full_name || '')
  const [password, setPassword] = useState('')
  const [roleName, setRoleName] = useState<RoleName>((record?.role?.name as RoleName) || 'Inventory Manager')
  const [isActive, setIsActive] = useState(record?.is_active ?? true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault()
    setSubmitting(true)
    setError('')
    try {
      if (isEdit && record) {
        await usersService.updateUser(record.id, {
          full_name: fullName.trim(),
          role_name: roleName,
          is_active: isActive,
        })
        onSaved(`Updated user ${record.username}.`)
      } else {
        const created = await usersService.createUser({
          email: email.trim(),
          username: username.trim(),
          full_name: fullName.trim(),
          password,
          role_name: roleName,
          is_active: isActive,
        })
        onSaved(`Created user ${created.username}.`)
      }
    } catch (cause) {
      setError(errorMessage(cause))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <ModalFrame
      title={isEdit ? `Edit user: ${record?.username}` : 'New user'}
      subtitle="Manage SmartFactory ERP user accounts and RBAC roles"
      error={error}
      submitting={submitting}
      submitLabel={isEdit ? 'Save user' : 'Create user'}
      onClose={onClose}
      onSubmit={handleSubmit}
    >
      <div className="erp-form-grid">
        {!isEdit && (
          <>
            <label className="erp-field">
              <span>Email *</span>
              <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="operator@smartfactory.com" />
            </label>
            <label className="erp-field">
              <span>Username *</span>
              <input required minLength={3} maxLength={64} value={username} onChange={(e) => setUsername(e.target.value)} placeholder="operator1" />
            </label>
          </>
        )}
        <label className="erp-field">
          <span>Full name *</span>
          <input required minLength={2} maxLength={120} value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Jordan Lee" />
        </label>
        <label className="erp-field">
          <span>Role *</span>
          <select value={roleName} onChange={(e) => setRoleName(e.target.value as RoleName)}>
            {ROLE_OPTIONS.map((role) => (
              <option key={role} value={role}>{role}</option>
            ))}
          </select>
        </label>
        {!isEdit && (
          <label className="erp-field">
            <span>Password * (min 8 chars)</span>
            <input type="password" required minLength={8} maxLength={128} value={password} onChange={(e) => setPassword(e.target.value)} />
          </label>
        )}
      </div>
      <label className="erp-checkbox">
        <input type="checkbox" checked={isActive} onChange={(e) => setIsActive(e.target.checked)} />
        <span>Active account</span>
      </label>
    </ModalFrame>
  )
}

export function RecordModal({
  intent,
  onClose,
  onSaved,
}: {
  intent: ModalIntent
  onClose: () => void
  onSaved: (message: string) => void
}) {
  switch (intent.kind) {
    case 'raw-material':
      return <RawMaterialForm record={intent.record} onClose={onClose} onSaved={onSaved} />
    case 'product':
      return <ProductForm record={intent.record} onClose={onClose} onSaved={onSaved} />
    case 'adjust-stock':
      return <StockAdjustForm itemType={intent.itemType} record={intent.record} onClose={onClose} onSaved={onSaved} />
    case 'supplier':
      return <SupplierForm record={intent.record} onClose={onClose} onSaved={onSaved} />
    case 'purchase-order':
      return <PurchaseOrderForm record={intent.record} onClose={onClose} onSaved={onSaved} />
    case 'goods-receipt':
      return <GoodsReceiptForm onClose={onClose} onSaved={onSaved} />
    case 'bom':
      return <BOMForm record={intent.record} onClose={onClose} onSaved={onSaved} />
    case 'production-order':
      return <ProductionOrderForm onClose={onClose} onSaved={onSaved} />
    case 'consume-materials':
      return <ConsumeMaterialsForm record={intent.record} onClose={onClose} onSaved={onSaved} />
    case 'complete-production':
      return <CompleteProductionForm record={intent.record} onClose={onClose} onSaved={onSaved} />
    case 'quality-inspection':
      return <QualityInspectionForm onClose={onClose} onSaved={onSaved} />
    case 'machine':
      return <MachineForm record={intent.record} onClose={onClose} onSaved={onSaved} />
    case 'maintenance-log':
      return <MaintenanceLogForm onClose={onClose} onSaved={onSaved} />
    case 'complete-maintenance':
      return <CompleteMaintenanceForm record={intent.record} onClose={onClose} onSaved={onSaved} />
    case 'user':
      return <UserForm record={intent.record} onClose={onClose} onSaved={onSaved} />
  }
}
