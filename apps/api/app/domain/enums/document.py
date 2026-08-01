from enum import StrEnum


class DocumentType(StrEnum):
    DATASHEET = "datasheet"
    CERTIFICATE = "certificate"
    SAFETY_DATA_SHEET = "safety_data_sheet"
    MANUAL = "manual"
    COMPLIANCE_REPORT = "compliance_report"
    TEST_REPORT = "test_report"
    DECLARATION_OF_CONFORMITY = "declaration_of_conformity"
    CALIBRATION_CERTIFICATE = "calibration_certificate"
    INVOICE = "invoice"
    DELIVERY_NOTE = "delivery_note"
    QUOTE_DOCUMENT = "quote_document"
    RFQ_DOCUMENT = "rfq_document"
    OTHER = "other"


class DocumentStatus(StrEnum):
    ACTIVE = "active"
    EXPIRED = "expired"
    SUPERSEDED = "superseded"
    PENDING_REVIEW = "pending_review"
    ARCHIVED = "archived"
