# SmartFactory ERP frontend

React + TypeScript + Vite frontend foundation for the SmartFactory ERP. The FastAPI backend is a separate project under `backend/` and is not modified by this frontend.

## Run locally

```bash
npm install
Copy-Item .env.example .env.local
npm run dev
```

Set `VITE_API_BASE_URL` in `.env.local` to the FastAPI API root (default: `http://localhost:8000/api/v1`). The backend OpenAPI contract is in `backend/openapi.json`; its interactive documentation is available from FastAPI at `/docs`.

## Dashboard data

The dashboard calls the documented `/dashboard/summary`, `/production-orders`, and `/purchase-orders` endpoints through the centralized Axios client. Bearer access tokens are read from session storage. When the API is unavailable, dashboard KPI fields remain blank and an explicit **Demo preview** banner appears; sample production orders are shown only in that preview. The trend chart is marked **Illustrative trend** because the current dashboard API response does not include historical series data. Do not treat that chart as live production data.

## Implementation plan

1. Project setup and design system (complete): Vite, React, TypeScript, Tailwind foundation, shared styling and typed API primitives.
2. Application layout and navigation (complete): responsive sidebar, top bar, global search surface, profile menu and dashboard shell.
3. Login and authentication integration: validated login form, token refresh, route guards and role-aware navigation.
4. Dashboard: connect documented dashboard summary and list endpoints; replace the illustrative trend when a historical-series API is available.
5. Inventory and procurement: typed data services, tables, filtering, forms, receipts and status flows.
6. Production: order listing, create/detail views, material consumption and status actions.
7. Quality control and maintenance: inspection analytics, machine health, maintenance schedules and breakdown records.
8. Reports and user management: report views/export actions, users, roles and account state.
9. API integration and verification: complete endpoint coverage, loading/empty/error states and end-to-end integration with FastAPI.
