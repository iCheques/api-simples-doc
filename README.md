# Consulta Simples do CreditHub

Consulte um CPF ou CNPJ pelo seu servidor com `GET /simples/{documento}`. A versão `3.0.0` usa autenticação Bearer. A consulta e os complementos podem consumir franquia ou gerar cobrança conforme o seu contrato.

[Guia online](https://docs.credithub.com.br/) · [Especificação YAML](./swagger.yaml) · [Perguntas frequentes](./FAQ.md)

## Configurar o cliente

Importe o [contrato OpenAPI](https://docs.credithub.com.br/openapi.json). Você também pode baixar o mesmo arquivo em [irql](https://irql.credithub.com.br/openapi.json) e [www](https://www.credithub.com.br/openapi.json). O download é público e não executa consultas.

Para fixar a versão da integração, use o [contrato 3.0.0](https://docs.credithub.com.br/v/3.0.0/openapi.json). O [índice de versões](https://docs.credithub.com.br/releases.json) inclui os hashes SHA-256 dos arquivos publicados.

## Fazer uma consulta

```http
GET /simples/{documento} HTTP/1.1
Host: irql.credithub.com.br
Authorization: Bearer <CHAVE_DA_CONTA>
Accept: application/json
```

Substitua `{documento}` pelo CPF de **11 dígitos** ou pelo CNPJ numérico de **14 dígitos**, sem pontuação e sem espaços. Trate o valor como texto para preservar os zeros à esquerda.

Envie sua chave somente no cabeçalho `Authorization`, com um espaço após `Bearer`. Use HTTPS a partir do servidor da sua integração. Se o cliente já adicionar o prefixo Bearer, preencha o campo de autenticação apenas com a chave. Oculte a credencial, o documento e os dados da resposta nos registros de acesso e de diagnóstico.

### Exemplo com curl

Use Bash e curl 8.3 ou superior. Configure as variáveis de ambiente `CREDITHUB_API_KEY` e `DOCUMENTO` no servidor. O curl lê os dois valores diretamente do ambiente, sem inseri-los na linha de comando. O exemplo grava a resposta em um arquivo privado e mostra apenas o caminho local. Remova o arquivo após o uso.

```bash
set +x
[[ ${CREDITHUB_API_KEY-} =~ ^[^[:space:][:cntrl:]]+$ ]] || exit 1
[[ ${DOCUMENTO-} =~ ^([0-9]{11}|[0-9]{14})$ ]] || exit 1

umask 077
arquivo=$(mktemp) || exit 1
if retorno=$(curl --disable --silent --show-error --fail \
  --proto '=https' --request GET \
  --variable '%CREDITHUB_API_KEY' --variable '%DOCUMENTO' \
  --expand-header 'Authorization: Bearer {{CREDITHUB_API_KEY}}' \
  --header 'Accept: application/json' \
  --expand-url 'https://irql.credithub.com.br/simples/{{DOCUMENTO}}?async=true' \
  --output "$arquivo" --write-out '%{http_code} %{content_type}') &&
  [[ $retorno == '200 application/json' || $retorno == '200 application/json;'* ]]; then
  printf 'Resposta salva em %s\n' "$arquivo"
else
  rm -f -- "$arquivo"
  exit 1
fi
```

### Exemplo com Node.js

Use uma versão do Node.js com `fetch` disponível. Guarde a chave em `CREDITHUB_API_KEY`. Para receber notificações, defina `CREDITHUB_CALLBACK_URL` com o endereço HTTPS do seu receptor. Deixe essa variável vazia se não precisar de notificações.

```javascript
async function consultarDocumento(documento) {
  const chave = process.env.CREDITHUB_API_KEY;
  if (!chave || /[\s\x00-\x1f\x7f]/.test(chave)) {
    throw new Error("Confira a chave do CreditHub.");
  }
  if (typeof documento !== "string" || !/^(?:[0-9]{11}|[0-9]{14})$/.test(documento)) {
    throw new Error("Informe um CPF ou CNPJ numérico sem pontuação.");
  }

  const url = new URL("/simples/" + documento, "https://irql.credithub.com.br");
  url.searchParams.set("async", "true");
  if (process.env.CREDITHUB_CALLBACK_URL) {
    const destino = new URL(process.env.CREDITHUB_CALLBACK_URL);
    if (destino.protocol !== "https:" || destino.username || destino.password || destino.hash) {
      throw new Error("Confira o endereço de notificação.");
    }
    url.searchParams.set("callback", destino.href);
  }

  const resposta = await fetch(url, {
    method: "GET",
    headers: { Authorization: "Bearer " + chave, Accept: "application/json" },
    redirect: "error",
    cache: "no-store"
  });
  const tipo = (resposta.headers.get("content-type") || "").split(";")[0].trim();
  if (resposta.status !== 200 || tipo.toLowerCase() !== "application/json") {
    throw new Error("Confira o retorno do CreditHub. HTTP " + resposta.status);
  }
  return resposta.json();
}
```

## Receber atualizações

Use somente os parâmetros opcionais descritos no [contrato](./swagger.yaml). Envie cada um no máximo uma vez na URL e deixe o corpo da requisição vazio. Informe o endereço de notificação sem codificação prévia ao exemplo de Node.js. A função usa `URLSearchParams` para codificar o endereço completo uma única vez.

| Parâmetro opcional | Efeito |
| --- | --- |
| `async=true` | Retorna os dados disponíveis após a primeira tentativa de obter os protestos. As demais fontes podem continuar em segundo plano. |
| `callback` | URL HTTPS pública da sua organização para receber atualizações em JSON. Codifique o endereço como um único valor de parâmetro. |

Seu receptor pode receber várias notificações para o mesmo documento. Trate repetições sem duplicar registros e preserve os dados mais completos se uma atualização parcial chegar depois. Mantenha a chave fora do endereço do receptor.

## Interpretar a resposta

Este trecho fictício ilustra uma resposta parcial. O campo `document` foi omitido do exemplo.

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

Confira o código HTTP e o `Content-Type` antes de interpretar o corpo. A ausência do cabeçalho de autorização ou um formato Bearer inválido gera HTTP 401 em JSON. Outros erros podem vir em XML. Consulte as [perguntas frequentes](./FAQ.md) para orientar a próxima tentativa.
