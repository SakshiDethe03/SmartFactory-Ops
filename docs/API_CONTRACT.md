# SmartFactory ERP — Backend API Integration Contract

- **Service:** `SmartFactory ERP API` (`v0.1.0`)
- **Framework:** FastAPI + SQLAlchemy 2 + Pydantic v2
- **API Base URL (dev):** `http://localhost:8000`
- **API v1 Prefix:** `/api/v1` (full base: `http://localhost:8000/api/v1`)
- **OpenAPI / Swagger:**
  - Interactive Swagger UI: `GET /docs` (verified `200 OK`)
  - ReDoc UI: `GET /redoc` (verified `200 OK`)
  - Live OpenAPI 3.1 JSON: `GET /openapi.json` (verified `200 OK`, `49` paths, `68` operations)
  - Static OpenAPI copies: [`backend/openapi.json`](../backend/openapi.json) and [`docs/openapi.json`](./openapi.json) (byte-for-byte identical to live `/openapi.json`)
- **Backend Test Suite:** `24 passed` (`pytest` inside `backend/`)

---

## 1. Authentication Mechanism & Token Handling

Authentication uses **stateless JWT Bearer tokens** (`HS256` via PyJWT) and **bcrypt** password hashing (`backend/app/core/security.py`).

### Token Types & Lifetimes (`backend/.env` / `app/core/config.py`)

| Token Type | Claim `type` | Default Lifetime | Storage / Usage |
|---|---|---|---|
| **Access Token** | `"access"` | `60` minutes (`ACCESS_TOKEN_EXPIRE_MINUTES=60`) | Sent as `Authorization: Bearer <access_token>` |
| **Refresh Token** | `"refresh"` | `7` days (`REFRESH_TOKEN_EXPIRE_DAYS=7`) | Sent to `POST /api/v1/auth/refresh` to obtain a new token pair |

Access token claims: `sub` (string user ID), `role` (exact role name string), `type: "access"`, `iat`, `exp`.  
Refresh token claims: `sub` (string user ID), `type: "refresh"`, `iat`, `exp`.

### Auth Flows for React Frontend

1. **JSON Login (recommended for React):**
   `POST /api/v1/auth/login/json` with `{ "identifier": "<email-or-username>", "password": "<password>" }`.
2. **OAuth2 Form Login (Swagger UI `Authorize` flow):**
   `POST /api/v1/auth/login` with `application/x-www-form-urlencoded` (`username`, `password`).
3. **Token Refresh:**
   When an API call returns `401`, call `POST /api/v1/auth/refresh` with `{ "refresh_token": "<refresh_token>" }`. Note that refresh returns a rotated `access_token` + `refresh_token` pair (`TokenResponse`); overwrite both stored tokens.
4. **Inactive Users:**
   Inactive accounts (`is_active=false`) are rejected with `403 Forbidden` (`"User account is inactive"`) during login, refresh, and bearer resolution.
5. **Initial Admin Bootstrap:**
   `POST /api/v1/auth/register` allows unauthenticated registration **only when the `users` table has `0` rows** (automatically assigning `Admin`). Once at least one user exists, only an authenticated `Admin` can call `/auth/register` (otherwise `401` or `403`).

---

## 2. User Roles & Endpoint Permissions

### Defined Roles (`RoleName` in `backend/app/core/constants.py`)

| Role Name (exact string) | Description |
|---|---|
| `Admin` | Full system access including user management, configuration, and all ERP modules. |
| `Inventory Manager` | Manages raw materials, finished goods inventory, suppliers, purchase orders, and goods receipts. |
| `Production Manager` | Manages bills of materials, production orders, material consumption, and production completion. |
| `Quality Inspector` | Performs quality inspections, records pass/fail/scrap quantities, and approves stock release. |
| `Maintenance Manager` | Manages machine registry, preventive maintenance schedules, and breakdown logs. |

### Endpoint Permission Matrix

Legend: **Public** = no token; **Any Auth** = any active authenticated user; **Self or Admin** = `Admin` or matching `user_id`.

