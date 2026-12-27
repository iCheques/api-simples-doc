# Consulta Simples do CreditHub

Consulte um CPF ou CNPJ pelo seu servidor e receba os dados disponíveis em JSON. Para receber atualizações à medida que as fontes respondem, informe uma URL de notificação.

[Guia online](https://docs.credithub.com.br/) · [Especificação YAML](./swagger.yaml) · [Perguntas frequentes](./FAQ.md)

## Importar a Consulta Simples

Para configurar seu cliente de API, importe [o JSON de docs](https://docs.credithub.com.br/openapi.json). O arquivo também está disponível em [irql](https://irql.credithub.com.br/openapi.json) e [www](https://www.credithub.com.br/openapi.json). O download dispensa chave de API e não executa uma consulta.

Se sua integração precisa de uma versão fixa, consulte o [índice de versões e hashes SHA-256](https://docs.credithub.com.br/releases.json) e use o endereço da versão escolhida, como [2.0.0](https://docs.credithub.com.br/v/2.0.0/openapi.json).

## Fazer uma consulta

```http
GET /simples/{SUA_API_KEY}/{CNPJ_OU_CPF_A_SER_PESQUISADO} HTTP/1.1
Host: irql.credithub.com.br
Accept: application/json
```

Use HTTPS. Substitua `{SUA_API_KEY}` pela chave da sua conta e `{CNPJ_OU_CPF_A_SER_PESQUISADO}` por um CPF de 11 dígitos ou CNPJ numérico de 14 dígitos. Envie o documento como texto, sem pontuação, para preservar zeros à esquerda.

**A URL contém a chave e o documento.** Faça a chamada somente no servidor. Oculte o caminho e os parâmetros nos registros da aplicação, do proxy e das ferramentas de monitoramento. A chamada pode consumir a franquia ou gerar cobrança conforme o contrato.

## Receber atualizações

| Parâmetro opcional | Efeito |
| --- | --- |
| `async=true` | Retorna os dados disponíveis após a primeira tentativa de obter os protestos. As demais fontes podem continuar em segundo plano. |
| `callback` | URL HTTPS pública da sua organização para receber atualizações em JSON. Codifique o endereço como um único valor de parâmetro. |

### Exemplo no servidor com Node.js

Guarde a chave na variável de ambiente `CREDITHUB_API_KEY`. O exemplo usa um endereço fictício. Substitua-o pelo endereço do seu receptor antes de chamar a função.

```javascript
async function consultarDocumento(documento) {
  const chave = process.env.CREDITHUB_API_KEY;
  if (!chave) throw new Error("Configure a chave do CreditHub.");
  if (typeof documento !== "string" || !/^(?:[0-9]{11}|[0-9]{14})$/.test(documento)) {
    throw new Error("Informe um CPF ou CNPJ numérico sem máscara.");
  }

  const url = new URL(
    "/simples/" + encodeURIComponent(chave) + "/" + documento,
    "https://irql.credithub.com.br"
  );
  url.searchParams.set("async", "true");
  url.searchParams.set("callback", "https://integracao.example/credithub");

  const resposta = await fetch(url, {
    method: "GET",
    headers: { Accept: "application/json" },
    redirect: "error"
  });
  const tipo = resposta.headers.get("content-type") || "";
  if (!resposta.ok || !tipo.toLowerCase().includes("application/json")) {
    throw new Error("Confira o retorno do CreditHub. HTTP " + resposta.status);
  }
  return resposta.json();
}
```

Seu receptor pode receber vários envios por POST com JSON. Trate repetições sem duplicar registros e preserve os dados mais completos se uma atualização parcial chegar depois. Não inclua a chave da conta no endereço do receptor.

## Interpretar a resposta

Uma resposta inicial pode conter apenas parte dos dados.

```json
{
  "completed": false,
  "data": {
    "razaoSocial": "Empresa de exemplo",
    "receitaStatus": "ATIVA"
  }
}
```

Com `completed: false`, ainda há processamento pendente. Com `completed: true`, o processamento terminou, mas uma fonte pode ter falhado ou fornecido dados históricos. Confira os avisos e as datas antes de tomar decisões.

Os campos de `data` variam conforme o documento, o plano e a disponibilidade das fontes.

| Informação | Campos que podem aparecer |
| --- | --- |
| Cadastro da empresa | `cnpj`, `razaoSocial`, `nomeFantasia`, `dataAbertura`, `receitaStatus`, `dataReceitaStatus` |
| Atividade e composição | `cnae`, `cnaeDescricao`, `cnaesSecundarios`, `naturezaJuridica`, `porteEmpresa`, `capitalSocial`, `quadroSocietario` |
| Cadastro da pessoa física | `cpf`, `nome`, `status`, `statusData`, `participacoesEmpresas` |
| Contatos | `enderecos`, `telefones`, `telefonesMoveis`, `emails` |
| Ocorrências | `protestos`, `protestosFalha`, `ccf`, `dividas`, `quantidade_dividas`, `valor_total_dividas` |
| Processos judiciais | `processos`, `processosResumo` |

Um campo ausente não equivale a zero. Se a resposta indicar falha em uma fonte, trate a informação dessa fonte como indisponível.

Em caso de erro, confira o código HTTP e o `Content-Type` antes de interpretar o corpo. A API pode devolver um erro em XML. Consulte as [perguntas frequentes](./FAQ.md) para orientar a próxima tentativa.
