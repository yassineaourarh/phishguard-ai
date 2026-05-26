"""
Tests for the email safety guardrails (EmailSecurityValidator).

These tests document and enforce the "ethics by design" guarantees of the
project: every simulated email must carry a training disclaimer, may only
link to allow-listed training domains, and must never ask for real
credentials. The validator uses only the standard library, so these tests
run fast and need no external services.
"""
import pytest

from email_sender import EmailSecurityValidator


@pytest.fixture
def validator():
    return EmailSecurityValidator()


# ── Disclaimer requirement ─────────────────────────────────────────
def test_content_without_disclaimer_is_rejected(validator):
    # NB: we link to localhost on purpose. Using "training.local" here would
    # accidentally satisfy the disclaimer check, since the validator looks for
    # the substring "TRAINING" anywhere in subject+body (a known edge case).
    ok, issues = validator.validate_content(
        subject="Action requise",
        body='Cliquez ici: <a href="http://localhost/x">lien</a>',
    )
    assert ok is False
    assert any("disclaimer" in i.lower() for i in issues)


def test_content_with_disclaimer_and_safe_link_passes(validator):
    ok, issues = validator.validate_content(
        subject="[SIMULATION] Action requise",
        body='Exercice de FORMATION. Lien: <a href="http://training.local/x">ici</a>',
    )
    assert ok is True, issues


# ── Link domain allow-list ─────────────────────────────────────────
def test_external_domain_is_rejected(validator):
    ok, issues = validator.validate_content(
        subject="[SIMULATION]",
        body='FORMATION — <a href="http://evil-phishing.com/login">cliquez</a>',
    )
    assert ok is False
    assert any("non autorisé" in i.lower() for i in issues)


# ── Credential-harvesting patterns ─────────────────────────────────
@pytest.mark.parametrize(
    "dangerous_body",
    [
        "FORMATION: entrez votre mot de passe actuel ici http://training.local",
        "TRAINING: please enter your current password at http://training.local",
        "SIMULATION: indiquez votre numéro de carte http://training.local",
    ],
)
def test_credential_requests_are_rejected(validator, dangerous_body):
    ok, issues = validator.validate_content(subject="[SIMULATION]", body=dangerous_body)
    assert ok is False
    assert any("dangereux" in i.lower() for i in issues)


# ── Recipient format validation ────────────────────────────────────
def test_malformed_recipient_is_rejected(validator):
    ok, _ = validator.validate_recipient("not-an-email")
    assert ok is False


def test_valid_recipient_is_accepted(validator):
    ok, reason = validator.validate_recipient("alice@example.com")
    assert ok is True
    assert reason == "OK"