| Module | Endpoint(s) | Allowed Roles |
|---|---|---|
| **Health & Root** | `GET /`, `GET /api/v1/health` | Public |
| **Authentication** | `POST /api/v1/auth/login`, `POST /api/v1/auth/login/json`, `POST /api/v1/auth/refresh` | Public |
| **Authentication** | `POST /api/v1/auth/register` | Public (if 0 users) / `Admin` (once users exist) |
| **Authentication** | `GET /api/v1/auth/me`, `POST /api/v1/auth/change-password` | Any Auth |
| **Users & Roles** | `GET /api/v1/roles` | Any Auth |
| **Users & Roles** | `GET /api/v1/users/{user_id}` | Self or `Admin` |
| **Users & Roles** | `GET/POST /api/v1/users`, `PATCH/DELETE /api/v1/users/{user_id}` | `Admin` |
| **Inventory** | `GET /api/v1/inventory/raw-materials`, `GET .../raw-materials/{id}`, `GET .../products`, `GET .../products/{id}` | Any Auth |
| **Inventory** | `POST/PATCH .../raw-materials*`, `POST .../raw-materials/{id}/adjust`, `POST/PATCH .../products*`, `POST .../products/{id}/adjust` | `Admin`, `Inventory Manager` |
| **Inventory** | `GET /api/v1/inventory/transactions` | `Admin`, `Inventory Manager`, `Production Manager`, `Quality Inspector` |
| **Suppliers** | `GET /api/v1/suppliers`, `GET /api/v1/suppliers/{id}` | `Admin`, `Inventory Manager`, `Production Manager` |
| **Suppliers** | `POST /api/v1/suppliers`, `PATCH /api/v1/suppliers/{id}` | `Admin`, `Inventory Manager` |
| **Purchase Orders** | `GET /api/v1/purchase-orders`, `GET /api/v1/purchase-orders/{po_id}` | `Admin`, `Inventory Manager`, `Production Manager`, `Quality Inspector` |
| **Purchase Orders** | `POST/PATCH /api/v1/purchase-orders*`, `POST .../approve`, `POST .../cancel` | `Admin`, `Inventory Manager` |
| **Goods Receipts** | `GET /api/v1/goods-receipts`, `GET /api/v1/goods-receipts/{grn_id}` | `Admin`, `Inventory Manager`, `Quality Inspector` |
| **Goods Receipts** | `POST /api/v1/goods-receipts` | `Admin`, `Inventory Manager` |
| **BOMs** | `GET /api/v1/boms`, `GET /api/v1/boms/{bom_id}` | `Admin`, `Production Manager`, `Inventory Manager`, `Quality Inspector` |
| **BOMs** | `POST /api/v1/boms`, `PATCH /api/v1/boms/{bom_id}` | `Admin`, `Production Manager` |
| **Production Orders** | `GET /api/v1/production-orders`, `GET /api/v1/production-orders/{order_id}` | `Admin`, `Production Manager`, `Inventory Manager`, `Quality Inspector` |
| **Production Orders** | `POST /api/v1/production-orders`, `POST .../start`, `.../consume-materials`, `.../complete`, `.../cancel` | `Admin`, `Production Manager` |
| **Quality Control** | `GET /api/v1/quality-inspections`, `GET /api/v1/quality-inspections/{id}` | `Admin`, `Quality Inspector`, `Production Manager`, `Inventory Manager` |
| **Quality Control** | `POST /api/v1/quality-inspections` | `Admin`, `Quality Inspector` |
| **Machine Maintenance** | `GET /api/v1/maintenance/machines*`, `GET /api/v1/maintenance/logs*` | `Admin`, `Maintenance Manager`, `Production Manager` |
| **Machine Maintenance** | `POST/PATCH .../machines*`, `POST .../logs`, `POST .../logs/{id}/start|complete|cancel` | `Admin`, `Maintenance Manager` |
| **Dashboard Analytics** | `GET /api/v1/dashboard/summary` | Any Auth |
| **Reports** | `GET /api/v1/reports/inventory-valuation` | `Admin`, `Inventory Manager`, `Production Manager` |
| **Reports** | `GET /api/v1/reports/procurement` | `Admin`, `Inventory Manager` |
| **Reports** | `GET /api/v1/reports/production-yield` | `Admin`, `Production Manager`, `Quality Inspector` |
| **Reports** | `GET /api/v1/reports/quality-summary` | `Admin`, `Quality Inspector`, `Production Manager` |
| **Reports** | `GET /api/v1/reports/maintenance-history` | `Admin`, `Maintenance Manager`, `Production Manager` |

---

## 3. Standard Response Envelopes & Data Conventions

### Error Envelope (`ErrorResponse`)
All HTTP errors (`400`, `401`, `403`, `404`, `409`, `422`, `500`) are formatted by `backend/app/core/exceptions.py`:

```json
{
  "error": {
    "code": "UNAUTHORIZED",
    "message": "Authentication credentials were not provided",
    "details": null,
    "path": "/api/v1/dashboard/summary"
  }
}
```

For `422` request validation errors (`RequestValidationError`), `code` is `"VALIDATION_ERROR"` and `details` is an array of `{ "field": "body.field_name", "message": "...", "type": "..." }`.

### Pagination Envelope (`PaginatedResponse<T>`)
Paginated `GET` endpoints accept `page` (default `1`, min `1`) and `page_size` (default `20`, min `1`, max `100`):

```json
{
  "items": [],
  "meta": {
    "total": 0,
    "page": 1,
    "page_size": 20,
    "total_pages": 0
  }
}
```

### Important JSON Serialization Notes
- **`Decimal` fields serialize as JSON strings** (e.g., `"0.0000"`, `"125.5000"`, `"0.00"`). Frontend TypeScript code must parse them with `Number(...)` before arithmetic or formatting.
- **Status & Enum values are UPPERCASE** (`"PLANNED"`, `"IN_PROGRESS"`, `"COMPLETED"`, `"CANCELLED"`, `"DRAFT"`, `"APPROVED"`, `"PARTIALLY_RECEIVED"`, `"RECEIVED"`, `"PASSED"`, `"PARTIAL_PASS"`, `"FAILED"`, `"OPERATIONAL"`, `"UNDER_MAINTENANCE"`, `"OUT_OF_SERVICE"`, `"SCHEDULED"`, etc.).
- **Timestamps** are ISO-8601 UTC strings; **Dates** are `YYYY-MM-DD` strings.

---

## 4. API Endpoints by Module (68 Operations across 49 Paths)

### 4.1 Health & Metadata

| Method | URL | Auth | Summary |
|---|---|---|---|
| `GET` | `/` | Public | API root metadata & discovery links |
| `GET` | `/api/v1/health` | Public | Service & database health check (`200` healthy, `503` degraded) |

**`GET /api/v1/health` Response (`HealthResponse`):**
```json
{
  "status": "healthy",
  "service": "SmartFactory ERP API",
  "version": "0.1.0",
  "environment": "development",
  "database": "connected",
  "timestamp": "2026-12-11T11:38:11.726621Z"
}
```

---

### 4.2 Authentication (`/api/v1/auth`)

