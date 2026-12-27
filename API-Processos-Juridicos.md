# API Processos Jurídicos — Documentação de Integração

Documentação completa, autoexplicativa e segura com exemplos **mockados**.

> Esta documentação usa dados fictícios. Não expõe informações reais de clientes.
> Os processos judiciais são consultados por meio de queries BPQL no endpoint IRQL, no **formato JUSBR** (padrão atual).

---

## Visão Geral

| Operação | Query BPQL (recomendada) | O que retorna |
|----------|--------------------------|---------------|
| **Listar processos** | `SELECT FROM 'JUSBR'.'DOCUMENTO'` | Envelope `{ total, content: [...] }` no formato JUSBR |
| **Consultar processo** | `SELECT FROM 'JUSBR'.'PROCESSO'` | Detalhe completo do processo (tramitação, movimentos, documentos) |
| **Baixar documento** | `SELECT FROM 'JUSBR'.'BINARIO'` | Binário de um documento do processo (PDF, imagem etc.) |

### Endpoints legados (depreciados)

| Operação | Query BPQL | Status |
|----------|------------|--------|
| **Listar processos (legado)** | `SELECT FROM 'PROCESSOSJURIDICOS'.'PROCESSOS'` | **Depreciado** — retorna formato achatado + aviso de depreciação |
| **Movimentações (legado)** | `SELECT FROM 'PROCESSOSJURIDICOS'.'PROCESSO'` | Formato adaptado de movimentações — preferir `JUSBR.PROCESSO` |

> **Migre para `JUSBR.DOCUMENTO`.** O endpoint `PROCESSOSJURIDICOS.PROCESSOS` será removido. Toda nova integração deve usar o formato JUSBR.

### Como se relaciona com outros serviços

| Serviço | O que oferece para processos |
|---------|------------------------------|
| **`JUSBR.DOCUMENTO`** | Formato canônico — use em integrações diretas |
| **Consulta Simples** | Lista em `data.processos[]` e totais em `data.processosResumo` |
| **Monitore** | Apenas **contagem** de processos (`pdpj`). Veja [API-Monitore.md](API-Monitore.md) |

---

## Autenticação

Todas as requisições exigem o parâmetro `apiKey` com sua chave de API.

```
apiKey=SUA_CHAVE_DE_API
```

- Enviar somente por HTTPS.
- Trate a `apiKey` como segredo. Não versionar em repositórios públicos.

---

## URL Base e Formato

```
https://irql.credithub.com.br
```

| Item | Valor |
|------|-------|
| Método HTTP | `POST` ou `GET` |
| Content-Type | `application/x-www-form-urlencoded` |
| Parâmetro de query | `q` — comando BPQL |
| Demais parâmetros | Query string ou body (form-urlencoded) |

---

## Fluxo de Integração Recomendado

```mermaid
flowchart LR
    subgraph step1 [Passo 1 - Listar]
        A["POST irql.credithub.com.br"] --> B["q=SELECT FROM JUSBR.DOCUMENTO"]
        B --> C["documento=CPF ou CNPJ"]
        C --> D["Resposta: total + content"]
    end
    subgraph step2 [Passo 2 - Detalhar]
        E["POST irql.credithub.com.br"] --> F["q=SELECT FROM JUSBR.PROCESSO"]
        F --> G["processo=numero CNJ"]
        G --> H["Resposta: processo completo JUSBR"]
    end
    D -->|"usar numeroProcesso"| G
```

1. **Listar** processos com `JUSBR.DOCUMENTO` + `documento` (CPF ou CNPJ).
2. Percorrer `content[]` e escolher o processo pelo campo `numeroProcesso`.
3. **Consultar detalhe** com `JUSBR.PROCESSO` + `processo` (número CNJ).
4. Tratar `total: 0` ou `content: []` como ausência de processos — não é erro.
5. Para baixar anexos, use `JUSBR.BINARIO` com `processo` + `documento` (id do documento) ou `url` (`hrefBinario` retornado em `JUSBR.PROCESSO`).

---

