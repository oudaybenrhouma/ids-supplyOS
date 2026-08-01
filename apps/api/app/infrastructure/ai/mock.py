"""
MockAIProvider — used in tests and when FEATURE_AI_ENABLED=false.
Returns deterministic results without hitting any external API.
"""
from __future__ import annotations

import uuid

from app.infrastructure.ai.protocols import (
    AIProvider,
    ComplianceSearchResult,
    QuoteDraftResult,
    RFQExtractionResult,
)


class MockAIProvider:
    """
    Deterministic mock for AI tests.
    All methods return well-formed results immediately.
    """

    async def extract_rfq_items(
        self, text: str, organization_id: str
    ) -> RFQExtractionResult:
        return RFQExtractionResult(
            interaction_id=str(uuid.uuid4()),
            extracted_items=[
                {
                    "line_number": 1,
                    "product_description": "Mock Product",
                    "matched_product": None,
                    "confidence": 0.90,
                    "quantity": 10,
                    "unit_of_measure": "pcs",
                }
            ],
            confidence=0.90,
            requires_review=True,
        )

    async def draft_quote(
        self, rfq_id: str, organization_id: str
    ) -> QuoteDraftResult:
        return QuoteDraftResult(
            interaction_id=str(uuid.uuid4()),
            draft_items=[],
            suggested_payment_terms="30 jours fin de mois",
            suggested_delivery_days=7,
            requires_review=True,
        )

    async def search_compliance(
        self, query: str, organization_id: str
    ) -> ComplianceSearchResult:
        return ComplianceSearchResult(
            interaction_id=str(uuid.uuid4()),
            answer="Réponse simulée pour les tests.",
            sources=[],
            confidence=0.0,
            disclaimer=(
                "Cette réponse est générée automatiquement. "
                "Vérifiez toujours les documents originaux."
            ),
        )
