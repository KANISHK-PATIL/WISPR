import unittest

from app.schemas import AnalysisEvent, AnalysisTerm, ExtractionPayload
from app.services.verification import verify_extraction


class VerificationTests(unittest.TestCase):
    def test_evidence_found_and_not_found(self):
        payload = ExtractionPayload(terms=[
            AnalysisTerm(kind="quality", evidence="fresh onions"),
            AnalysisTerm(kind="delivery", evidence="tomorrow"),
        ])
        result = verify_extraction(payload, "Please send fresh onions tomorrow.", "kg")
        self.assertTrue(result.terms[0].verified)
        self.assertTrue(result.terms[1].verified)
        missing = verify_extraction(ExtractionPayload(terms=[AnalysisTerm(kind="quality", evidence="organic")]), "fresh onions", "kg")
        self.assertFalse(missing.terms[0].verified)

    def test_native_digits_and_amount_absence(self):
        for text, amount in (("भाव ₹२२ प्रति किलो", 22), ("দাম ২৩ টাকা প্রতি কেজি", 23), ("விலை 24 ரூபாய் கிலோவுக்கு", 24), ("ధర 25 రూపాయలు కిలోకు", 25)):
            result = verify_extraction(ExtractionPayload(events=[AnalysisEvent(type="price_proposal", amount=amount, evidence=text)]), text, "kg")
            self.assertTrue(result.events[0].verified)
            self.assertEqual(result.events[0].unit, "kg")
        missing = verify_extraction(ExtractionPayload(events=[AnalysisEvent(type="price_proposal", amount=99, evidence="price proposal")]), "price proposal 22 rupees", "kg")
        self.assertFalse(missing.events[0].verified)

    def test_offer_amount_must_be_currency_marked_and_match_session_unit(self):
        quantity_not_price = "10 kg and 20 rupees per kg"
        result = verify_extraction(ExtractionPayload(events=[
            AnalysisEvent(type="price_proposal", amount=10, unit="kg", evidence=quantity_not_price),
        ]), quantity_not_price, "kg")
        self.assertFalse(result.events[0].verified)

        missing_basis = "I offer 20 rupees"
        result = verify_extraction(ExtractionPayload(events=[
            AnalysisEvent(type="price_proposal", amount=20, unit="kg", evidence=missing_basis),
        ]), missing_basis, "kg")
        self.assertFalse(result.events[0].verified)
        self.assertIn("ambiguous_price_basis", result.clarifications)

    def test_unit_mismatch_negative_amount_and_no_final_field(self):
        payload = ExtractionPayload(events=[
            AnalysisEvent(type="price_proposal", amount=22, unit="quintal", evidence="₹22 per quintal"),
            AnalysisEvent(type="price_proposal", amount=-2, evidence="₹-2"),
        ])
        result = verify_extraction(payload, "₹22 per quintal and ₹-2", "kg")
        self.assertEqual(len(result.events), 1)
        self.assertIn("unit_mismatch", result.clarifications)

    def test_missing_session_unit_only_verifies_explicit_evidence_unit(self):
        explicit = "I offer 22 rupees per kg."
        result = verify_extraction(ExtractionPayload(events=[
            AnalysisEvent(type="price_proposal", amount=22, unit="kg", evidence=explicit),
        ]), explicit, None)
        self.assertTrue(result.events[0].verified)
        self.assertEqual(result.events[0].unit, "kg")

        unknown_basis = "I offer 22 rupees."
        result = verify_extraction(ExtractionPayload(events=[
            AnalysisEvent(type="price_proposal", amount=22, unit=None, evidence=unknown_basis),
        ]), unknown_basis, None)
        self.assertFalse(result.events[0].verified)
        self.assertFalse(result.events[0].verified)
        self.assertNotIn("final", result.events[0].model_dump())


if __name__ == "__main__":
    unittest.main()
