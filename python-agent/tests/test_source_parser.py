from __future__ import annotations

import tempfile
import textwrap
import unittest
from pathlib import Path

from python_agent.java_source_parser import parse_java_file


class JavaSourceParserTests(unittest.TestCase):
    def test_parse_java_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "Example.java"
            path.write_text(
                textwrap.dedent(
                    """
                    package com.example.demo;

                    public class Example {
                        public void run(String value) {
                            System.out.println(value);
                        }
                    }
                    """
                ),
                encoding="utf-8",
            )
            classes = parse_java_file(path)
            self.assertEqual(classes[0].fqcn, "com.example.demo.Example")
            self.assertEqual(classes[0].methods[0].name, "run")


if __name__ == "__main__":
    unittest.main()
