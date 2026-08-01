# ADR-006 — AI Human-in-the-Loop Requirement

> **Status:** Accepted
> **Date:** 2026-07-28
> **Deciders:** IDS Engineering Lead + Product Owner
> **Supersedes:** N/A

---

## Context

IDS SupplyOS plans to introduce AI capabilities in V2 (RFQ extraction, quote copilot, compliance assistant, reorder prediction, product recommendations). These features will use Large Language Models (LLMs) and vector retrieval (RAG).

A decision was needed on whether AI can:
1. **Automatically create or modify business records** without human review
2. **Draft records for human review** before persistence
3. **Only surface suggestions** that the human must explicitly act on

This decision has direct implications for commercial liability, compliance obligations, customer trust, and data safety.

---

## Decision

**AI in IDS SupplyOS is strictly human-in-the-loop at all commercial and safety decision points.**

Specifically:
- AI MAY draft, extract, summarize, search, and recommend
- AI MUST NOT finalize quotes, auto-submit RFQs, approve commercial terms, or make safety-critical compliance decisions without explicit human confirmation
- Every AI output that would affect a business record must have a human accept/reject/modify step before the record is created or changed
- AI is an enhancement. Platform workflows operate correctly with `FEATURE_AI_ENABLED=false`

---

## Rationale

### 1. Commercial Liability

A quote is a commercial commitment. If AI generates a quote with incorrect pricing (hallucination, stale training data, wrong product match) and it is sent to a customer without review:
- IDS may be bound to commercially unviable terms
- Customer may act on incorrect information
- Trust damage is severe and difficult to recover from

**The approval workflow (draft → pending_internal_approval → approved → sent) already exists for human quotes.** AI drafts enter the same workflow at `draft` status. IDS_SALES must review, edit, and proceed through approval exactly as they would a manual quote.

### 2. Safety and Compliance Liability

Compliance documents are used to certify safety equipment. If the compliance assistant incorrectly states that a product is CE certified when it is not, and a worker is injured using uncertified equipment, there is potential legal liability.

**AI compliance answers include mandatory disclaimers and cite source documents.** The human (HSE officer) must verify the cited document. AI does not replace document verification — it accelerates document discovery.

### 3. Tunisian Legal Context

There is no established legal framework in Tunisia for AI-autonomous commercial decisions. Conservative human-in-the-loop positioning protects IDS legally. A quote accepted by a customer must have a human signature trail (the IDS_MANAGER approval step).

### 4. Trust During Rollout

IDS customers and IDS sales staff will adopt AI tools cautiously. Presenting AI output as "here is a suggestion — you decide" builds trust incrementally. Presenting AI as autonomous ("the system sent this quote automatically") risks immediate rejection of the feature.

### 5. Accuracy at Launch

AI models at V2 launch will have imperfect accuracy on IDS's specific product catalogue and pricing patterns. Human review catches errors during the period when the model is learning from IDS's data. As accuracy improves, the review step remains — it just becomes faster.

---

## Implementation Contracts

### Contract 1: AI Draft Status

Every AI-generated business record is created with a flag:
```python
quote.ai_draft = True
quote.status = QuoteStatus.DRAFT  # NOT pending_approval
quote.ai_draft_data = {
    "feature": "quote_copilot",
    "model": "gpt-4o",
    "confidence": 0.87,
    "rfq_reference": "RFQ-2026-001847",
    "historical_quotes_used": ["QT-2025-003201"],
    "generated_at": "2026-07-28T14:32:00Z"
}
```

The UI prominently labels AI drafts:
```
⚠️ Brouillon généré par IA — À vérifier et approuver avant envoi
```

### Contract 2: AI Interaction Audit

Every AI interaction that touches a business record is logged:
```python
await ai_interaction_repo.log(
    organization_id=user.organization_id,
    user_id=user.user_id,
    feature="quote_copilot",
    input_hash=sha256(rfq_content),
    output_summary=truncate(ai_response, 500),
    confidence=confidence_score,
    documents_used=source_document_ids,
    human_action="pending"  # Set to accepted/rejected/modified when user acts
)
```