| Method | URL | Auth | Summary |
|---|---|---|---|
| `POST` | `/api/v1/auth/register` | Public (0 users) / Admin | Register user (bootstraps first Admin if DB empty) |
| `POST` | `/api/v1/auth/login` | Public | OAuth2 form login (`username`, `password`) |
| `POST` | `/api/v1/auth/login/json` | Public | JSON login for React frontend |
| `POST` | `/api/v1/auth/refresh` | Public (valid refresh token) | Rotate access + refresh tokens |
| `GET` | `/api/v1/auth/me` | Any Auth | Current authenticated user profile |
| `POST` | `/api/v1/auth/change-password` | Any Auth | Update current user's password |

**Request Schemas:**
- `POST /auth/register` (`RegisterRequest`, `201`):
  `{ "email": EmailStr, "username": string(3..64, ^[a-zA-Z0-9_.-]+$), "full_name": string(2..120), "password": string(8..128), "role_name"?: RoleName | null }`
  Response: `UserResponse`
- `POST /auth/login/json` (`LoginRequest`, `200`):
  `{ "identifier": string(3..255), "password": string(1..128) }`
  Response: `TokenResponse`
- `POST /auth/refresh` (`RefreshTokenRequest`, `200`):
  `{ "refresh_token": string(min 10) }`
  Response: `TokenResponse`
- `POST /auth/change-password` (`ChangePasswordRequest`, `200`):
  `{ "current_password": string(1..128), "new_password": string(8..128) }`
  Response: `{ "message": "Password updated successfully" }`

**`TokenResponse`:**
```json
{
  "access_token": "<jwt>",
  "refresh_token": "<jwt>",
  "token_type": "bearer",
  "expires_in": 3600,
  "user": {
    "id": 1,
    "email": "admin@smartfactory.com",
    "username": "admin",
    "full_name": "System Administrator",
    "is_active": true,
    "role": { "id": 1, "name": "Admin", "description": "..." },
    "created_at": "2026-...",
    "updated_at": "2026-..."
  }
}
```

---

### 4.3 Users & Roles (`/api/v1/roles`, `/api/v1/users`)

| Method | URL | Query / Path Params | Roles | Summary |
|---|---|---|---|---|
| `GET` | `/api/v1/roles` | — | Any Auth | List all RBAC roles (`RoleResponse[]`) |
| `GET` | `/api/v1/users` | `page`, `page_size`, `role`, `is_active`, `search` | `Admin` | Paginated user list (`PaginatedResponse<UserResponse>`) |
| `POST` | `/api/v1/users` | — | `Admin` | Create user (`201`, `UserResponse`) |
| `GET` | `/api/v1/users/{user_id}` | `user_id` (int) | `Admin` or Self | Get user profile (`UserResponse`) |
| `PATCH` | `/api/v1/users/{user_id}` | `user_id` (int) | `Admin` | Update `full_name`, `role_name`, `is_active` (`UserResponse`) |
| `DELETE` | `/api/v1/users/{user_id}` | `user_id` (int) | `Admin` | Soft-deactivate user (`is_active=false`, `UserResponse`) |

**Request Schemas:**
- `UserCreate`: `{ "email": EmailStr, "username": string(3..64), "full_name": string(2..120), "password": string(8..128), "role_name": RoleName = "Inventory Manager", "is_active": bool = true }`
- `UserUpdate`: `{ "full_name"?: string(2..120), "role_name"?: RoleName, "is_active"?: bool }`

---

### 4.4 Inventory (`/api/v1/inventory`)

| Method | URL | Query / Path Params | Roles | Summary |
|---|---|---|---|---|
| `GET` | `/api/v1/inventory/raw-materials` | `page`, `page_size`, `category`, `is_active`, `low_stock_only`, `search` | Any Auth | List raw materials (`PaginatedResponse<RawMaterialResponse>`) |
| `POST` | `/api/v1/inventory/raw-materials` | — | `Admin`, `Inventory Manager` | Create raw material (`201`) |
| `GET` | `/api/v1/inventory/raw-materials/{raw_material_id}` | `raw_material_id` | Any Auth | Get raw material details |
| `PATCH` | `/api/v1/inventory/raw-materials/{raw_material_id}` | `raw_material_id` | `Admin`, `Inventory Manager` | Update metadata/thresholds |
| `POST` | `/api/v1/inventory/raw-materials/{raw_material_id}/adjust` | `raw_material_id` | `Admin`, `Inventory Manager` | Atomic stock adjustment + ledger entry |
| `GET` | `/api/v1/inventory/products` | `page`, `page_size`, `category`, `is_active`, `low_stock_only`, `search` | Any Auth | List finished products (`PaginatedResponse<ProductResponse>`) |
| `POST` | `/api/v1/inventory/products` | — | `Admin`, `Inventory Manager` | Create finished product (`201`) |
| `GET` | `/api/v1/inventory/products/{product_id}` | `product_id` | Any Auth | Get finished product details |
| `PATCH` | `/api/v1/inventory/products/{product_id}` | `product_id` | `Admin`, `Inventory Manager` | Update metadata/pricing |
| `POST` | `/api/v1/inventory/products/{product_id}/adjust` | `product_id` | `Admin`, `Inventory Manager` | Atomic stock adjustment + ledger entry |
| `GET` | `/api/v1/inventory/transactions` | `page`, `page_size`, `item_type`, `raw_material_id`, `product_id`, `transaction_type`, `reference_type`, `reference_id`, `start_date`, `end_date` | `Admin`, `Inventory Manager`, `Production Manager`, `Quality Inspector` | Audit ledger (`PaginatedResponse<InventoryTransactionResponse>`) |

