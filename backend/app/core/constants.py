"""Domain constants and enumerations shared across models, schemas, and services."""

from enum import StrEnum


class RoleName(StrEnum):
    """Supported RBAC roles in SmartFactory ERP."""

    ADMIN = "Admin"
    INVENTORY_MANAGER = "Inventory Manager"
    PRODUCTION_MANAGER = "Production Manager"
    QUALITY_INSPECTOR = "Quality Inspector"
    MAINTENANCE_MANAGER = "Maintenance Manager"


ROLE_DESCRIPTIONS: dict[RoleName, str] = {
    RoleName.ADMIN: "Full system access including user management, configuration, and all ERP modules.",
    RoleName.INVENTORY_MANAGER: "Manages raw materials, finished goods inventory, suppliers, purchase orders, and goods receipts.",
    RoleName.PRODUCTION_MANAGER: "Manages bills of materials, production orders, material consumption, and production completion.",
    RoleName.QUALITY_INSPECTOR: "Performs quality inspections, records pass/fail/scrap quantities, and approves stock release.",
    RoleName.MAINTENANCE_MANAGER: "Manages machine registry, preventive maintenance schedules, and breakdown logs.",
}


class InventoryItemType(StrEnum):
    """Distinguishes whether an inventory movement affects a raw material or finished product."""

    RAW_MATERIAL = "RAW_MATERIAL"
    FINISHED_PRODUCT = "FINISHED_PRODUCT"


class InventoryTransactionType(StrEnum):
    """Types of stock ledger movements."""

    RECEIPT = "RECEIPT"
    CONSUMPTION = "CONSUMPTION"
    PRODUCTION_OUTPUT = "PRODUCTION_OUTPUT"
    ADJUSTMENT_IN = "ADJUSTMENT_IN"
    ADJUSTMENT_OUT = "ADJUSTMENT_OUT"
    SCRAP = "SCRAP"
    RETURN = "RETURN"


class ReferenceDocumentType(StrEnum):
    """Source document types that generate inventory ledger entries."""

    PURCHASE_ORDER = "PURCHASE_ORDER"
    GOODS_RECEIPT = "GOODS_RECEIPT"
    PRODUCTION_ORDER = "PRODUCTION_ORDER"
    QUALITY_INSPECTION = "QUALITY_INSPECTION"
    MANUAL_ADJUSTMENT = "MANUAL_ADJUSTMENT"
    INITIAL_STOCK = "INITIAL_STOCK"


class PurchaseOrderStatus(StrEnum):
    """Lifecycle states of a Purchase Order."""

    DRAFT = "DRAFT"
    APPROVED = "APPROVED"
    PARTIALLY_RECEIVED = "PARTIALLY_RECEIVED"
    RECEIVED = "RECEIVED"
    CANCELLED = "CANCELLED"


class ProductionOrderStatus(StrEnum):
    """Lifecycle states of a Production Order."""

    PLANNED = "PLANNED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class QualityInspectionResult(StrEnum):
    """Outcome classification of a Quality Inspection."""

    PASSED = "PASSED"
    PARTIAL_PASS = "PARTIAL_PASS"
    FAILED = "FAILED"


class MachineStatus(StrEnum):
    """Operational state of a factory machine."""

    OPERATIONAL = "OPERATIONAL"
    UNDER_MAINTENANCE = "UNDER_MAINTENANCE"
    OUT_OF_SERVICE = "OUT_OF_SERVICE"


class MaintenanceType(StrEnum):
    """Classification of maintenance work."""

    PREVENTIVE = "PREVENTIVE"
    CORRECTIVE = "CORRECTIVE"
    BREAKDOWN = "BREAKDOWN"
    CALIBRATION = "CALIBRATION"


class MaintenancePriority(StrEnum):
    """Urgency level of a maintenance task."""

    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class MaintenanceLogStatus(StrEnum):
    """Lifecycle states of a maintenance log."""

    SCHEDULED = "SCHEDULED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"

