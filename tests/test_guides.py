"""Verify the one public integration without sending a request."""
from pathlib import Path
import html
import json
import re
from urllib.parse import unquote
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]
PATH = "/simples/{SUA_API_KEY}/{CNPJ_OU_CPF_A_SER_PESQUISADO}"
SPEC = yaml.safe_load((ROOT / "swagger.yaml").read_text(encoding="utf-8"))


class ConsultaSimples(unittest.TestCase):
    def test_operation(self):
        self.assertEqual(set(SPEC), {"openapi", "servers", "info", "paths", "components"})
        self.assertEqual(SPEC["servers"], [{"url": "https://irql.credithub.com.br"}])
        self.assertEqual(list(SPEC["paths"]), [PATH])
        self.assertEqual(list(SPEC["paths"][PATH]), ["get"])
        operation = SPEC["paths"][PATH]["get"]
        self.assertNotIn("callbacks", operation)
        self.assertEqual({p["name"] for p in operation["parameters"] if p["in"] == "path" and p["required"]},
                         {"SUA_API_KEY", "CNPJ_OU_CPF_A_SER_PESQUISADO"})
        self.assertIn("application/json", operation["responses"]["200"]["content"])

    def test_public_documents(self):
        guides = {p.name for p in ROOT.iterdir() if p.suffix.lower() == ".md"}
        self.assertEqual(guides, {"README.md", "FAQ.md"})
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("GET " + PATH, readme)
        for host in ("docs", "irql", "www"):
            self.assertIn(f"(https://{host}.credithub.com.br/openapi.json)", readme)
        for name in guides | {"swagger.yaml"}:
            text = (ROOT / name).read_text(encoding="utf-8")
            self.check_public_text(text, name)
        self.check_public_text(json.dumps(SPEC, ensure_ascii=False), "parsed YAML")

    def check_public_text(self, text, name):
        # Examine the decoded document too. Avoid reproducing rejected text in public CI logs.
        forbidden = re.compile(r"select|bpql|(?:from|into)\s+['\x22]|x-credithub-|/mcp\b|/graphql|/swagger\.json", re.I)
        for _ in range(3):
            if forbidden.search(text) or re.search(r"(?<!\d)\d{11}(?:\d{3})?(?!\d)", text):
                self.fail(f"Unexpected content in {name}")
            text = html.unescape(unquote(text))

    def test_rejects_encoded_keywords(self):
        for text in ("%53e%4Cect", "%2553e%254Cect", "&#83;eLeCt"):
            with self.assertRaises(AssertionError):
                self.check_public_text(text, "test")


if __name__ == "__main__":
    unittest.main()