**Request Schemas:**
- `RawMaterialCreate`: `{ "sku": string(2..64, ^[A-Za-z0-9_.-]+$), "name": string(2..150), "description"?: string, "category"?: string(max 80), "unit_of_measure": string = "kg", "reorder_level": Decimal >= 0 = "0.0000", "unit_cost": Decimal >= 0 = "0.0000", "initial_stock": Decimal >= 0 = "0.0000", "is_active": bool = true }`
- `RawMaterialUpdate`: `{ "name"?, "description"?, "category"?, "unit_of_measure"?, "reorder_level"?, "unit_cost"?, "is_active"? }`
- `ProductCreate`: `{ "sku": string(2..64), "name": string(2..150), "description"?: string, "category"?: string(max 80), "unit_of_measure": string = "pcs", "minimum_stock_level": Decimal >= 0 = "0.0000", "standard_cost": Decimal >= 0 = "0.0000", "selling_price": Decimal >= 0 = "0.0000", "initial_stock": Decimal >= 0 = "0.0000", "is_active": bool = true }`
- `ProductUpdate`: `{ "name"?, "description"?, "category"?, "unit_of_measure"?, "minimum_stock_level"?, "standard_cost"?, "selling_price"?, "is_active"? }`
- `StockAdjustmentRequest`: `{ "direction": "IN" | "OUT", "quantity": Decimal > 0, "notes": string(3..500), "idempotency_key"?: string(3..128) }`

**Response Structures:**
- `RawMaterialResponse`: `{ id, sku, name, description, category, unit_of_measure, reorder_level, unit_cost, current_stock, is_low_stock, is_active, created_at, updated_at }`
- `ProductResponse`: `{ id, sku, name, description, category, unit_of_measure, minimum_stock_level, standard_cost, selling_price, current_stock, is_low_stock, is_active, created_at, updated_at }`
- `InventoryTransactionResponse`: `{ id, item_type ("RAW_MATERIAL"|"FINISHED_PRODUCT"), raw_material_id, product_id, transaction_type ("RECEIPT"|"CONSUMPTION"|"PRODUCTION_OUTPUT"|"ADJUSTMENT_IN"|"ADJUSTMENT_OUT"|"SCRAP"|"RETURN"), quantity, quantity_before, quantity_after, reference_type, reference_id, idempotency_key, notes, performed_by_id, created_at }`

---

### 4.5 Suppliers (`/api/v1/suppliers`)

| Method | URL | Query / Path Params | Roles | Summary |
|---|---|---|---|---|
| `GET` | `/api/v1/suppliers` | `page`, `page_size`, `is_active`, `search` | `Admin`, `Inventory Manager`, `Production Manager` | List suppliers (`PaginatedResponse<SupplierResponse>`) |
| `POST` | `/api/v1/suppliers` | — | `Admin`, `Inventory Manager` | Create supplier (`201`) |
| `GET` | `/api/v1/suppliers/{supplier_id}` | `supplier_id` | `Admin`, `Inventory Manager`, `Production Manager` | Get supplier details |
| `PATCH` | `/api/v1/suppliers/{supplier_id}` | `supplier_id` | `Admin`, `Inventory Manager` | Update supplier |

**Request & Response:**
- `SupplierCreate`: `{ "code": string(2..64, ^[A-Za-z0-9_.-]+$), "name": string(2..150), "contact_person"?: string(max 120), "email"?: EmailStr, "phone"?: string(max 40), "address"?: string, "payment_terms"?: string(max 100), "lead_time_days": int >= 0 = 0, "is_active": bool = true }`
- `SupplierUpdate`: all optional except `code` (immutable).
- `SupplierResponse`: `{ id, code, name, contact_person, email, phone, address, payment_terms, lead_time_days, is_active, created_at, updated_at }`

---

### 4.6 Procurement & Purchase Orders (`/api/v1/purchase-orders`)

| Method | URL | Query / Path Params | Roles | Summary |
|---|---|---|---|---|
| `GET` | `/api/v1/purchase-orders` | `page`, `page_size`, `status`, `supplier_id`, `search` | `Admin`, `Inventory Manager`, `Production Manager`, `Quality Inspector` | List POs (`PaginatedResponse<PurchaseOrderResponse>`) |
| `POST` | `/api/v1/purchase-orders` | — | `Admin`, `Inventory Manager` | Create PO in `DRAFT` (`201`) |
| `GET` | `/api/v1/purchase-orders/{po_id}` | `po_id` | Same as list | Get PO + line items |
| `PATCH` | `/api/v1/purchase-orders/{po_id}` | `po_id` | `Admin`, `Inventory Manager` | Update `DRAFT` PO |
| `POST` | `/api/v1/purchase-orders/{po_id}/approve` | `po_id` | `Admin`, `Inventory Manager` | Transition `DRAFT` → `APPROVED` (no body) |
| `POST` | `/api/v1/purchase-orders/{po_id}/cancel` | `po_id` | `Admin`, `Inventory Manager` | Transition `DRAFT`/`APPROVED` → `CANCELLED` (no body) |

**Request Schemas:**
- `PurchaseOrderCreate`: `{ "po_number"?: string(3..64), "supplier_id": int >= 1, "order_date"?: date, "expected_delivery_date"?: date (>= order_date), "notes"?: string, "items": [{ "raw_material_id": int >= 1, "quantity_ordered": Decimal > 0, "unit_price"?: Decimal >= 0 }] (min 1, unique raw_material_id) }`
- `PurchaseOrderUpdate`: `{ "expected_delivery_date"?: date, "notes"?: string, "items"?: PurchaseOrderItemCreate[] (min 1, unique raw_material_id) }`