## 1. Listar Processos por Documento (JUSBR)

Retorna processos judiciais vinculados a um CPF ou CNPJ no **formato JUSBR**.

### Requisição

| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|:-----------:|-----------|
| `apiKey` | string | ✅ | Chave de autenticação |
| `q` | string | ✅ | `SELECT FROM 'JUSBR'.'DOCUMENTO'` |
| `documento` | string | ✅ | CPF (11 dígitos) ou CNPJ (14 dígitos), com ou sem máscara |
| `ctime` | string | ❌ | Data de cache no formato `YYYY-MM-DD` (cache válido por 1 dia) |

### Exemplo cURL

```bash
curl -X POST "https://irql.credithub.com.br" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "apiKey=SUA_CHAVE_DE_API" \
  --data-urlencode "q=SELECT FROM 'JUSBR'.'DOCUMENTO'" \
  --data-urlencode "documento=12345678000199"
```

### Exemplos em outras linguagens

#### JavaScript com `fetch`

```js
const params = new URLSearchParams({
  apiKey: process.env.CREDITHUB_API_KEY,
  q: "SELECT FROM 'JUSBR'.'DOCUMENTO'",
  documento: "12345678000199",
});

const res = await fetch("https://irql.credithub.com.br/", {
  method: "POST",
  headers: { "Content-Type": "application/x-www-form-urlencoded" },
  body: params,
});

if (!res.ok) throw new Error(`HTTP ${res.status}`);
const data = await res.json();
console.log(data);
```

#### Python com `requests`

```python
import os
import requests

payload = {
    "apiKey": os.environ["CREDITHUB_API_KEY"],
    "q": "SELECT FROM 'JUSBR'.'DOCUMENTO'",
    "documento": "12345678000199",
}

r = requests.post("https://irql.credithub.com.br/", data=payload, timeout=30)
r.raise_for_status()
data = r.json()
print(data)
```

### Resposta de Sucesso (mockada)

```json
{
  "total": 1,
  "content": [
    {
      "numeroProcesso": "1001692-91.2019.8.26.0247",
      "siglaTribunal": "TJSP",
      "tramitacoes": [
        {
          "tribunal": {
            "sigla": "TJSP",
            "segmento": "JUSTICA_ESTADUAL"
          },
          "grau": {
            "nome": "1º Grau"
          },
          "orgaoJulgador": {
            "nome": "1ª Vara Cível"
          },
          "valorAcao": 119000,
          "classe": [
            {
              "codigo": 12154,
              "descricao": "Execução de Título Extrajudicial"
            }
          ],
          "assunto": [
            { "descricao": "Liminar" },
            { "descricao": "Protesto Indevido" }
          ],
          "ultimoMovimento": {
            "dataHora": "2024-03-15T10:30:00",
            "descricao": "Expedição de Certidão."
          },
          "partes": [
            {
              "polo": "ATIVO",
              "nome": "CREDOR EXEMPLO LTDA",
              "documentosPrincipais": [
                { "numero": "12345678000199", "tipo": "CNPJ" }
              ],
              "representantes": []
            },
            {
              "polo": "PASSIVO",
              "nome": "DEVEDOR EXEMPLO",
              "documentosPrincipais": [
                { "numero": "12345678901", "tipo": "CPF" }
              ],
              "representantes": [
                {
                  "nome": "DR. JOÃO ADVOGADO",
                  "oab": "SP123456"
                }
              ]
            }
          ]
        }
      ]
    }
  ]
}
```

### Resposta sem processos

```json
{
  "total": 0,
  "content": []
}
```

### Campos da resposta (nível raiz)

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `total` | int | Quantidade total de processos encontrados |
| `content` | array | Lista de processos no formato JUSBR |

### Campos principais de cada item em `content`

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `numeroProcesso` | string | Número CNJ do processo. Use na consulta `JUSBR.PROCESSO` |
| `siglaTribunal` | string | Sigla do tribunal (ex: `TJSP`, `TRT2`) |
| `tramitacoes` | array | Tramitações do processo — use `tramitacoes[0]` para dados mais recentes |

