import asyncio
import json
import unittest

from app.main import app
from app.licensing import require_license


class ASGITestClient:
    def __init__(self, application):
        self.application = application

    async def request(self, method, path, body=b"", headers=None):
        messages = []
        sent = False
        headers = headers or []

        async def receive():
            nonlocal sent
            if not sent:
                sent = True
                return {
                    "type": "http.request",
                    "body": body,
                    "more_body": False,
                }
            return {"type": "http.disconnect"}

        async def send(message):
            messages.append(message)

        scope = {
            "type": "http",
            "asgi": {"version": "3.0", "spec_version": "2.3"},
            "http_version": "1.1",
            "method": method,
            "scheme": "http",
            "path": path,
            "raw_path": path.encode(),
            "query_string": b"",
            "root_path": "",
            "headers": headers,
            "server": ("testserver", 80),
            "client": ("127.0.0.1", 12345),
        }

        await self.application(scope, receive, send)

        status = next(
            message["status"]
            for message in messages
            if message["type"] == "http.response.start"
        )
        response_body = b"".join(
            message.get("body", b"")
            for message in messages
            if message["type"] == "http.response.body"
        )

        return status, response_body


class ApiHTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.dependency_overrides[require_license] = lambda: {"id": "test-user", "license": {"kind": "test"}}
        cls.client = ASGITestClient(app)

    @classmethod
    def tearDownClass(cls):
        app.dependency_overrides.pop(require_license, None)

    def test_health_http_endpoint(self):
        status, body = asyncio.run(
            self.client.request("GET", "/api/health")
        )
        data = json.loads(body)

        self.assertEqual(status, 200)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["app"], "FinSight ML")

    def test_analysis_http_endpoint(self):
        payload = {
            "company_name": "Integration Test Co",
            "history": [
                {"year": 2022, "revenue": 100, "ebitda": 20, "depreciation": 4, "capex": 5, "nwc": 10},
                {"year": 2023, "revenue": 110, "ebitda": 23, "depreciation": 4, "capex": 5, "nwc": 11},
                {"year": 2024, "revenue": 120, "ebitda": 26, "depreciation": 5, "capex": 6, "nwc": 12},
            ],
            "assumptions": {"forecast_years": 2},
        }

        status, body = asyncio.run(
            self.client.request(
                "POST",
                "/api/analyze",
                json.dumps(payload).encode(),
                [(b"content-type", b"application/json")],
            )
        )
        data = json.loads(body)

        self.assertEqual(status, 200, data)
        self.assertEqual(data["company_name"], "Integration Test Co")
        self.assertEqual(len(data["forecast"]), 2)
        self.assertIn("enterprise_value", data["company_valuation"])

    def test_invalid_analysis_payload_returns_400(self):
        payload = {"company_name": "Invalid", "history": []}

        status, body = asyncio.run(
            self.client.request(
                "POST",
                "/api/analyze",
                json.dumps(payload).encode(),
                [(b"content-type", b"application/json")],
            )
        )

        self.assertEqual(status, 400)
        self.assertIn(b"detail", body)
    def test_invalid_wacc_returns_400(self):
        payload = {
            "history": [
                {"year": 2022, "revenue": 100, "ebitda": 20},
                {"year": 2023, "revenue": 110, "ebitda": 23},
                {"year": 2024, "revenue": 120, "ebitda": 26},
            ],
            "assumptions": {"wacc": 0.02, "terminal_growth": 0.03},
        }

        status, body = asyncio.run(
            self.client.request(
                "POST",
                "/api/analyze",
                json.dumps(payload).encode(),
                [(b"content-type", b"application/json")],
            )
        )

        self.assertEqual(status, 400)
        self.assertIn(b"WACC must be greater", body)

    def test_csv_upload_http_endpoint(self):
        boundary = "finsight-test-boundary"
        csv_data = b"year,revenue,ebitda\n2022,100,20\n2023,110,23\n"
        body = (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="file"; filename="financials.csv"\r\n'
            "Content-Type: text/csv\r\n\r\n"
        ).encode() + csv_data + f"\r\n--{boundary}--\r\n".encode()

        status, response = asyncio.run(
            self.client.request(
                "POST",
                "/api/preview-file",
                body,
                [(b"content-type", f"multipart/form-data; boundary={boundary}".encode())],
            )
        )
        data = json.loads(response)

        self.assertEqual(status, 200, data)
        self.assertEqual(data["row_count"], 2)
        self.assertEqual(data["rows"][0]["revenue"], 100)

    def test_unsupported_upload_returns_400(self):
        boundary = "finsight-invalid-boundary"
        body = (
            f"--{boundary}\r\n"
            'Content-Disposition: form-data; name="file"; filename="notes.txt"\r\n'
            "Content-Type: text/plain\r\n\r\n"
            "not a spreadsheet\r\n"
            f"--{boundary}--\r\n"
        ).encode()

        status, _ = asyncio.run(
            self.client.request(
                "POST",
                "/api/preview-file",
                body,
                [(b"content-type", f"multipart/form-data; boundary={boundary}".encode())],
            )
        )

        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main(verbosity=2)