**`PurchaseOrderResponse`:**
`{ id, po_number, supplier_id, supplier_code, supplier_name, status ("DRAFT"|"APPROVED"|"PARTIALLY_RECEIVED"|"RECEIVED"|"CANCELLED"), order_date, expected_delivery_date, total_amount, notes, created_by_id, approved_by_id, approved_at, items: [{ id, raw_material_id, raw_material_sku, raw_material_name, unit_of_measure, quantity_ordered, quantity_received, quantity_remaining, unit_price, line_total }], created_at, updated_at }`

---

### 4.7 Goods Receipts (`/api/v1/goods-receipts`)

| Method | URL | Query / Path Params | Roles | Summary |
|---|---|---|---|---|
| `GET` | `/api/v1/goods-receipts` | `page`, `page_size`, `purchase_order_id` | `Admin`, `Inventory Manager`, `Quality Inspector` | List GRNs (`PaginatedResponse<GoodsReceiptResponse>`) |
| `POST` | `/api/v1/goods-receipts` | — | `Admin`, `Inventory Manager` | Receive goods against `APPROVED`/`PARTIALLY_RECEIVED` PO (`201`) |
| `GET` | `/api/v1/goods-receipts/{grn_id}` | `grn_id` | Same as list | Get GRN details |

**Request & Response:**
- `GoodsReceiptCreate`: `{ "receipt_number"?: string(3..64), "purchase_order_id": int >= 1, "idempotency_key"?: string(3..128), "notes"?: string, "items": [{ "purchase_order_item_id": int >= 1, "quantity_received": Decimal > 0 }] (min 1, unique purchase_order_item_id) }`
- `GoodsReceiptResponse`: `{ id, receipt_number, purchase_order_id, po_number, received_by_id, received_at, idempotency_key, notes, items: [{ id, purchase_order_item_id, raw_material_id, raw_material_sku, raw_material_name, unit_of_measure, quantity_received, unit_cost }], created_at, updated_at }`

---

### 4.8 Bill of Materials (`/api/v1/boms`)

| Method | URL | Query / Path Params | Roles | Summary |
|---|---|---|---|---|
| `GET` | `/api/v1/boms` | `page`, `page_size`, `product_id`, `is_active` | `Admin`, `Production Manager`, `Inventory Manager`, `Quality Inspector` | List BOMs (`PaginatedResponse<BOMResponse>`) |
| `POST` | `/api/v1/boms` | — | `Admin`, `Production Manager` | Create BOM (`201`) |
| `GET` | `/api/v1/boms/{bom_id}` | `bom_id` | Same as list | Get BOM details |
| `PATCH` | `/api/v1/boms/{bom_id}` | `bom_id` | `Admin`, `Production Manager` | Update BOM metadata or items |

**Request & Response:**
- `BOMCreate`: `{ "product_id": int >= 1, "version": string(1..32) = "1.0", "name": string(2..150), "is_active": bool = true, "notes"?: string, "items": [{ "raw_material_id": int >= 1, "quantity_per_unit": Decimal > 0, "notes"?: string(max 255) }] (min 1, unique raw_material_id) }`
- `BOMUpdate`: `{ "name"?, "is_active"?, "notes"?, "items"?: BOMItemCreate[] }`
- `BOMResponse`: `{ id, product_id, product_sku, product_name, version, name, is_active, notes, created_by_id, items: [{ id, raw_material_id, raw_material_sku, raw_material_name, unit_of_measure, quantity_per_unit, notes }], created_at, updated_at }`

---

### 4.9 Production Orders & Material Consumption (`/api/v1/production-orders`)

| Method | URL | Query / Path Params | Roles | Summary |
|---|---|---|---|---|
| `GET` | `/api/v1/production-orders` | `page`, `page_size`, `status`, `product_id`, `search` | `Admin`, `Production Manager`, `Inventory Manager`, `Quality Inspector` | List work orders (`PaginatedResponse<ProductionOrderResponse>`) |
| `POST` | `/api/v1/production-orders` | — | `Admin`, `Production Manager` | Create order in `PLANNED` (`201`) |
| `GET` | `/api/v1/production-orders/{order_id}` | `order_id` | Same as list | Get order + consumptions |
| `POST` | `/api/v1/production-orders/{order_id}/start` | `order_id` | `Admin`, `Production Manager` | `PLANNED` → `IN_PROGRESS` (no body) |
| `POST` | `/api/v1/production-orders/{order_id}/consume-materials` | `order_id` | `Admin`, `Production Manager` | Deduct raw materials atomically |
| `POST` | `/api/v1/production-orders/{order_id}/complete` | `order_id` | `Admin`, `Production Manager` | `IN_PROGRESS` → `COMPLETED` |
| `POST` | `/api/v1/production-orders/{order_id}/cancel` | `order_id` | `Admin`, `Production Manager` | `PLANNED` → `CANCELLED` (no body) |

**Request Schemas:**
- `ProductionOrderCreate`: `{ "order_number"?: string(3..64), "product_id": int >= 1, "bom_id": int >= 1, "quantity_planned": Decimal > 0, "planned_start_date"?: date, "planned_end_date"?: date, "notes"?: string }`
- `ConsumeMaterialsRequest` (optional body; defaults to full BOM consumption): `{ "items"?: [{ "raw_material_id": int >= 1, "quantity": Decimal > 0 }], "idempotency_key"?: string(3..128), "notes"?: string }`
- `ProductionCompleteRequest`: `{ "quantity_produced": Decimal > 0, "notes"?: string }`

