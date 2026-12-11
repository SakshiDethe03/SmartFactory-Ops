"""SQLAlchemy ORM models registry (imported by Alembic and app startup)."""

from app.models.bom import BOM, BOMItem
from app.models.goods_receipt import GoodsReceipt, GoodsReceiptItem
from app.models.inventory_transaction import InventoryTransaction
from app.models.maintenance import Machine, MaintenanceLog
from app.models.product import Product
from app.models.production import MaterialConsumption, ProductionOrder
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.quality import QualityInspection
from app.models.raw_material import RawMaterial
from app.models.supplier import Supplier
from app.models.user import Role, User

__all__ = [
    "Role",
    "User",
    "RawMaterial",
    "Product",
    "InventoryTransaction",
    "Supplier",
    "PurchaseOrder",
    "PurchaseOrderItem",
    "GoodsReceipt",
    "GoodsReceiptItem",
    "BOM",
    "BOMItem",
    "ProductionOrder",
    "MaterialConsumption",
    "QualityInspection",
    "Machine",
    "MaintenanceLog",
]
