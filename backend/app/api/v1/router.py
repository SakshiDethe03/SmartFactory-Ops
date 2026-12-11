"""Version 1 API router aggregation."""

from fastapi import APIRouter

from app.api.v1 import (
    auth,
    boms,
    dashboard,
    goods_receipts,
    health,
    inventory,
    maintenance,
    production_orders,
    purchase_orders,
    quality_inspections,
    reports,
    suppliers,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(inventory.router)
api_router.include_router(suppliers.router)
api_router.include_router(purchase_orders.router)
api_router.include_router(goods_receipts.router)
api_router.include_router(boms.router)
api_router.include_router(production_orders.router)
api_router.include_router(quality_inspections.router)
api_router.include_router(maintenance.router)
api_router.include_router(dashboard.router)
api_router.include_router(reports.router)
