from compliance.rules_engine import ComplianceRulesEngine


COMPLIANT_DOC = """
1. GOVERNING LAW — governed by the laws of California.
2. CONFIDENTIALITY — all data is confidential.
3. TERMINATION — terminable with 30 days notice.
4. DISPUTE RESOLUTION — resolved via arbitration.
5. LIMITATION OF LIABILITY — liability capped at fees paid.
"""


class TestComplianceRulesEngine:
    def setup_method(self):
        self.engine = ComplianceRulesEngine()

    # --- Required clauses ---

    def test_all_clauses_present(self):
        violations = self.engine.check_required_clauses(COMPLIANT_DOC)
        assert violations == []

    def test_missing_governing_law(self):
        text = "Only confidentiality and termination here."
        violations = self.engine.check_required_clauses(text)
        names = " ".join(violations)
        assert "Governing Law" in names

    def test_missing_multiple_clauses(self):
        text = "This document has no legal clauses at all."
        violations = self.engine.check_required_clauses(text)
        assert len(violations) == 5  # all 5 required clauses missing

    def test_alternative_phrasing_choice_of_law(self):
        text = "This is governed by choice of law rules of NY."
        violations = self.engine.check_required_clauses(text)
        names = " ".join(violations)
        assert "Governing Law" not in names

    def test_alternative_phrasing_nda(self):
        text = "This NDA protects all shared information."
        violations = self.engine.check_required_clauses(text)
        names = " ".join(violations)
        assert "Confidentiality" not in names

    # --- Banned keywords ---

    def test_no_banned_keywords(self):
        violations = self.engine.check_banned_keywords(COMPLIANT_DOC)
        assert violations == []

    def test_detect_password(self):
        text = "Default password is admin123."
        violations = self.engine.check_banned_keywords(text)
        assert any("password" in v for v in violations)

    def test_detect_api_key(self):
        text = "Store the api_key in vault."
        violations = self.engine.check_banned_keywords(text)
        assert any("api_key" in v for v in violations)

    def test_detect_access_token(self):
        text = "Use the access_token for auth."
        violations = self.engine.check_banned_keywords(text)
        assert any("access_token" in v for v in violations)

    def test_detect_multiple_banned(self):
        text = "The password and api_key are stored here."
        violations = self.engine.check_banned_keywords(text)
        assert len(violations) >= 2

    # --- run_checks integration ---

    def test_run_checks_compliant(self):
        result = self.engine.run_checks(COMPLIANT_DOC)
        assert result["compliant"] is True
        assert result["violations"] == []

    def test_run_checks_noncompliant(self):
        text = "No clauses. The password is leaked."
        result = self.engine.run_checks(text)
        assert result["compliant"] is False
        assert len(result["violations"]) > 0
