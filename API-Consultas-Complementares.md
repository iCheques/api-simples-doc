# Notícias, Empresas Similares e Histórico na Receita Federal

Depois de abrir uma Consulta Simples, escolha a informação que deseja acrescentar à análise. Cada complemento tem seu próprio comando BPQL e sua própria resposta. Os parâmetros `noticias=true`, `similares=true` e `historico=true` **não** ativam esses serviços na rota `/simples`.

| Quero consultar | Comando em `q` | Entrada | Retorno |
|---|---|---|---|
| [Notícias](#noticias) | `SELECT FROM 'NOTICIAS'.'CONSULTA'` | CNPJ da pesquisa | JSON |
| [Empresas Similares](#empresas-similares) | `SELECT FROM 'RECEITADADOSABERTOS'.'SIMILARES'` | CNPJ liberado na conta | XML |
| [Histórico na Receita Federal](#historico-na-receita-federal) | `SELECT FROM 'RFB'.'HISTORICO'` | CNPJ ou CPF e nome | XML |

[Consulta Simples em OpenAPI 3.1](https://docs.credithub.com.br/simples.json) · [Arquivo YAML](swagger.yaml) · [Guia inicial](README.md)

## Antes de enviar

Use **POST** para `https://irql.credithub.com.br/`. Os exemplos usam cURL com `--url-query` para codificar o comando na URL e `--data-urlencode` para enviar os campos no formulário. Cada bloco é independente. Para clientes HTTP sem `--url-query`, passe `q` na coleção de parâmetros de URL do cliente. Codifique apenas uma vez.

Carregue `CREDITHUB_API_KEY` a partir do gerenciador de segredos do seu servidor. Defina `CNPJ`, ou `CPF` e `NOME`, apenas com dados que sua organização tem autorização para consultar. Use texto e preserve zeros à esquerda. Não envie a chave pelo navegador, nem grave cabeçalhos de autorização e respostas nos logs.

Confirme a permissão da conta e o preço de cada operação antes de enviar. Abrir a Consulta Simples e solicitar o histórico cadastral podem gerar consumo. Em caso de falha de conexão, confira a operação antes de repeti-la.

<a id="noticias"></a>
## Notícias

Esta leitura recupera a pesquisa de notícias mais recente do **mesmo CNPJ e da mesma conta**. Para acompanhar uma pesquisa em andamento, reutilize seu identificador. Esta operação não inicia uma busca na imprensa.

```bash
curl --silent --show-error --fail-with-body \
  'https://irql.credithub.com.br/' \
  --header "Authorization: Bearer ${CREDITHUB_API_KEY:?}" \
  --url-query "q=SELECT FROM 'NOTICIAS'.'CONSULTA'" \
  --data-urlencode "documento=${CNPJ:?}"
```

| Campo | Quando enviar |
|---|---|
| `documento` | Sempre. Informe o CNPJ consultado. |
| `snapshotId` | Para recuperar uma execução específica. Copie o valor de `NOTICIAS.snapshotId` sem alterá-lo. |
| `ctime` | Para consultar um dia específico, no formato `AAAA-MM-DD`, pelo calendário de São Paulo. |

Se informar os dois filtros, eles devem apontar para a mesma pesquisa. Para acompanhar a execução, acrescente `--data-urlencode "snapshotId=${SNAPSHOT_ID:?}"` à chamada.

### Como interpretar a resposta

O trecho abaixo mostra o que a aplicação pode receber quando não há pesquisa registrada para os filtros.

```json
{
  "NOTICIAS": {
    "status": "nao_consultado",
    "snapshotId": null,
    "consultado_em": null,
    "agregado": { "resumo": null, "afirmacoes": [] },
    "evidencias": []
  }
}
```

| `NOTICIAS.status` | Interpretação e ação |
|---|---|
| `nao_consultado` | Nenhuma pesquisa corresponde aos filtros. Confira a conta, o documento e o dia. Para uma nova pesquisa use o fluxo de Notícias habilitado na conta. |
| `pendente` | A pesquisa está em andamento. Aguarde e releia o mesmo `snapshotId` com intervalos crescentes e limite de tentativas. |
| `concluido` | Confira o resumo e as evidências das afirmações. |
| `parcial` | Parte das fontes respondeu. Verifique `cobertura` antes de usar o resultado. |
| `sem_resultados` | A pesquisa ocorreu, mas não encontrou publicações no recorte consultado. |
| `inconclusivo` | O material disponível não permite atribuir uma afirmação à empresa com segurança. |
| `indisponivel` | A pesquisa não pôde ser concluída. Trate como dado indisponível. |

O resumo em `NOTICIAS.agregado.resumo` pode ser nulo. Cruze os `evidencia_ids` de cada afirmação com `NOTICIAS.evidencias` e confira a empresa, a data e o veículo. Guarde a referência da pesquisa para reabrir o mesmo resultado.

## Empresas Similares

Use esta consulta para comparar o estabelecimento com **até seis empresas ativas** de mesmo CNAE principal no município. A afinidade considera informações cadastrais disponíveis, como porte, bairro e atividades secundárias. A posição na lista não indica risco de crédito ou vínculo societário.

**Pré-requisito** — o CNPJ precisa estar liberado pela Consulta Simples na mesma conta. Se o acesso for negado, confirme a liberação e as permissões. Evite iniciar automaticamente uma nova Consulta Simples.

```bash
curl --silent --show-error --fail-with-body \
  'https://irql.credithub.com.br/' \
  --header "Authorization: Bearer ${CREDITHUB_API_KEY:?}" \
  --url-query "q=SELECT FROM 'RECEITADADOSABERTOS'.'SIMILARES'" \
  --data-urlencode "documento=${CNPJ:?}"
```

### Como ler as empresas

No XML, percorra `body/similares/empresa`. O trecho ilustrativo usa marcadores no lugar de identificadores reais.

```xml
<similares documento="CNPJ_CONSULTADO" cnae="0000000" municipio="Cidade" uf="SP">
  <empresa cnpj="CNPJ_SIMILAR" matriz="1" fantasia="Exemplo"
           capital="1250000" abertura="2020-01-15" afinidade="Porte|Bairro">Empresa de exemplo</empresa>
</similares>
```

| Local | Significado |
|---|---|
| `similares` | Atributos `documento`, `cnae`, `cnae_descricao`, `municipio` e `uf`, quando disponíveis. |
| Texto de `empresa` | Razão social. |
| `cnpj` e `matriz` | CNPJ do estabelecimento e indicador de matriz (`1`) ou filial (`2`). |
| `fantasia`, `porte`, `bairro`, `abertura` | Campos opcionais de perfil. |
| `capital` | Capital social em centavos **neste retorno**. No exemplo, `1250000` representa R$ 12.500,00. |
| `afinidade` | Até três motivos separados pelo caractere de barra vertical. |

Um elemento `similares` sem filhos pode indicar que não há candidatos ou que faltam dados para a comparação. Diferencie esse retorno de um erro de acesso ou de estabelecimento não encontrado.

<a id="historico-na-receita-federal"></a>
## Histórico na Receita Federal

Para uma empresa, acompanhe as mudanças de cadastro e a linha do tempo dos sócios. Para uma pessoa, consulte o histórico de participações informado pela fonte. Este serviço é independente do histórico de pesquisas realizadas pela sua conta.

| Campo | Empresa | Pessoa física |
|---|---|---|
| `documento` | CNPJ de 14 posições | CPF de 11 dígitos |
| `nome` | Omitir | Enviar o nome completo do titular junto com o CPF |

### Consulta por CNPJ

```bash
curl --silent --show-error --fail-with-body \
  'https://irql.credithub.com.br/' \
  --header "Authorization: Bearer ${CREDITHUB_API_KEY:?}" \
  --url-query "q=SELECT FROM 'RFB'.'HISTORICO'" \
  --data-urlencode "documento=${CNPJ:?}"
```

### Consulta por CPF

```bash
curl --silent --show-error --fail-with-body \
  'https://irql.credithub.com.br/' \
  --header "Authorization: Bearer ${CREDITHUB_API_KEY:?}" \
  --url-query "q=SELECT FROM 'RFB'.'HISTORICO'" \
  --data-urlencode "documento=${CPF:?}" \
  --data-urlencode "nome=${NOME:?}"
```

### Como ler o histórico

Procure `body/RFBHistorico`. Este trecho ilustra a estrutura quando a fonte não fornece registros para preencher a linha do tempo.

```xml
<RFBHistorico>
  <resumo totalEventos="0" totalSociosAtivos="0" totalExSocios="0"/>
  <sociosTimeline/>
  <eventos/>
  <snapshots/>
</RFBHistorico>
```

| Elemento | Como usar |
|---|---|
| `resumo` | Leia os totais e, quando presentes, a razão social, a situação e a competência da base. |
| `sociosTimeline/socio` | Acompanhe vínculos, qualificação e situação de cada participação. |
| `eventos/evento` | Ordene as mudanças por competência (`ym`). Confira `categoria`, `titulo` e os itens `alteracao`. |
| `snapshots/snapshot` | Compare as informações de cada período disponível. |

Uma sequência vazia ou um período sem registro não comprova ausência de mudanças. Preserve a competência da fonte junto com o dado.

## Tratamento de erros

Confira o status HTTP e o `Content-Type` antes de interpretar o corpo. Mesmo em Notícias, falhas podem chegar em XML. Verifique `header/exception` no envelope BPQL antes de ler `body`. Uma resposta com exceção não equivale a uma consulta válida sem ocorrências.

| Situação | Próximo passo |
|---|---|
| Credencial rejeitada | Confira o cabeçalho de autorização no servidor, sem registrar a chave. |
| Acesso negado | Confira o plano e, em Empresas Similares, a liberação do CNPJ na mesma conta. |
| Entrada inválida | Revise o documento, o nome para CPF ou os filtros da pesquisa. |
| Retorno parcial | Preserve os dados disponíveis e identifique a fonte pendente ou indisponível. |

[Voltar à Consulta Simples](README.md) · [Perguntas frequentes](FAQ.md) · [Histórico de protestos](PROTESTO.HISTORY.MD)