### Contract 3: No Auto-Submission

```python
# The reorder prediction job creates a DRAFT RFQ — it does not submit
rfq = RFQ(
    status=RFQStatus.DRAFT,  # Not SUBMITTED
    ai_extracted=True,
    subject="Réapprovisionnement suggéré — Gants nitrile XL",
    ...
)
# Customer receives notification of suggested draft
# Customer must review and click "Soumettre" explicitly
```

### Contract 4: Tenant Isolation in AI Context

```python
# RAG retrieval MUST filter by organization_id at the vector store level
results = await vector_store.search(
    query_embedding=query_embedding,
    filter={"organization_id": str(user.organization_id)},  # HARD FILTER
    top_k=5,
)
# No result from another tenant can appear, even if its embedding is more similar
```

### Contract 5: No Internal Data in Customer-Facing AI Context

```python
# When AI assists a customer-facing feature (e.g., compliance assistant):
context_documents = await get_documents_for_ai(
    organization_id=user.organization_id,
    exclude_fields=["cost_price", "supplier_id", "internal_notes"]  # Stripped before embedding
)
# Prompt construction must not include any internal IDS pricing or supplier data
```

### Contract 6: Graceful Degradation

```python
class AIService:
    async def draft_quote(self, rfq: RFQ) -> QuoteDraftResult | None:
        if not settings.feature_ai_enabled:
            return None  # Caller shows manual form
        try:
            return await self._provider.draft_quote(rfq)
        except AIServiceError:
            logger.warning("ai_service_unavailable", feature="quote_copilot")
            return None  # Caller shows manual form with message
```

---

## Scope of Human-in-the-Loop Requirement

| AI Feature | Human Review Required? | How |
|---|---|---|
| RFQ extraction from email/PDF | Yes | Sales rep reviews each line item before RFQ is created |
| Quote copilot (draft suggestion) | Yes | IDS_SALES reviews, edits, proceeds through normal approval |
| Compliance assistant (document search) | Yes (implicit) | Output includes disclaimer; user verifies original documents |
| Reorder prediction (suggested RFQ) | Yes | Customer reviews draft RFQ and explicitly submits |
| Product recommendations | No (low risk) | Suggestions displayed only; user adds to RFQ if they choose |
| Semantic product search | No (low risk) | Search results — no commercial action taken automatically |

"Low risk" features (product search, recommendations) do not require explicit human confirmation because they only surface information and do not initiate commercial transactions.

---

## What This Decision Does NOT Prohibit

- AI may provide **real-time suggestions** in the UI as the user types (autocomplete, product match suggestions)
- AI may **automatically classify** document types on upload (with human ability to correct)
- AI may **generate notifications** text and email subject lines (non-commercial content)
- AI may **index documents** for search without human approval (indexing is not a business decision)

---

## Consequences

**Positive:**
- Commercial and compliance liability is contained — humans remain responsible for decisions
- Customer and IDS staff trust is built incrementally
- Legal defensibility in Tunisian regulatory context
- AI errors are caught before they reach customers or affect financial records
- Adoption is smoother — users who distrust AI can still use the platform normally

**Negative / Trade-offs:**
- AI does not provide speed improvements on its own — the human review step adds back some latency
- The "wow factor" of fully autonomous AI is deliberately withheld until trust is established
- Additional UI is required for the review/confirm step on every AI output

**Mitigation for speed concern:**
Even with human review, AI-assisted quoting (draft in seconds, human reviews in 10 minutes) is dramatically faster than manual quoting (2–3 hours). The human-in-the-loop does not negate the speed benefit; it ensures the speed benefit is achieved safely.

---

## Review Trigger

Reconsider the scope (not the principle) if:
- AI model accuracy for IDS-specific product matching exceeds 99.5% verified accuracy on a 6-month dataset
- A specific low-risk feature (e.g., automatic document type classification) is identified with < 0.1% error rate and is commercially harmless if wrong
- Regulatory guidance in Tunisia explicitly permits AI-autonomous commercial decisions (currently no such framework exists)

The **principle** (AI assists, humans decide on commercial and safety matters) is a permanent product value, not a temporary constraint.
