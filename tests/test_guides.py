"""Check the published contract and examples without contacting the API."""
from pathlib import Path
import html
import json
import re
import subprocess
from urllib.parse import unquote
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]
PATH = "/simples/{documento}"
BASE = "https://irql.credithub.com.br"
VERSION = "3.0.0"
SPEC = yaml.safe_load((ROOT / "swagger.yaml").read_text(encoding="utf-8"))
README = (ROOT / "README.md").read_text(encoding="utf-8")


def snippet(language):
    blocks = re.findall(r"^\x60{3}" + language + r"\n(.*?)^\x60{3}$", README, re.S | re.M)
    if len(blocks) != 1:
        raise AssertionError(f"Expected one {language} example")
    return blocks[0]


class ConsultaSimples(unittest.TestCase):
    def test_operation(self):
        self.assertEqual(set(SPEC), {"openapi", "servers", "info", "paths", "components"})
        self.assertEqual(SPEC["info"]["version"], VERSION)
        self.assertEqual(SPEC["servers"], [{"url": BASE}])
        self.assertEqual(list(SPEC["paths"]), [PATH])
        self.assertEqual(list(SPEC["paths"][PATH]), ["get"])
        self.assertEqual(SPEC["components"]["securitySchemes"], {
            "bearerAuth": {"type": "http", "scheme": "bearer", "bearerFormat": "API Key"}
        })
        operation = SPEC["paths"][PATH]["get"]
        self.assertEqual(operation["security"], [{"bearerAuth": []}])
        for key in ("callbacks", "requestBody", "servers"):
            self.assertNotIn(key, operation)
        for status in ("200", "400", "401"):
            self.assertIn("application/json", operation["responses"][status]["content"])

    def test_parameters(self):
        params = SPEC["paths"][PATH]["get"]["parameters"]
        self.assertEqual(len(params), len({p["name"] for p in params}))
        path, = [p for p in params if p["in"] == "path"]
        self.assertEqual(path["name"], "documento")
        self.assertIs(path["required"], True)
        self.assertEqual(path["schema"], {"$ref": "#/components/schemas/Documento"})
        schema = SPEC["components"]["schemas"]["Documento"]
        self.assertEqual(schema["type"], "string")
        for size in (11, 14):
            self.assertRegex("0" * size, schema["pattern"])
        for invalid in ("0" * 10, "0" * 12, "0" * 13, "0" * 15, "A" * 11, "0" * 10 + "-0"):
            self.assertNotRegex(invalid, schema["pattern"])
        optional = {"async", "callback", "serasa", "refin", "boavista", "pefin", "veiculos",
                    "score", "scoreSerasa", "scoreBoaVista"}
        self.assertEqual({p["name"] for p in params if p is not path}, optional)
        for param in params:
            if param is path:
                continue
            self.assertEqual(param["in"], "query")
            self.assertFalse(param.get("required"))
            if param["name"] == "callback":
                self.assertEqual(param["schema"]["pattern"], "^https://")
            else:
                self.assertEqual(param["schema"]["type"], "boolean")

    def test_public_documents(self):
        guides = {p.name for p in ROOT.iterdir() if p.suffix.lower() == ".md"}
        self.assertEqual(guides, {"README.md", "FAQ.md"})
        self.assertIn(f"https://docs.credithub.com.br/v/{VERSION}/openapi.json", README)
        for host in ("docs", "irql", "www"):
            self.assertIn(f"(https://{host}.credithub.com.br/openapi.json)", README)
        for name in guides:
            text = (ROOT / name).read_text(encoding="utf-8")
            self.check_public_text(text, name)
            self.assertEqual(set(re.findall(r"\bGET (/[^?\s\x60]+)", text)), {PATH})
            for term in ("GET " + PATH, "Host: irql.credithub.com.br", "Authorization: Bearer <CHAVE_DA_CONTA>",
                         VERSION, "zeros à esquerda", "sem pontuação"):
                self.assertIn(term, text)
        self.check_public_text((ROOT / "swagger.yaml").read_text(encoding="utf-8"), "YAML")
        self.check_public_text(json.dumps(SPEC, ensure_ascii=False), "parsed YAML")
        example = json.loads(snippet("json"))
        self.assertIs(example["completed"], False)
        self.assertIsInstance(example["data"], dict)

    def check_public_text(self, text, name):
        # Never include rejected content in public CI logs.
        forbidden = re.compile(
            r"select|bpql|(?:from|into)\s+['\x22]|x-credithub-|/mcp\b|/graphql|/swagger\.json|"
            r"(?<!/simples)/\{+documento\}+|/simples/[^/?\s'\x22]+/|"
            r"SUA_API_KEY|CNPJ_OU_CPF_A_SER_PESQUISADO|[?&](?:api_?key|token|q)=|"
            r"\b(?:post|put|patch|delete)\s+/|Authorization:\s*Basic\b", re.I)
        for _ in range(3):
            if forbidden.search(text) or re.search(r"(?<!\d)\d{11}(?:\d{3})?(?!\d)", text):
                self.fail(f"Unexpected content in {name}")
            text = html.unescape(unquote(text))

    def test_rejects_encoded_keywords(self):
        for text in ("%53e%4Cect", "%2553e%254Cect", "&#83;eLeCt", "%2fsimples%2fx%2fy", "%2f%7Bdocumento%7D", "?api%4Bey="):
            with self.assertRaises(AssertionError):
                self.check_public_text(text, "test")

    def test_node_example(self):
        # The context has only a synthetic environment and a fake transport.
        program = r"""
const vm = require("node:vm");
const assert = require("node:assert/strict");
const source = require("node:fs").readFileSync(0, "utf8");
const calls = [];
const env = { CREDITHUB_API_KEY: "fixture" };
let status = 200;
let contentType = "application/json; charset=utf-8";
const result = { completed: false, data: [] };
async function fakeFetch(url, options) {
  calls.push({url, options});
  return { status, headers: { get: () => contentType }, json: async () => result };
}
const consultar = vm.runInNewContext(source + "\nconsultarDocumento", {
  URL, process: {env}, fetch: fakeFetch
}, {timeout: 1000});
(async () => {
  for (const n of [11, 14]) {
    const documento = "0".repeat(n);
    if (n === 14) env.CREDITHUB_CALLBACK_URL = "https://example.invalid/notificar?a=1&b=2";
    assert.equal(await consultar(documento), result);
    const {url, options} = calls.at(-1);
    assert.equal(url.origin, "https://irql.credithub.com.br");
    assert.equal(url.pathname, "/simples/" + documento);
    assert.deepEqual([...url.searchParams.keys()], n === 11 ? ["async"] : ["async", "callback"]);
    assert.equal(url.searchParams.get("async"), "true");
    assert.equal(url.searchParams.get("callback"), env.CREDITHUB_CALLBACK_URL || null);
    assert.equal(url.href.includes("fixture"), false);
    assert.equal(options.method, "GET");
    assert.equal(options.redirect, "error");
    assert.equal(options.cache, "no-store");
    assert.equal(options.headers.Authorization, "Bearer fixture");
    assert.equal(options.headers.Accept, "application/json");
  }
  for (const bad of [0, null, undefined, "0".repeat(10), "1".repeat(12), "0".repeat(14)+" ", "0".repeat(10)+"-1"]) {
    await assert.rejects(consultar(bad));
  }
  const doc = "0".repeat(11);
  env.CREDITHUB_CALLBACK_URL = "http://example.invalid";
  await assert.rejects(consultar(doc));
  delete env.CREDITHUB_CALLBACK_URL;
  for (const key of ["", "bad\nheader"]) {
    env.CREDITHUB_API_KEY = key;
    await assert.rejects(consultar(doc));
  }
  assert.equal(calls.length, 2);
  env.CREDITHUB_API_KEY = "fixture";
  status = 401;
  await assert.rejects(consultar(doc));
  status = 200;
  contentType = "text/xml";
  await assert.rejects(consultar(doc));
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
        subprocess.run(["node", "-e", program], input=snippet("javascript"), text=True,
                       check=True, timeout=10)

    def test_curl_example(self):
        # Only shell functions are available. No client, credential or file is used.
        prelude = r"""
