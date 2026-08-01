"""
AIProvider protocol — AI service abstraction (V2).
No direct OpenAI calls in business logic — always through this interface.
See docs/ARCHITECTURE.md §8.2 and docs/ADR/ADR-006-ai-human-in-the-loop.md.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, runtime_checkable


@dataclass
class RFQExtractionResult:
    """Result of AI-assisted RFQ line item extraction."""
    interaction_id: str
    extracted_items: list[dict]   # See API spec §17.1 for shape
    confidence: float
    requires_review: bool = True  # Always True — AI never auto-submits


@dataclass
class QuoteDraftResult:
    """Result of AI quote drafting."""
    interaction_id: str
    draft_items: list[dict]
    suggested_payment_terms: str | None
    suggested_delivery_days: int | None
    requires_review: bool = True  # Always True


@dataclass
class ComplianceSearchResult:
    """Result of compliance document natural-language search."""
    interaction_id: str
    answer: str
    sources: list[dict]
    confidence: float
    disclaimer: str


@runtime_checkable
class AIProvider(Protocol):
    """
    AI service abstraction. Implementations:
      - openai.py — OpenAI GPT-4o
      - local.py  — Local LLM via Ollama (dev/offline)
      - mock.py   — MockAIProvider (tests, feature disabled)
    """

    async def extract_rfq_items(
        self, text: str, organization_id: str
    ) -> RFQExtractionResult:
        """Extract structured RFQ items from free-form text or document."""
        ...

    async def draft_quote(
        self, rfq_id: str, organization_id: str
    ) -> QuoteDraftResult:
        """Draft a quote based on RFQ content and historical pricing."""
        ...

    async def search_compliance(
        self, query: str, organization_id: str
    ) -> ComplianceSearchResult:
        """Answer a natural-language question using the compliance document RAG."""
        ...
