import unittest

from app.schemas import AnalyzeMessageRequest


class OptionalTradingContextSchemaTests(unittest.TestCase):
    def request(self, session):
        return AnalyzeMessageRequest.model_validate({
            "messageId": "message-1",
            "speaker": "buyer",
            "text": "Hello",
            "sourceLanguageCode": "en-IN",
            "targetLanguageCode": "hi-IN",
            "session": session,
        })

    def test_context_fields_can_be_omitted_or_null(self):
        for session in ({}, {"product": None, "quantity": None, "unit": None}):
            with self.subTest(session=session):
                request = self.request(session)
                self.assertIsNone(request.session.product)
                self.assertIsNone(request.session.quantity)
                self.assertIsNone(request.session.unit)

    def test_partial_context_is_preserved_without_filling_unknown_values(self):
        product_only = self.request({"product": "Onions"}).session
        self.assertEqual(product_only.product, "Onions")
        self.assertIsNone(product_only.quantity)
        self.assertIsNone(product_only.unit)

        product_and_quantity = self.request({"product": "Onions", "quantity": 12.5}).session
        self.assertEqual(product_and_quantity.product, "Onions")
        self.assertEqual(product_and_quantity.quantity, 12.5)
        self.assertIsNone(product_and_quantity.unit)

    def test_populated_context_remains_valid(self):
        session = self.request({"product": "Onions", "quantity": 12.5, "unit": "kg"}).session
        self.assertEqual((session.product, session.quantity, session.unit), ("Onions", 12.5, "kg"))


if __name__ == "__main__":
    unittest.main()