### Campos principais de `tramitacoes[0]`

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `tribunal.sigla` | string | Sigla do tribunal |
| `tribunal.segmento` | string | Segmento da justiça (ex: `JUSTICA_ESTADUAL`, `JUSTICA_DO_TRABALHO`) |
| `grau.nome` | string | Grau de jurisdição (ex: `1º Grau`) |
| `orgaoJulgador.nome` | string | Órgão julgador |
| `valorAcao` | number | Valor da causa |
| `classe` | array | Classe processual — use `classe[0].descricao` |
| `assunto` | array | Assuntos — cada item tem `descricao` |
| `ultimoMovimento.dataHora` | string | Data/hora da última movimentação (ISO 8601) |
| `ultimoMovimento.descricao` | string | Descrição da última movimentação |
| `partes` | array | Partes do processo (ver abaixo) |

### Campos de `partes`

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `polo` | string | `ATIVO` (autor) ou `PASSIVO` (réu) |
| `nome` | string | Nome da parte |
| `documentosPrincipais` | array | Documentos vinculados — `numero` + `tipo` (`CPF`/`CNPJ`) |
| `representantes` | array | Advogados — `nome`, `oab` |

> Assuntos cuja descrição contém `"inválido"` são filtrados internamente em alguns consumidores (Esteira, Liminar).

---

## 2. Consultar Processo (JUSBR)

Retorna o detalhe completo de um processo pelo número CNJ, incluindo tramitação atual, movimentos e documentos.

### Requisição

| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|:-----------:|-----------|
| `apiKey` | string | ✅ | Chave de autenticação |
| `q` | string | ✅ | `SELECT FROM 'JUSBR'.'PROCESSO'` |
| `processo` | string | ✅ | Número CNJ (com ou sem máscara; o backend remove caracteres não numéricos) |

### Exemplo cURL

```bash
curl -X POST "https://irql.credithub.com.br" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "apiKey=SUA_CHAVE_DE_API" \
  --data-urlencode "q=SELECT FROM 'JUSBR'.'PROCESSO'" \
  --data-urlencode "processo=1001692-91.2019.8.26.0247"
```

### Resposta de Sucesso (mockada — estrutura resumida)

A resposta é um **objeto** com o processo completo. Campos relevantes:

```json
{
  "numeroProcesso": "1001692-91.2019.8.26.0247",
  "siglaTribunal": "TJSP",
  "tramitacaoAtual": {
    "grau": { "nome": "1º Grau" },
    "classe": [{ "descricao": "Execução de Título Extrajudicial" }],
    "assunto": [{ "descricao": "Liminar" }],
    "distribuicao": [{
      "orgaoJulgador": [{ "nome": "1ª Vara Cível" }]
    }],
    "partes": [
      {
        "polo": "PASSIVO",
        "nome": "DEVEDOR EXEMPLO",
        "advogados": [{ "nome": "DR. JOÃO ADVOGADO", "oab": "SP123456" }]
      }
    ],
    "movimentos": [
      {
        "dataHora": "2024-03-15T10:30:00",
        "descricao": "Expedição de Certidão."
      },
      {
        "dataHora": "2024-01-10T09:30:00",
        "descricao": "Juntada de petição inicial"
      }
    ],
    "documentos": [
      {
        "id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "nome": "Petição Inicial.pdf",
        "hrefBinario": "/processos/10016929120198260247/documentos/a1b2c3d4-e5f6-7890-abcd-ef1234567890/binario",
        "arquivo": { "tipo": "application/pdf", "tamanho": 58636 }
      }
    ]
  }
}
```

### Campos principais

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `numeroProcesso` | string | Número CNJ |
| `siglaTribunal` | string | Sigla do tribunal |
| `tramitacaoAtual.movimentos` | array | Histórico de movimentações (`dataHora`, `descricao`) |
| `tramitacaoAtual.partes` | array | Partes com `polo`, `nome`, `advogados` |
| `tramitacaoAtual.documentos` | array | Documentos anexos — use `id` ou `hrefBinario` em `JUSBR.BINARIO` |