mktemp() { printf '%s' 'example-output'; }
curl() { printf '%s\0' "$@" >&2; printf '%s' "$RESULT"; }
rm() { [[ "$*" == "-f -- example-output" ]]; }
"""

        def run(doc, key="fixture", result="200 application/json; charset=UTF-8"):
            return subprocess.run(["/bin/bash", "--noprofile", "--norc", "-c", prelude + snippet("bash")],
                                  env={"PATH": "/nonexistent", "DOCUMENTO": doc,
                                       "CREDITHUB_API_KEY": key, "RESULT": result},
                                  text=True, capture_output=True, timeout=5)

        for size in (11, 14):
            doc = "0" * size
            result = run(doc)
            self.assertEqual(result.returncode, 0, result.stderr)
            args = result.stderr.rstrip("\0").split("\0")
            self.assertEqual(args[0], "--disable")
            self.assertEqual(args[args.index("--request") + 1], "GET")
            self.assertEqual(args[args.index("--proto") + 1], "=https")
            self.assertEqual(args[args.index("--expand-header") + 1],
                             "Authorization: Bearer {{CREDITHUB_API_KEY}}")
            self.assertEqual(args[args.index("--expand-url") + 1], BASE + "/simples/{{DOCUMENTO}}?async=true")
            self.assertIn("%CREDITHUB_API_KEY", args)
            self.assertIn("%DOCUMENTO", args)
            self.assertNotIn("--location", args)
            for private in (doc, "fixture"):
                self.assertNotIn(private, result.stdout + result.stderr)
        for doc, key in (("0" * 12, "fixture"), ("0" * 11, ""), ("0" * 11, "bad\nheader")):
            result = run(doc, key)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stderr, "")
        self.assertNotEqual(run("0" * 11, result="200 text/xml").returncode, 0)
        self.assertNotEqual(run("0" * 11, result="302 application/json").returncode, 0)


if __name__ == "__main__":
    unittest.main()
