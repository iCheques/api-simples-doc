"""Compare the integration guides with OpenAPI without contacting the API."""
import json
import re
import shlex
import unittest
from pathlib import Path
from xml.etree import ElementTree

import yaml

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
GUIDE = (ROOT / "API-Consultas-Complementares.md").read_text(encoding="utf-8")
SPEC = yaml.safe_load((ROOT / "swagger.yaml").read_text(encoding="utf-8"))
OPS = {q["name"]: q for q in SPEC["x-credithub-queries"]}
EXTRA = {"NOTICIAS.CONSULTA", "RECEITADADOSABERTOS.SIMILARES", "RFB.HISTORICO"}


def examples(text, language):
    fence = chr(96) * 3
    return re.findall(fence + language + "\n(.*?)" + fence, text, re.S)


class Guides(unittest.TestCase):
    def test_contract(self):
        self.assertIn("/simples/{SUA_API_KEY}/{CNPJ_OU_CPF_A_SER_PESQUISADO}", SPEC["paths"])
        self.assertIn("https://docs.credithub.com.br/simples.json", README)
        self.assertIn("YAML da versão " + SPEC["info"]["version"], README)
        self.assertEqual(len(OPS), SPEC["info"]["x-query-count"])
        commands = SPEC["paths"]["/"]["post"]["parameters"][0]["schema"]["enum"]
        self.assertCountEqual(commands, [q["query"] for q in OPS.values()])
        for name in EXTRA:
            op = OPS[name]
            self.assertIn(op["query"], GUIDE)
            key = "jsonSchema" if name == "NOTICIAS.CONSULTA" else "xmlSchema"
            self.assertIn(op["response"][key].split("/")[-1], SPEC["components"]["schemas"])

    def test_requests(self):
        by_query = {q["query"]: q for q in OPS.values()}
        checked = []
        # Treat the examples as text. Never run shell commands in the guide.
        for command in examples(README + GUIDE, "bash"):
            args = shlex.split(command.replace("\\\n", " "))
            self.assertEqual(args[0], "curl")
            self.assertIn("https://irql.credithub.com.br/", args)
            self.assertIn("Authorization: Bearer ${CREDITHUB_API_KEY:?}", args)
            query = args[args.index("--url-query") + 1]
            self.assertTrue(query.startswith("q="))
            op = by_query[query[2:]]
            fields = dict(args[i + 1].split("=", 1) for i, v in enumerate(args) if v == "--data-urlencode")
            self.assertLessEqual(set(op["inputSchema"]["required"]), set(fields))
            self.assertLessEqual(set(fields), set(op["inputSchema"]["properties"]))
            if fields.get("documento") == "${CPF:?}":
                self.assertEqual(fields.get("nome"), "${NOME:?}")
            checked.append(op["name"])
        self.assertCountEqual(checked, [*EXTRA, "RFB.HISTORICO", "CONSULTASIMPLES.DOCUMENT",
                                        "CONSULTASIMPLES.DIAGNOSTICO"])

    def test_response_examples(self):
        reply = json.loads(examples(GUIDE, "json")[0])
        self.assertEqual(reply["NOTICIAS"]["status"], "nao_consultado")
        parts = [ElementTree.fromstring(x) for x in examples(GUIDE, "xml")]
        self.assertEqual([part.tag for part in parts], ["similares", "RFBHistorico"])
        self.assertIsNotNone(parts[0].find("empresa"))
        self.assertIsNotNone(parts[1].find("eventos"))

    def test_guide_links(self):
        for path in re.findall(r"\]\(([^)]+)\)", README + GUIDE):
            if path.startswith(("https://", "mailto:", "#")):
                continue
            name, _, anchor = path.partition("#")
            self.assertTrue((ROOT / name).is_file(), name)
            if name == "API-Consultas-Complementares.md" and anchor:
                self.assertIn(anchor, {"noticias", "empresas-similares", "historico-na-receita-federal"})


if __name__ == "__main__":
    unittest.main()
