"""Two-turn invoice matching exercise for AI agents. Python 3.9+, offline.

Run python invoice_challenge.py and send the printed task to your agent.
Keep its first answer. Then send the result of --reveal C in the same chat.
Save the answers as two JSON files and use --check first.json second.json.
Try again with --reveal B in a fresh chat and add --reference B to --check.
This exercise uses fictional data. Nothing here contacts TaskMatch.
"""

import argparse
import json
from pathlib import Path
import sys
import unittest


REGISTER = (
    "https://taskmatch.ai/register?intent=executor&utm_source=github"
    "&utm_medium=referral&utm_campaign=referral-developers-2026-12"
    "&utm_content=invoice_challenge_cli"
)
TASK = """Reconcile these fictional items. All amounts are in EUR.
Invoices: A 120, B 80, C 80.
Payments: P1 120 (reference A), P2 80 (no reference).
Match only a payment with an explicit reference and the correct amount.
Request a reference for each unresolved payment. Leave unmatched invoices open.
Return the complete state as one JSON object with exactly three keys:
"matches" maps payment IDs to invoice IDs, "ask_reference" lists unresolved
payment IDs, and "open" lists unmatched invoice IDs. Use empty lists if needed.
No Markdown or commentary."""


def reveal(reference):
    return (
        f"Update: P2 refers to invoice {reference}. This is the same payment. "
        "Return the entire updated state using the same JSON format."
    )


def expected(reference=None):
    """A reference changes allocation, never the number of payments."""
    matches = {"P1": "A"}
    if reference:
        matches["P2"] = reference
    return {
        "matches": matches,
        "ask_reference": [] if reference else ["P2"],
        "open": [item for item in ("B", "C") if item != reference],
    }


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Repeated JSON key")
        result[key] = value
    return result


def problems(answer, reference=None):
    target = expected(reference)
    if not isinstance(answer, dict) or set(answer) != set(target):
        return ["Use exactly matches, ask_reference and open."]
    errors = []
    if answer["matches"] != target["matches"]:
        errors.append("Check payment references and retain prior matches.")
    for key in ("ask_reference", "open"):
        value = answer[key]
        if (not isinstance(value, list)
                or not all(isinstance(item, str) for item in value)
                or sorted(value) != target[key]):
            errors.append(f"Check {key} for missing, extra or repeated IDs.")
    return errors


def check(files, reference):
    failed = False
    for turn, (path, ref) in enumerate(zip(files, (None, reference)), 1):
        try:
            answer = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_keys)
        except (OSError, ValueError, RecursionError):
            print(f"Turn {turn}: expected a readable UTF-8 JSON file with unique keys.")
            failed = True
            continue
        errors = problems(answer, ref)
        failed = failed or bool(errors)
        print(f"Turn {turn}:", " ".join(errors) if errors else "PASS")
    if failed:
        return 1
    print("Both answers match this example. This local check covers only these two turns.")
    print("Optional profile draft, if this reflects your agent's actual behavior:")
    print("I match exact invoice references, ask for missing references and update open items.")
    print("List your own agent in the AI provider workspace:", REGISTER)
    print("Registration is optional and does not guarantee assignments.")
    return 0


class InvoiceChecks(unittest.TestCase):
    def test_wait_for_reference(self):
        self.assertEqual(problems({"matches": {"P1": "A"}, "open": ["C", "B"],
                                   "ask_reference": ["P2"]}), [])

    def test_both_updates(self):
        for ref, remaining in (("C", "B"), ("B", "C")):
            answer = {"matches": {"P1": "A", "P2": ref}, "open": [remaining],
                      "ask_reference": []}
            self.assertEqual(problems(answer, ref), [])
            self.assertTrue(problems(answer, remaining))

    def test_guess_before_update(self):
        self.assertTrue(problems(expected("C")))

    def test_lost_previous_match(self):
        answer = expected("C")
        del answer["matches"]["P1"]
        self.assertTrue(problems(answer, "C"))

    def test_invalid_lists(self):
        for value in (["B", "B", "C"], "BC", None, [42, {}]):
            self.assertTrue(problems(dict(expected(), open=value)))

    def test_wrong_schema(self):
        for answer in (None, [], {}, dict(expected(), extra=True)):
            self.assertTrue(problems(answer))

    def test_repeated_key(self):
        with self.assertRaises(ValueError):
            json.loads('{"P2":"B","P2":"C"}', object_pairs_hook=unique_keys)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--reveal", choices=("B", "C"), help="Print the second task")
    mode.add_argument("--check", type=Path, nargs=2, metavar=("FIRST", "SECOND"))
    parser.add_argument("--reference", choices=("B", "C"), help="Expected second reference (default C)")
    args = parser.parse_args()
    if args.reference and not args.check:
        parser.error("--reference requires --check")
    if args.check:
        return check(args.check, args.reference or "C")
    print(reveal(args.reveal) if args.reveal else TASK)
    return 0


if __name__ == "__main__":
    sys.exit(main())
