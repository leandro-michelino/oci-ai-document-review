"""Regression coverage for reviewer privacy and bounded case assistance."""

from contextlib import nullcontext
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

import app as portal
from src.case_chat import CaseEvidenceRetriever
from src.case_chat_api import CaseQuestion
from src.config import AppConfig
from src.models import DocumentAnalysis, ExtractedFields, RiskNote, SensitivityLevel
from tests.test_case_chat import make_record
from tests.test_config import config_kwargs


def test_restricted_overview_and_group_items_redact_detected_pii(monkeypatch):
    email = "alice@example.com"
    record = make_record(
        sensitivity=SensitivityLevel.RESTRICTED,
        analysis=DocumentAnalysis(
            document_class="INVOICE",
            executive_summary=f"Contact {email}.",
            confidence_score=0.8,
            recommendations=[f"Ask {email} for clarification."],
            risk_notes=[
                RiskNote(
                    risk=f"Review {email}", evidence=f"Contact {email}", severity="HIGH"
                )
            ],
            extracted_fields=ExtractedFields(line_items=[f"Service for {email}"]),
        ),
    )
    output = []
    def capture(value, **kwargs):
        output.append(str(value))
    monkeypatch.setattr(
        portal,
        "st",
        SimpleNamespace(
            markdown=capture,
            write=capture,
            caption=capture,
            warning=capture,
            info=capture,
            columns=lambda *args, **kwargs: (nullcontext(), nullcontext()),
        ),
    )
    portal.render_analysis_overview(record)
    output.append(portal.highest_risk_evidence(record))
    output.append(str(portal.expense_group_item_rows([record])))
    rendered = "\n".join(output)
    assert email not in rendered
    assert "[REDACTED EMAIL]" in rendered
    record.sensitivity = SensitivityLevel.STANDARD
    assert email in portal.expense_group_item_rows([record])[0]["Items / Services"]


def test_case_evidence_has_a_combined_text_budget():
    record = make_record(
        review_comments="Reviewer comment " * 10000,
        analysis=DocumentAnalysis(
            document_class="INVOICE",
            executive_summary="Summary " * 10000,
            key_points=["Important detail " * 10000],
            confidence_score=0.8,
            extracted_fields=ExtractedFields(parties=["Party " * 10000]),
        ),
    )
    evidence = CaseEvidenceRetriever(6, max_chars=1000).retrieve(
        record, "summary detail"
    )
    assert 1 < len(evidence) <= 6
    assert sum(len(item.text) for item in evidence) <= 1000
    assert all(item.text for item in evidence)


@pytest.mark.parametrize("question", ["   ", " x ", "x" * 1201])
def test_case_question_rejects_blank_short_and_oversized_input(question):
    with pytest.raises(ValidationError):
        CaseQuestion(question=question)


def test_case_question_trims_whitespace():
    assert (
        CaseQuestion(question="  What is the status?  ").question
        == "What is the status?"
    )


@pytest.mark.parametrize("name", ["CASE_CHAT_OIDC_ISSUER", "CASE_CHAT_OIDC_JWKS_URL"])
@pytest.mark.parametrize(
    "url",
    [
        "http://identity.example.com/",
        "https://user:password@identity.example.com/",
        "https://identity.example.com/#fragment",
        "https://iden tity.example.com/",
        "https://identity.example.com/\nkeys",
    ],
)
def test_identity_configuration_rejects_insecure_or_credential_bearing_urls(name, url):
    with pytest.raises(ValidationError):
        AppConfig(**config_kwargs(**{name: url}))