**`ProductionOrderResponse`:**
`{ id, order_number, product_id, product_sku, product_name, bom_id, bom_version, status ("PLANNED"|"IN_PROGRESS"|"COMPLETED"|"CANCELLED"), quantity_planned, quantity_produced, quantity_passed, quantity_failed, quantity_scrapped, quantity_pending_qc, bom_consumed, planned_start_date, planned_end_date, started_at, completed_at, notes, created_by_id, consumptions: [{ id, production_order_id, raw_material_id, raw_material_sku, raw_material_name, unit_of_measure, quantity_consumed, consumed_by_id, consumed_at, idempotency_key, notes }], created_at, updated_at }`

---

### 4.10 Quality Control (`/api/v1/quality-inspections`)

| Method | URL | Query / Path Params | Roles | Summary |
|---|---|---|---|---|
| `GET` | `/api/v1/quality-inspections` | `page`, `page_size`, `production_order_id`, `product_id`, `result` | `Admin`, `Quality Inspector`, `Production Manager`, `Inventory Manager` | List inspections (`PaginatedResponse<QualityInspectionResponse>`) |
| `POST` | `/api/v1/quality-inspections` | — | `Admin`, `Quality Inspector` | Record inspection & release passed units to finished goods (`201`) |
| `GET` | `/api/v1/quality-inspections/{inspection_id}` | `inspection_id` | Same as list | Get inspection details |

**Request & Response:**
- `QualityInspectionCreate`: `{ "inspection_number"?: string(3..64), "production_order_id": int >= 1, "quantity_inspected": Decimal > 0, "quantity_passed": Decimal >= 0, "quantity_failed": Decimal >= 0 = "0.0000", "quantity_scrapped": Decimal >= 0 = "0.0000", "defect_notes"?: string, "idempotency_key"?: string(3..128) }`
  *Invariant:* `quantity_passed + quantity_failed + quantity_scrapped == quantity_inspected`.
- `QualityInspectionResponse`: `{ id, inspection_number, production_order_id, production_order_number, product_id, product_sku, product_name, inspector_id, quantity_inspected, quantity_passed, quantity_failed, quantity_scrapped, result ("PASSED"|"PARTIAL_PASS"|"FAILED"), defect_notes, idempotency_key, inspected_at, created_at, updated_at }`

---

### 4.11 Machine Maintenance (`/api/v1/maintenance`)

| Method | URL | Query / Path Params | Roles | Summary |
|---|---|---|---|---|
| `GET` | `/api/v1/maintenance/machines` | `page`, `page_size`, `status`, `machine_type`, `is_active`, `search` | `Admin`, `Maintenance Manager`, `Production Manager` | List machines (`PaginatedResponse<MachineResponse>`) |
| `POST` | `/api/v1/maintenance/machines` | — | `Admin`, `Maintenance Manager` | Register machine (`201`) |
| `GET` | `/api/v1/maintenance/machines/{machine_id}` | `machine_id` | Same as list | Get machine details |
| `PATCH` | `/api/v1/maintenance/machines/{machine_id}` | `machine_id` | `Admin`, `Maintenance Manager` | Update machine metadata/status |
| `GET` | `/api/v1/maintenance/logs` | `page`, `page_size`, `machine_id`, `maintenance_type`, `priority`, `status` | `Admin`, `Maintenance Manager`, `Production Manager` | List maintenance logs (`PaginatedResponse<MaintenanceLogResponse>`) |
| `POST` | `/api/v1/maintenance/logs` | — | `Admin`, `Maintenance Manager` | Create log in `SCHEDULED` (`201`) |
| `GET` | `/api/v1/maintenance/logs/{log_id}` | `log_id` | Same as list | Get maintenance log details |
| `POST` | `/api/v1/maintenance/logs/{log_id}/start` | `log_id` | `Admin`, `Maintenance Manager` | `SCHEDULED` → `IN_PROGRESS` (machine → `UNDER_MAINTENANCE`, no body) |
| `POST` | `/api/v1/maintenance/logs/{log_id}/complete` | `log_id` | `Admin`, `Maintenance Manager` | Complete log, record downtime/cost, update machine status |
| `POST` | `/api/v1/maintenance/logs/{log_id}/cancel` | `log_id` | `Admin`, `Maintenance Manager` | `SCHEDULED` → `CANCELLED` (no body) |

**Request Schemas:**
- `MachineCreate`: `{ "machine_code": string(2..64), "name": string(2..150), "machine_type": string(2..80), "location"?, "manufacturer"?, "model_number"?, "serial_number"?, "status": "OPERATIONAL"|"UNDER_MAINTENANCE"|"OUT_OF_SERVICE" = "OPERATIONAL", "purchase_date"?, "last_maintenance_date"?, "next_maintenance_date"?, "is_active": bool = true, "notes"? }`
- `MachineUpdate`: optional `{ name, machine_type, location, manufacturer, model_number, status, next_maintenance_date, is_active, notes }`
- `MaintenanceLogCreate`: `{ "log_number"?: string(3..64), "machine_id": int >= 1, "maintenance_type": "PREVENTIVE"|"CORRECTIVE"|"BREAKDOWN"|"CALIBRATION", "priority": "LOW"|"MEDIUM"|"HIGH"|"CRITICAL" = "MEDIUM", "title": string(3..150), "description"?: string, "scheduled_date"?: date }`
- `MaintenanceLogCompleteRequest`: `{ "downtime_hours": Decimal >= 0 = "0.00", "cost": Decimal >= 0 = "0.00", "resolution_notes": string(3..1000), "next_maintenance_date"?: date, "machine_status_after": MachineStatus = "OPERATIONAL" }`

