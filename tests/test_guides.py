"""Verify the one public integration without sending a request."""
from pathlib import Path
import re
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
        self.assertIn("GET " + PATH, (ROOT / "README.md").read_text(encoding="utf-8"))
        for name in guides | {"swagger.yaml"}:
            text = (ROOT / name).read_text(encoding="utf-8")
            self.assertNotRegex(text, r"(?i)\b(?:BPQL|FROM\s+['\x22]|INTO\s+['\x22])|x-credithub-|/mcp\b")
            self.assertNotRegex(text, r"\b\d{11}(?:\d{3})?\b")


if __name__ == "__main__":
    unittest.main()
