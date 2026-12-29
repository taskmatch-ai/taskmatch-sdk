"""Try the TaskMatch translation checker as a local LangChain tool.

Install langchain-core==1.9.8 in a fresh Python 3.11+ virtual environment.
Run python langchain_review.py or python -m unittest -v langchain_review.
"""

import json
import unittest

from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langsmith import tracing_context
from pydantic import ValidationError

from review_agent import execute_task


@tool
def check_translation(source: str, target: str) -> dict:
    """Compare {name} style placeholders in a source text and a translation.

    Return missing and extra fields and whether review is needed.
    This checks structure only. It cannot certify linguistic accuracy.
    """
    return execute_task({"input_data": {"source": source, "target": target}})


SOURCE = "Hi {name}, order {order_id} is ready."
INCOMPLETE = "Bonjour {name}, la commande est prête."
COMPLETE = "La commande {order_id} est prête, {name}."


def sample_call(target: str, call_id: str) -> ToolMessage:
    """Simulate the tool call a chat model would normally provide."""
    with tracing_context(enabled=False):
        return check_translation.invoke({
            "type": "tool_call",
            "id": call_id,
            "name": check_translation.name,
            "args": {"source": SOURCE, "target": target},
        })


class TranslationToolTests(unittest.TestCase):
    def test_missing_field(self):
        message = sample_call(INCOMPLETE, "missing")
        self.assertIsInstance(message, ToolMessage)
        self.assertEqual(message.tool_call_id, "missing")
        result = json.loads(message.content)
        self.assertTrue(result["needs_review"])
        self.assertEqual(result["missing"], ["order_id"])

    def test_reordering_and_independent_call_ids(self):
        first = sample_call(INCOMPLETE, "first")
        second = sample_call(COMPLETE, "second")
        self.assertEqual((first.tool_call_id, second.tool_call_id), ("first", "second"))
        self.assertFalse(json.loads(second.content)["needs_review"])
        self.assertTrue(json.loads(first.content)["needs_review"])

    def test_duplicate_field(self):
        message = sample_call(COMPLETE + " {name}", "duplicate")
        self.assertEqual(json.loads(message.content)["extra"], ["name"])

    def test_missing_argument(self):
        with tracing_context(enabled=False), self.assertRaises(ValidationError):
            check_translation.invoke({"source": SOURCE})

    def test_unsupported_field_syntax(self):
        with self.assertRaisesRegex(ValueError, "Unsupported placeholder"):
            sample_call("Bonjour {user.name}", "unsupported")


if __name__ == "__main__":
    for call_id, text in [("before", INCOMPLETE), ("after", COMPLETE)]:
        reply = sample_call(text, call_id)
        print(reply.tool_call_id, json.loads(reply.content))