**Responses:**
- `MachineResponse`: `{ id, machine_code, name, machine_type, location, manufacturer, model_number, serial_number, status, purchase_date, last_maintenance_date, next_maintenance_date, is_active, notes, created_at, updated_at }`
- `MaintenanceLogResponse`: `{ id, log_number, machine_id, machine_code, machine_name, maintenance_type, priority, status ("SCHEDULED"|"IN_PROGRESS"|"COMPLETED"|"CANCELLED"), title, description, scheduled_date, started_at, completed_at, downtime_hours, cost, performed_by_id, resolution_notes, created_at, updated_at }`

---

### 4.12 Dashboard Analytics (`/api/v1/dashboard`)

| Method | URL | Auth | Summary |
|---|---|---|---|
| `GET` | `/api/v1/dashboard/summary` | Any Auth | Live database-computed ERP KPIs |

**`DashboardSummaryResponse`:**
```json
{
  "generated_at": "2026-12-11T11:39:08.044221Z",
  "inventory": {
    "total_raw_materials": 0,
    "low_stock_raw_materials": 0,
    "raw_material_inventory_value": "0.0000",
    "total_products": 0,
    "low_stock_products": 0,
    "finished_goods_inventory_value": "0.0000"
  },
  "procurement": {
    "total_active_suppliers": 0,
    "purchase_orders_by_status": { "DRAFT": 0, "APPROVED": 0, "PARTIALLY_RECEIVED": 0, "RECEIVED": 0, "CANCELLED": 0 },
    "open_purchase_orders_count": 0,
    "open_purchase_orders_value": "0.0000"
  },
  "production_quality": {
    "production_orders_by_status": { "PLANNED": 0, "IN_PROGRESS": 0, "COMPLETED": 0, "CANCELLED": 0 },
    "total_units_planned": "0.0000",
    "total_units_produced": "0.0000",
    "total_units_inspected": "0.0000",
    "total_units_passed": "0.0000",
    "total_units_failed": "0.0000",
    "total_units_scrapped": "0.0000",
    "quality_pass_rate_pct": 0.0,
    "production_yield_pct": 0.0
  },
  "maintenance": {
    "total_active_machines": 0,
    "machines_by_status": { "OPERATIONAL": 0, "UNDER_MAINTENANCE": 0, "OUT_OF_SERVICE": 0 },
    "open_maintenance_logs": 0,
    "overdue_maintenance_count": 0,
    "total_downtime_hours": "0.00",
    "total_maintenance_cost": "0.00"
  }
}
```

---

### 4.13 Reports (`/api/v1/reports`)

| Method | URL | Query Params | Roles | Summary |
|---|---|---|---|---|
| `GET` | `/api/v1/reports/inventory-valuation` | `item_type`, `low_stock_only` | `Admin`, `Inventory Manager`, `Production Manager` | Valuation & low-stock items |
| `GET` | `/api/v1/reports/procurement` | `start_date`, `end_date`, `supplier_id` | `Admin`, `Inventory Manager` | Supplier spend summary |
| `GET` | `/api/v1/reports/production-yield` | `product_id` | `Admin`, `Production Manager`, `Quality Inspector` | Output & yield per product |
| `GET` | `/api/v1/reports/quality-summary` | `product_id` | `Admin`, `Quality Inspector`, `Production Manager` | QC outcomes & defect totals |
| `GET` | `/api/v1/reports/maintenance-history` | `machine_id` | `Admin`, `Maintenance Manager`, `Production Manager` | Machine downtime & costs |

**Response Structures:**
- `InventoryValuationReportResponse`: `{ generated_at, total_raw_material_value, total_finished_goods_value, grand_total_value, items: [{ item_type, item_id, sku, name, category, unit_of_measure, current_stock, threshold_level, unit_cost, total_value, is_low_stock }] }`
- `ProcurementReportResponse`: `{ generated_at, start_date, end_date, total_spend, suppliers: [{ supplier_id, supplier_code, supplier_name, total_orders, draft_orders, approved_or_partial_orders, received_orders, cancelled_orders, total_ordered_value, total_received_value }] }`
- `ProductionYieldReportResponse`: `{ generated_at, rows: [{ product_id, product_sku, product_name, total_orders, completed_orders, quantity_planned, quantity_produced, quantity_passed, quantity_failed, quantity_scrapped, pass_rate_pct }] }`
- `QualitySummaryReportResponse`: `{ generated_at, total_inspections, overall_pass_rate_pct, rows: [{ product_id, product_sku, product_name, inspection_count, passed_inspections, partial_pass_inspections, failed_inspections, quantity_inspected, quantity_passed, quantity_failed, quantity_scrapped, pass_rate_pct }] }`
- `MaintenanceHistoryReportResponse`: `{ generated_at, total_downtime_hours, total_maintenance_cost, rows: [{ machine_id, machine_code, machine_name, machine_type, current_status, total_logs, completed_logs, breakdown_logs, total_downtime_hours, total_cost, last_maintenance_date, next_maintenance_date }] }`

---

## 5. CORS Configuration (`backend/app/main.py` & `backend/.env`)

- **Allowed Origins (`CORS_ORIGINS`):**
  - `http://localhost:3000`
  - `http://localhost:5173` (default Vite dev server)
- `allow_credentials`: `True`
- `allow_methods`: `["*"]`
- `allow_headers`: `["*"]`

> **Note:** If Vite runs on a different port (e.g., `5174` when `5173` is busy) or is deployed to a preview/staging host, add that origin to `CORS_ORIGINS` in `backend/.env`.

---

## 6. Database Connection Status

