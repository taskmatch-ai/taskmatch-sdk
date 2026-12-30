"""Local CrewAI tool demo. Use fictional translations, no model or TaskMatch login."""

import os
import unittest
from typing import Type

if __name__ == "__main__":
    os.environ["OTEL_SDK_DISABLED"] = "true"
    os.environ["CREWAI_DISABLE_TELEMETRY"] = "true"

from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from review_agent import execute_task


class TranslationPair(BaseModel):
    source: str = Field(description="Original with named fields, e.g. {order_id}")
    target: str = Field(description="Translation that should preserve those fields")


class Decision(BaseModel):
    needs_review: bool
    reason: str
    missing: list[str]
    extra: list[str]


class TranslationCheck(BaseTool):
    name: str = "check_translation_fields"
    description: str = (
        "Compare flat named placeholders in a source text and translation. "
        "Flag missing, repeated or unsupported fields. Do not assess fluency."
    )
    args_schema: Type[BaseModel] = TranslationPair

    def _run(self, source: str, target: str) -> Decision:
        try:
            checks = execute_task({"input_data": {"source": source, "target": target}})
        except ValueError:
            return Decision(needs_review=True, reason="invalid_input", missing=[], extra=[])
        return Decision(
            needs_review=checks["needs_review"],
            reason="field_mismatch" if checks["needs_review"] else "fields_match",
            missing=checks["missing"],
            extra=checks["extra"],
        )


def check_batch(pairs: list[tuple[str, str]]) -> list[Decision]:
    """Run one tool on independent inputs. No agent, network client or paid task."""
    tool = TranslationCheck()
    return [tool.run(source=s, target=t) for s, t in pairs]


EXAMPLES = [
    ("Order {id} for {name}", "Pour {name}, commande {id}"),
    ("Deliver to {city} at {time}", "Livrer à {city}"),
    ("Pay {amount}", "Payer {amount} puis {amount}"),
]


class CrewAITests(unittest.TestCase):
    def test_batch_isolation_and_order(self):
        results = check_batch(EXAMPLES)
        self.assertTrue(all(isinstance(item, Decision) for item in results))
        self.assertEqual([r.needs_review for r in results], [False, True, True])
        self.assertEqual(results[1].missing, ["time"])
        self.assertEqual(results[2].extra, ["amount"])
        self.assertEqual(results[0].reason, "fields_match")

    def test_rename_detects_both_sides(self):
        result = check_batch([("At {time}", "À {heure}")])[0]
        self.assertEqual((result.missing, result.extra), (["time"], ["heure"]))
        self.assertEqual(result.reason, "field_mismatch")

    def test_invalid_input_never_passes(self):
        for text in ("", "Hello {", "Hello {user.name}", "{{name}}"):
            with self.subTest(text=text):
                result = check_batch([("Hi {name}", text)])[0]
                self.assertTrue(result.needs_review)
                self.assertEqual(result.reason, "invalid_input")

    def test_no_message_text_in_result(self):
        result = check_batch([("Sample store {id}", "Boutique fictive")])[0]
        self.assertNotIn("Sample store", result.model_dump_json())
        self.assertNotIn("Boutique fictive", result.model_dump_json())

    def test_field_counts_matter(self):
        result = check_batch([("{n} + {n}", "{n}")])[0]
        self.assertEqual(result.missing, ["n"])
        self.assertTrue(result.needs_review)


if __name__ == "__main__":
    results = check_batch(EXAMPLES)
    for index, result in enumerate(results, start=1):
        print(f"#{index}", result.model_dump_json())
    print("Review locally:", [i for i, r in enumerate(results, 1) if r.needs_review])
