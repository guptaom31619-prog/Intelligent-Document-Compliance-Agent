from compliance.pii_redactor import PIIRedactor


class TestPIIRedactor:
    def setup_method(self):
        self.redactor = PIIRedactor()

    def test_redact_email(self):
        text = "Contact us at admin@example.com for details."
        result = self.redactor.redact_emails(text)
        assert "admin@example.com" not in result
        assert "[REDACTED_EMAIL]" in result

    def test_redact_multiple_emails(self):
        text = "Send to a@b.com and c@d.org"
        result = self.redactor.redact_emails(text)
        assert result.count("[REDACTED_EMAIL]") == 2

    def test_redact_phone_standard(self):
        text = "Call 555-123-4567 now."
        result = self.redactor.redact_phone_numbers(text)
        assert "555-123-4567" not in result
        assert "[REDACTED_PHONE]" in result

    def test_redact_phone_parens(self):
        text = "Call (555) 123-4567 now."
        result = self.redactor.redact_phone_numbers(text)
        assert "[REDACTED_PHONE]" in result

    def test_redact_credit_card_dashed(self):
        text = "Card: 4111-1111-1111-1111 on file."
        result = self.redactor.redact_credit_cards(text)
        assert "4111-1111-1111-1111" not in result
        assert "[REDACTED_CREDIT_CARD]" in result

    def test_redact_credit_card_spaced(self):
        text = "Card: 4111 1111 1111 1111 on file."
        result = self.redactor.redact_credit_cards(text)
        assert "[REDACTED_CREDIT_CARD]" in result

    def test_redact_ssn_dashed(self):
        text = "SSN: 123-45-6789"
        result = self.redactor.redact_ssn(text)
        assert "123-45-6789" not in result
        assert "[REDACTED_SSN]" in result

    def test_redact_ssn_raw(self):
        text = "SSN: 123456789"
        result = self.redactor.redact_ssn(text)
        assert "[REDACTED_SSN]" in result

    def test_redact_all_combined(self):
        text = (
            "Email: test@co.com, Phone: 555-111-2222, "
            "SSN: 111-22-3333, Card: 4111-1111-1111-1111"
        )
        result = self.redactor.redact(text)
        assert "[REDACTED_EMAIL]" in result
        assert "[REDACTED_PHONE]" in result
        assert "[REDACTED_SSN]" in result
        assert "[REDACTED_CREDIT_CARD]" in result
        assert "test@co.com" not in result
        assert "555-111-2222" not in result
        assert "111-22-3333" not in result
        assert "4111-1111-1111-1111" not in result

    def test_no_pii_unchanged(self):
        text = "This document has no personal information."
        result = self.redactor.redact(text)
        assert result == text
