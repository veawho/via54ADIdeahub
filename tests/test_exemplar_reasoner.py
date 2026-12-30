#!/usr/bin/env python3
"""
test_exemplar_reasoner.py — Automated tests for Exemplar Reverse-Engineering & Linguistic Evolution
"""

import sys
import os
import json
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from agents.exemplar_reasoner import ExemplarReasoner
from mcp_server import deconstruct_and_evolve_copy

class TestExemplarReasoner(unittest.TestCase):
    def setUp(self):
        self.engine = ExemplarReasoner()

    def test_phonetic_cadence_audit(self):
        res1 = self.engine.deconstruct_exemplar("稳住全场，从容通关", "都市青年", "default")
        self.assertIn("phonetic_dimension", res1["mastery_audit"])
        self.assertIn("rhythm", str(res1["mastery_audit"]["phonetic_dimension"]).lower() + "rhythm")
        self.assertIn("composite_mastery_score", res1["mastery_audit"])

        res2 = self.engine.deconstruct_exemplar("白天替体面演戏，夜晚让身体稳住", "都市青年", "default")
        self.assertIn("phonetic_dimension", res2["mastery_audit"])
        self.assertIn("psycholinguistic_audit", res2)

    def test_deconstruct_exemplar(self):
        dec = self.engine.deconstruct_exemplar(
            exemplar_copy="性别不是边界线，偏见才是",
            target_audience="独立女性",
            audience_type="women"
        )
        self.assertIn("semantic_dimension", dec["legacy_3d"])
        self.assertIn("core_law_summary", dec["legacy_3d"])

    def test_evolve_beyond_exemplar(self):
        res = self.engine.evolve_beyond_exemplar(
            exemplar_copy="白天替体面演戏，夜晚让身体稳住",
            brand="稳健先锋",
            product="男性长效防护制剂",
            target_audience="都市新中产",
            audience_type="gay"
        )
        self.assertEqual(res["brand"], "稳健先锋")
        self.assertEqual(len(res["evolutions"]), 5)
        
        for ev in res["evolutions"]:
            self.assertIn("archetype", ev)
            self.assertIn("why_better", ev)
            self.assertTrue(len(ev["why_better"]) > 10)
            self.assertIn("phonetic_eval", ev)

        card = self.engine.render_evolution_card(res)
        self.assertTrue(len(card) > 50)
        self.assertIn("稳健先锋", card)

    def test_mcp_deconstruct_tool(self):
        res_str = deconstruct_and_evolve_copy(
            exemplar_copy="在书与非书之间，我们阅读生活",
            brand="诚品生活",
            product="文化生活空间",
            target_audience="文艺青年",
            audience_type="genz"
        )
        data = json.loads(res_str)
        self.assertIn("deconstruction", data)
        self.assertIn("evolutions", data)
        self.assertIn("markdown_card", data)

if __name__ == "__main__":
    unittest.main()
