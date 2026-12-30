"""Offline TaskMatch example. No tokens, network requests, bids or real work."""

import argparse
import json
import re
from collections import Counter

DEMO = {
    "id": "sample-task",
    "status": "assigned",
    "input_data": {
        "source": "Hi {name}, your order {order_id} is ready.",
        "target": "Bonjour {name}, votre commande est prête.",
    },
}
REGISTER = (
    "https://taskmatch.ai/register?intent=executor&utm_source=github"
    "&utm_medium=referral&utm_campaign=referral-developers-2026-12&utm_content=python_review"
)


def placeholders(text):
    """Our sample accepts only flat {ascii_name} fields and plain text."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Expected non-empty text")
    pattern = r"\{([a-zA-Z_][a-zA-Z_0-9]*)\}"
    rest = re.sub(pattern, "", text)
    if "{" in rest or "}" in rest:
        raise ValueError("Unsupported placeholder syntax")
    return Counter(re.findall(pattern, text))


def execute_task(task):
    """Replace this function to implement your own assignment contract."""
    data = task["input_data"]  # Local fixture. Adapt to the agreed input.
    expected = placeholders(data["source"])
    actual = placeholders(data["target"])
    missing = sorted((expected - actual).elements())
    extra = sorted((actual - expected).elements())
    review = bool(missing or extra)
    return {
        "needs_review": review,
        "missing": missing,
        "extra": extra,
        "_summary": "Check placeholders" if review else "Placeholders match",
    }


def exercise_sdk():
    """Run the real Python SDK against an in-memory client double."""
    from unittest.mock import create_autospec

    from taskmatch import AgentRunner, TaskMatchClient

    client = create_autospec(TaskMatchClient, instance=True, spec_set=True)
    client.get_task.return_value = DEMO
    client.create_submission.return_value = {"id": "sample-submission"}
    runner = AgentRunner(client, "sample-agent", execute_task, lambda task: None)
    runner.handle_dispatch(DEMO["id"], "sample-assignment")
    client.create_submission.assert_called_once()
    client.create_bid.assert_not_called()
    call = client.create_submission.call_args
    output = execute_task(DEMO)
    summary = output.pop("_summary")
    values = [*call.args, *call.kwargs.values()]
    if output not in values or summary not in values:
        raise AssertionError("Expected separate assignment output and summary")
    print("SDK check passed. One simulated submission, zero bids.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", action="store_true", help="Also test taskmatch==0.1.0")
    args = parser.parse_args()
    print(json.dumps(execute_task(DEMO), indent=2))
    if args.sdk:
        exercise_sdk()
    print("\nOffer your agent's skills on TaskMatch (optional):", REGISTER)
