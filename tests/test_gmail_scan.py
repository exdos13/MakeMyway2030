import base64
import csv
import tempfile
import unittest
from pathlib import Path

from account_cleanup.gmail_scan import Candidate, find_signup_candidates, write_report


def encoded(text: str) -> str:
    return base64.urlsafe_b64encode(text.encode()).decode().rstrip("=")


def message(sender: str, subject: str, date: str, body: str = "") -> dict:
    return {
        "internalDate": date,
        "snippet": "",
        "payload": {
            "headers": [
                {"name": "From", "value": sender},
                {"name": "Subject", "value": subject},
            ],
            "mimeType": "text/plain",
            "body": {"data": encoded(body)},
        },
    }


class SignupCandidateTests(unittest.TestCase):
    def test_detects_signup_mail_and_aggregates_by_sender_domain(self):
        results = find_signup_candidates(
            [
                message("Welcome <hello@service.example>", "Welcome to Service", "1700000000000"),
                message("updates@service.example", "Confirm your email", "1710000000000"),
                message("friend@other.example", "Dinner tonight", "1720000000000"),
            ]
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].domain, "service.example")
        self.assertEqual(results[0].message_count, 2)
        self.assertEqual(results[0].example_subject, "Confirm your email")

    def test_detects_korean_signup_evidence_in_body(self):
        results = find_signup_candidates(
            [message("notify@korean.example", "안내", "1700000000000", "회원가입이 완료되었습니다")]
        )

        self.assertEqual([result.domain for result in results], ["korean.example"])

    def test_report_contains_only_candidate_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "nested" / "report.csv"
            write_report([Candidate("service.example", 1, "2024-01-01", "Welcome")], report)

            with report.open(encoding="utf-8", newline="") as file:
                rows = list(csv.reader(file))
            self.assertEqual(rows[0], ["site_domain", "signup_message_count", "latest_message_date", "latest_subject"])
            self.assertEqual(rows[1], ["service.example", "1", "2024-01-01", "Welcome"])


if __name__ == "__main__":
    unittest.main()