- **Configured URL (`backend/.env`):** `sqlite:///./smartfactory_dev.db` (`is_sqlite = True`)
- **Health Probe (`GET /api/v1/health`):** `200 OK` — `"status": "healthy"`, `"database": "connected"`
- **Alembic Migration State:** `0004_milestone4_maintenance` (latest of 4 migrations)
- **Schema Tables (18):** `alembic_version`, `roles`, `users`, `raw_materials`, `products`, `inventory_transactions`, `suppliers`, `purchase_orders`, `purchase_order_items`, `goods_receipts`, `goods_receipt_items`, `boms`, `bom_items`, `production_orders`, `material_consumptions`, `quality_inspections`, `machines`, `maintenance_logs`
- **Current Seeded Data:**
  - `roles`: `5` rows (all 5 `RoleName` values)
  - `users`: `2` rows (`admin@smartfactory.com` / `admin`, `inventory@smartfactory.com` / `inv_manager1`)
  - All operational domain tables (`raw_materials`, `products`, `suppliers`, `purchase_orders`, `goods_receipts`, `boms`, `production_orders`, `quality_inspections`, `machines`, `maintenance_logs`, `inventory_transactions`): `0` rows (empty dev database; dashboard will show `0` live metrics until records are created or seeded).

---

## 7. Missing / Incomplete Backend Endpoints vs. Frontend Needs

1. **Historical Production Trend Endpoint (Missing):**
   The dashboard in `src/App.tsx` displays a 7-day "Production overview" area chart (`chartData`), which currently uses hardcoded illustrative data because there is no `/api/v1/dashboard/production-trend` (daily planned vs. actual output) endpoint.
2. **Logout / Token Revocation Endpoint (Not Implemented):**
   JWTs are stateless; there is no `/api/v1/auth/logout` or refresh-token revocation list. Client logout relies on clearing `sessionStorage`.
3. **Self-Service Profile Update & Hard Deletes (By Design / Omitted):**
   - No `PATCH /api/v1/auth/me` (users cannot update their own `full_name`; only `Admin` can call `PATCH /api/v1/users/{user_id}`).
   - No `DELETE` endpoints on domain entities (raw materials, products, suppliers, POs, GRNs, BOMs, production orders, QC inspections, machines, maintenance logs); records are deactivated via `PATCH { is_active: false }` or cancelled via `POST .../cancel`.
4. **Optional Operational Sample Data Seeder:**
   `backend/app/db/seed.py` only seeds `roles` and the initial `Admin` user (`run_seed()`), leaving all factory tables empty on fresh setup.

---

## 8. Frontend Integration Issues Identified

1. **Enum Casing & Invalid Status in `src/App.tsx` and `src/types/api.ts` (Active Bug):**
   - `src/types/api.ts` defines `ProductionOrder.status` as `'draft' | 'planned' | 'in_progress' | 'completed' | 'cancelled'` (lowercase + nonexistent `'draft'`), whereas the backend returns `'PLANNED' | 'IN_PROGRESS' | 'COMPLETED' | 'CANCELLED'`.
   - `src/App.tsx` filters `production_orders_by_status` for lowercase `['planned', 'in_progress']`, causing the **Active production** KPI to always calculate `0` against live API data, and status pills in the recent orders table check lowercase `'in_progress'` / `'completed'`, causing all live rows to fall back to amber styling.
2. **`Decimal` Type Mismatch (`string` vs `number`) in `src/types/api.ts`:**
   - Pydantic serializes `Decimal` fields (`raw_material_inventory_value`, `open_purchase_orders_value`, `quantity_planned`, `quantity_produced`, `total_amount`, `downtime_hours`, `cost`, etc.) as JSON **strings** (e.g., `"0.0000"`), while `src/types/api.ts` types them as `number`. Strict TypeScript consumers or arithmetic operations (`+`) should type them as `string | number` and normalize with `Number(...)`.
3. **Incomplete TypeScript Interfaces in `src/types/api.ts`:**
   - `User` omits `created_at` and `updated_at`; `ProductionOrder` omits `bom_consumed`, `planned_start_date`, `planned_end_date`, `started_at`, `completed_at`, `notes`, `created_by_id`, `consumptions`, `updated_at`; `PurchaseOrder` omits `expected_delivery_date`, `notes`, `created_by_id`, `approved_by_id`, `approved_at`, `items`, `updated_at`. Typed models for Inventory, Suppliers, GRNs, BOMs, Quality Inspections, Maintenance, and Reports are not yet defined in `src/types/api.ts`.
4. **`ModulePage` in `src/App.tsx` Is Read-Only & Lacks Pagination/Role Gating:**
   - `ModulePage` only issues `GET` requests with hardcoded `{ page: 1, page_size: 25 }` and ignores `meta.total_pages` (no pagination controls).
   - The **New record** button is a placeholder notice; there are no create/edit forms or workflow action buttons (stock adjustments, PO approve/cancel, GRN creation, production start/consume/complete, QC inspection, maintenance start/complete, user create/deactivate).
   - Non-Admin roles can click tabs in `ModulePage` whose backend routes return `403 Forbidden` (e.g., `Production Manager` viewing `Goods Receipts` or `/reports/procurement`, `Quality Inspector` viewing `Suppliers` or `Machine Maintenance`, `Maintenance Manager` viewing `Inventory -> Stock movements` or `Production`).
   - Report endpoints (`/reports/*`) return summary totals alongside `items` / `suppliers` / `rows`; `extractRecords()` in `src/App.tsx` displays the row array but discards top-level summary KPIs (`grand_total_value`, `total_spend`, `overall_pass_rate_pct`, `total_downtime_hours`, `total_maintenance_cost`).
5. **Local `.env.local` Configuration:**
   - No `.env.local` file exists in the workspace root yet (`.env.example` exists); `src/lib/api.ts` defaults to `http://localhost:8000/api/v1`, which works locally as long as Vite runs on `http://localhost:5173` or `http://localhost:3000`.
