import unittest
from types import SimpleNamespace

from app import create_app


class FakeAssistant:
    def __init__(self):
        self.messages = []
        self.vector_store = SimpleNamespace(index=SimpleNamespace(ntotal=2800))

    def answer(self, message):
        self.messages.append(message)
        return {
            "answer": "The lab fee is Rs. 1,800 per semester.",
            "sources": [{"file": "circular_006.pdf", "page": 1}],
        }


class ChatApiTests(unittest.TestCase):
    def setUp(self):
        self.assistant = FakeAssistant()
        self.client = create_app(self.assistant).test_client()

    def test_health_reports_index_size(self):
        response = self.client.get("/api/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ready", "indexed_chunks": 2800})

    def test_chat_returns_answer_and_sources(self):
        response = self.client.post(
            "/api/chat",
            json={"message": "  What is the lab fee?  "},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json(),
            {
                "answer": "The lab fee is Rs. 1,800 per semester.",
                "sources": [{"file": "circular_006.pdf", "page": 1}],
            },
        )
        self.assertEqual(self.assistant.messages, ["What is the lab fee?"])

    def test_chat_rejects_empty_and_overlong_messages(self):
        empty_response = self.client.post("/api/chat", json={"message": "  "})
        long_response = self.client.post("/api/chat", json={"message": "a" * 2001})

        self.assertEqual(empty_response.status_code, 400)
        self.assertEqual(long_response.status_code, 400)
        self.assertEqual(self.assistant.messages, [])

    def test_chat_requires_json(self):
        response = self.client.post("/api/chat", data="message=hello")

        self.assertEqual(response.status_code, 415)
        self.assertIn("error", response.get_json())


if __name__ == "__main__":
    unittest.main()