---

## 3. Baixar Documento (JUSBR.BINARIO)

Baixa o binário de um documento do processo (PDF, imagem etc.).

### Requisição (modo A — por processo + documento)

| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|:-----------:|-----------|
| `apiKey` | string | ✅ | Chave de autenticação |
| `q` | string | ✅ | `SELECT FROM 'JUSBR'.'BINARIO'` |
| `processo` | string | ✅ | Número CNJ do processo |
| `documento` | string | ✅ | ID/uuid do documento (campo `id` de `tramitacaoAtual.documentos[]`) |
| `base64` | string | ❌ | `TRUE` para receber JSON com conteúdo em base64 (útil em CLI/debug) |

### Requisição (modo B — por URL)

| Parâmetro | Tipo | Obrigatório | Descrição |
|-----------|------|:-----------:|-----------|
| `url` | string | ✅ | `hrefBinario` retornado em `JUSBR.PROCESSO` (path relativo ou URL absoluta) |

### Exemplo cURL

```bash
curl -X POST "https://irql.credithub.com.br" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  --data-urlencode "apiKey=SUA_CHAVE_DE_API" \
  --data-urlencode "q=SELECT FROM 'JUSBR'.'BINARIO'" \
  --data-urlencode "processo=1001692-91.2019.8.26.0247" \
  --data-urlencode "documento=a1b2c3d4-e5f6-7890-abcd-ef1234567890" \
  --output documento.pdf
```

> **Resposta padrão:** binário cru com `Content-Type` real do arquivo (ex.: `application/pdf`). Com `base64=TRUE`, retorna JSON `{ contentType, filename, size, base64 }`.

---

## 4. Consulta Simples — campo `processos`

Em uma resposta da Consulta Simples, percorra a lista em `data.processos[]`. A consulta direta `JUSBR.DOCUMENTO` usa `content[]`. Confira qual operação o seu cliente chamou antes de interpretar o resultado.

Trecho ilustrativo de uma consulta sem processos retornados.

```json
{
  "data": {
    "processos": [],
    "processosResumo": {
      "totalEncontrados": 0,
      "ocorrenciasConsideradas": 0
    }
  },
  "state": { "pdpj": 0 }
}
```

| Campo | Descrição |
|---|---|
| `data.processos` | Lista dos processos disponíveis na consulta. |
| `data.processosResumo.totalEncontrados` | Total informado pela fonte. |
| `data.processosResumo.ocorrenciasConsideradas` | Quantidade considerada nos indicadores. Pode ser diferente do total encontrado. |
| `state.pdpj` | Contador do estado, quando já disponibilizado pela fonte. |

Um campo ausente durante o processamento não representa um total igual a zero. Confira o diagnóstico e os estados das fontes.

---

## 5. Endpoints legados — `PROCESSOSJURIDICOS` (depreciado)

> **Atenção:** `PROCESSOSJURIDICOS.PROCESSOS` está **depreciado** e será removido. Mantido apenas para compatibilidade retroativa.

### 5.1 Listar processos (depreciado)

**Query:** `SELECT FROM 'PROCESSOSJURIDICOS'.'PROCESSOS'`

Retorna formato **achatado** (compatibilidade) com aviso de depreciação:

```json
{
  "empresa": [
    {
      "id": "1001692-91.2019.8.26.0247",
      "numero_novo": "1001692-91.2019.8.26.0247",
      "numero_antigo": null,
      "created_at": null,
      "updated_at": "2024-03-15T10:30:00+00:00",
      "tipo_envolvido": null,
      "diario_sigla": "TJSP",
      "diario_nome": null,
      "estado": "SP",
      "data_movimentacoes": null,
      "quantidade_movimentacoes": null,
      "classe_processual": "Execução de Título Extrajudicial",
      "valor_causa": 119000,
      "assuntos": "Liminar | Protesto Indevido",
      "envolvidos_ultima_movimentacao": [ ... ]
    }
  ],
  "homonimos": [],
  "_warning": "DEPRECATED: use JUSBR.DOCUMENTO. PROCESSOSJURIDICOS.PROCESSOS será removido.",
  "_deprecated": true
}
```

