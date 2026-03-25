from __future__ import annotations

import unittest

from python_agent.ollama_client import extract_json_object, format_http_error
from python_agent.protocol import decode_message, encode_message
from urllib.error import HTTPError
from io import BytesIO


class ProtocolTests(unittest.TestCase):
    def test_round_trip(self) -> None:
        payload = {"requestId": "1", "command": "ping"}
        encoded = encode_message(payload).decode("utf-8")
        self.assertEqual(decode_message(encoded.strip()), payload)

    def test_extract_json_object(self) -> None:
        payload = extract_json_object("text before {\"host\":\"127.0.0.1\",\"port\":5005} text after")
        self.assertEqual(payload["host"], "127.0.0.1")
        self.assertEqual(payload["port"], 5005)

    def test_format_http_error(self) -> None:
        error = HTTPError(
            url="http://127.0.0.1:11434/api/generate",
            code=502,
            msg="Bad Gateway",
            hdrs=None,
            fp=BytesIO(b'{"error":"model failed to load"}'),
        )
        message = format_http_error(error)
        self.assertIn("HTTP 502 Bad Gateway", message)
        self.assertIn("model failed to load", message)


if __name__ == "__main__":
    unittest.main()
