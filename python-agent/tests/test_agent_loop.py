from __future__ import annotations

import unittest

from python_agent.agent_loop import AgentLoop


class AgentLoopSelectionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.agent_loop = AgentLoop(planner=None, debugger_client=None)

    def test_extracts_multiple_names_before_class_clause(self) -> None:
        selections = self.agent_loop._extract_value_selection(
            "show name1 and name2 for class OrderService method processOrder"
        )

        self.assertEqual(
            selections,
            [
                {"name": "name1", "scope": "any"},
                {"name": "name2", "scope": "any"},
            ],
        )

    def test_extracts_multiple_variable_names_with_deduplication(self) -> None:
        selections = self.agent_loop._extract_value_selection(
            "show name1,name1,name3 variables for class OrderService method processOrder"
        )

        self.assertEqual(
            selections,
            [
                {"name": "name1", "scope": "variable"},
                {"name": "name3", "scope": "variable"},
            ],
        )

    def test_extracts_single_variable_wording(self) -> None:
        selections = self.agent_loop._extract_value_selection(
            "show totalPrice variable for class OrderService method processOrder"
        )

        self.assertEqual(
            selections,
            [
                {"name": "totalPrice", "scope": "variable"},
            ],
        )


if __name__ == "__main__":
    unittest.main()