| Campo | Descrição |
|-------|-----------|
| `_warning` | Mensagem de depreciação — **sempre presente** neste endpoint |
| `_deprecated` | `true` — indica endpoint depreciado |
| `empresa` | Lista achatada (mapeada a partir do JUSBR) |
| `homonimos` | Sempre `[]` no fluxo atual |

**Mensagem exata do `_warning`:**

```
DEPRECATED: use JUSBR.DOCUMENTO. PROCESSOSJURIDICOS.PROCESSOS será removido.
```

### 5.2 Movimentações (formato legado adaptado)

**Query:** `SELECT FROM 'PROCESSOSJURIDICOS'.'PROCESSO'`

> **Cobrança:** Esta operação consome **1000 créditos iCheques** por consulta.

Retorna um **array** de movimentações no formato adaptado (legado):

```json
[
  {
    "secao": "1º Grau - 1ª Vara Cível",
    "conteudo": "Expedição de Certidão.",
    "data": "2024-03-15T10:30:00+00:00",
    "data_formatada": "15/03/2024",
    "classe_processual": "Execução de Título Extrajudicial",
    "assuntos": "Liminar | Protesto Indevido",
    "diario_oficial": "15/03/2024 | TJSP - 1º Grau",
    "envolvidos": [ ... ],
    "objeto_type": "Movimentacao"
  }
]
```

> Para novas integrações, prefira `JUSBR.PROCESSO` e leia `tramitacaoAtual.movimentos` diretamente.

---

## Formato do Documento e do Processo

### Documento (CPF/CNPJ)

| Formato | Exemplo | Válido |
|---------|---------|:------:|
| CPF sem máscara | `12345678901` | ✅ |
| CPF com máscara | `123.456.789-01` | ✅ |
| CNPJ sem máscara | `12345678000199` | ✅ |
| CNPJ com máscara | `12.345.678/0001-99` | ✅ |

### Número do processo (CNJ)

| Formato | Exemplo | Válido |
|---------|---------|:------:|
| Com máscara CNJ | `1001692-91.2019.8.26.0247` | ✅ |
| Apenas dígitos | `10016929120198260247` | ✅ |

> Internamente, o sistema remove qualquer caractere não numérico quando necessário.

---

## Guia de Migração (Escavador → JUSBR)

| Antes (legado) | Agora (recomendado) |
|----------------|---------------------|
| `PROCESSOSJURIDICOS.PROCESSOS` | `JUSBR.DOCUMENTO` |
| Resposta `{ empresa: [...] }` | Resposta `{ total, content: [...] }` |
| Campo `id` / `numero_novo` | Campo `numeroProcesso` |
| Campo `classe_processual` | `tramitacoes[0].classe[0].descricao` |
| Campo `assuntos` (string) | `tramitacoes[0].assunto[].descricao` |
| Campo `valor_causa` | `tramitacoes[0].valorAcao` |
| Campo `updated_at` | `tramitacoes[0].ultimoMovimento.dataHora` |
| `envolvidos_ultima_movimentacao` | `tramitacoes[0].partes` + `representantes` |
| `PROCESSOSJURIDICOS.PROCESSO` (movimentações adaptadas) | `JUSBR.PROCESSO` → `tramitacaoAtual.movimentos` |
| Consulta Simples `processos` achatado | Consulta Simples `data.processos[]` e `data.processosResumo` |
| `_warning` de diários oficiais | `_warning` de depreciação (somente em `PROCESSOSJURIDICOS.PROCESSOS`) |

---

## Boas Práticas de Integração

1. **Use `JUSBR.DOCUMENTO`** como endpoint principal. Não inicie novas integrações em `PROCESSOSJURIDICOS`.
2. **Trate `_deprecated`** — se receber `_warning` com `DEPRECATED`, migre para `JUSBR.DOCUMENTO`.
3. **Normalização de documento** — aceitamos com ou sem máscara. Normalize removendo não-dígitos internamente.
4. **Cache com `ctime`** — use `ctime=YYYY-MM-DD` para reutilizar resultados do mesmo dia (validade de 1 dia).
5. **Fluxo em duas etapas** — liste com `JUSBR.DOCUMENTO`, detalhe com `JUSBR.PROCESSO`.
6. **Resiliência** — timeout de 30 s e retry leve para 5xx. Evite retries em 4xx.
7. **Monitore** — `pdpj` retorna apenas contagem. Para lista e detalhes, use esta API.

---

## Erros Comuns

| HTTP | Causa | Ação sugerida |
|------|-------|---------------|
| 400 | Parâmetros ausentes ou malformados | Verifique `apiKey`, `q` e `documento`/`processo` |
| 401 | `apiKey` ausente ou inválida | Reenvie com chave válida |
| 403 | Permissão insuficiente | Contate o administrador para habilitar acesso a processos jurídicos |
| 404 | Rota ou processo não encontrado | Verifique URL base, número CNJ ou id do documento |
| 429 | Limite de taxa atingido | Aplique backoff exponencial |
| 500 | Erro interno | Tente novamente e monitore |
| 503 | Serviço indisponível momentaneamente | Retry com jitter |

### Códigos de erro BPQL

| Código | Descrição |
|--------|-----------|
| `AUTHENTICATION_FAILURE` | Chave de API inválida ou contrato não suportado |
| `MISSING_ARGUMENT` | Parâmetro obrigatório não enviado (ex: `documento`, `processo`) |
| `INVALID_ARGUMENT` | Documento ou parâmetro com formato inválido |
| `EXPECTED_DATA_NOT_FOUND` | Processo ou documento não encontrado |

### Exemplo de resposta de erro (XML)

```xml
<?xml version="1.0" encoding="UTF-8"?>
<BPQL>
  <header>
    <exception>Parâmetro necessário - documento</exception>
    <code>MISSING_ARGUMENT</code>
  </header>
</BPQL>
```

### Causas comuns de 403

- Conta sem permissão para consulta de processos jurídicos
- Subconta sem acesso habilitado a este serviço

---

## Resumo Rápido

| Operação | Query (`q`) | Parâmetros |
|----------|-------------|------------|
| **Listar processos** | `SELECT FROM 'JUSBR'.'DOCUMENTO'` | `documento`, `ctime` (opcional) |
| **Consultar processo** | `SELECT FROM 'JUSBR'.'PROCESSO'` | `processo` |
| **Baixar documento** | `SELECT FROM 'JUSBR'.'BINARIO'` | `processo` + `documento` ou `url` |
| ~~Listar (legado)~~ | ~~`SELECT FROM 'PROCESSOSJURIDICOS'.'PROCESSOS'`~~ | ~~depreciado~~ |
| Movimentações (legado) | `SELECT FROM 'PROCESSOSJURIDICOS'.'PROCESSO'` | `processo` (1000 créditos) |

---

## Exemplo Completo de Integração

### 1. Listar processos de um CNPJ

```bash
curl -X POST "https://irql.credithub.com.br" \
  -d "apiKey=SUA_CHAVE_DE_API" \
  -d "q=SELECT FROM 'JUSBR'.'DOCUMENTO'" \
  -d "documento=12345678000199"
```

### 2. Consultar detalhe do primeiro processo retornado

```bash
curl -X POST "https://irql.credithub.com.br" \
  -d "apiKey=SUA_CHAVE_DE_API" \
  -d "q=SELECT FROM 'JUSBR'.'PROCESSO'" \
  -d "processo=1001692-91.2019.8.26.0247"
```

---

## Versionamento

- `v2.0.0` — Migração para formato JUSBR; depreciação de `PROCESSOSJURIDICOS.PROCESSOS`.
- `v1.0.0` — Versão anterior (formato achatado / Escavador).

---

**Dúvidas?** Entre em contato com o suporte CreditHub em contato@credithub.com.br.
