# CreditHub · Consulta Simples de CPF e CNPJ

Consulte um documento, acompanhe as fontes em segundo plano e incorpore os resultados ao seu sistema. Cada fonte pode responder em um momento diferente. A primeira resposta pode conter apenas parte dos dados.

**[OpenAPI da Consulta Simples em JSON](https://docs.credithub.com.br/simples.json)** · [YAML da versão 1.0.0](swagger.yaml) · [Catálogo de consultas](https://docs.credithub.com.br/) · [Versões e SHA-256](https://docs.credithub.com.br/releases.json)

## Consultas complementares

Escolha o que deseja acrescentar à análise. Estas três consultas têm comandos próprios. Envie apenas as que sua integração precisa.

| Guia | Quando usar | Resultado |
|---|---|---|
| [Notícias](API-Consultas-Complementares.md#noticias) | Recuperar uma pesquisa registrada para o CNPJ na conta ou acompanhar uma execução pelo `snapshotId`. | JSON com estado, resumo, fontes e evidências. |
| [Empresas Similares](API-Consultas-Complementares.md#empresas-similares) | Comparar um CNPJ já liberado pela Consulta Simples com outros estabelecimentos do mesmo CNAE e município. | XML com até seis empresas ativas. |
| [Histórico na Receita Federal](API-Consultas-Complementares.md#historico-na-receita-federal) | Investigar mudanças cadastrais e vínculos societários de um CNPJ ou de um CPF acompanhado do nome completo. | XML com resumo, sócios, eventos e períodos disponíveis. |

Outros guias incluem [processos judiciais](API-Processos-Juridicos.md), [histórico de protestos](PROTESTO.HISTORY.MD), [Monitore](API-Monitore.md) e [perguntas frequentes](FAQ.md).

## Como começar

1. Solicite a credencial pelo e-mail [contato@credithub.com.br](mailto:contato@credithub.com.br). Confira o acesso e os preços do plano para a consulta e os adicionais.
2. No seu servidor, carregue a chave em `CREDITHUB_API_KEY` e o CPF ou CNPJ autorizado em `DOCUMENTO`. Preserve os zeros à esquerda. Use 11 ou 14 dígitos, sem pontuação.
3. Escolha **uma** forma de iniciar a consulta. As duas alternativas abaixo acionam a mesma operação e podem consumir saldo. Não automatize novas tentativas em caso de falha de rede.

### Consulta pelo servidor com autenticação Bearer

O exemplo envia o comando no parâmetro de URL `q`. O documento e os parâmetros opcionais ficam no corpo do formulário. O cURL codifica os campos com `--url-query` e `--data-urlencode`.

```bash
curl --silent --show-error --fail-with-body \
  'https://irql.credithub.com.br/' \
  --header "Authorization: Bearer ${CREDITHUB_API_KEY:?}" \
  --url-query "q=SELECT FROM 'CONSULTASIMPLES'.'DOCUMENT'" \
  --data-urlencode "documento=${DOCUMENTO:?}" \
  --data-urlencode 'async=true'
```

Com `async=true`, a primeira coleta de protestos ainda ocorre durante a requisição. As demais fontes continuam em segundo plano. Verifique `completed` e os estados das fontes mesmo quando receber HTTP 200.

<a id="endpoint"></a>
### Rota GET de compatibilidade

```http
GET /simples/{SUA_API_KEY}/{CNPJ_OU_CPF_A_SER_PESQUISADO}?async=true HTTP/1.1
Host: irql.credithub.com.br
```

A chave e o documento ficam no caminho dessa rota. Use-a apenas no servidor e oculte a URL nos registros do cliente HTTP e dos intermediários. Prefira a chamada com Bearer em integrações novas.

### Parâmetros adicionais

| Campo | Uso |
|---|---|
| `async=true` | Receber o retorno inicial sem esperar pelas demais fontes. |
| `callback` | URL HTTPS própria para receber notificações JSON via POST. Uma nova URL substitui a anterior na consulta do mesmo dia. Omitir o campo preserva a configuração. |
| `refin` ou `serasa` | Ativar o complemento REFIN. Use um nome por vez. |
| `pefin` ou `boavista` | Ativar o complemento PEFIN. Use um nome por vez. |
| `veiculos=true` | Solicitar informações de veículos. |
| `score` ou `scoreSerasa` | Solicitar Score Serasa. |
| `scoreBoaVista=true` | Solicitar Score Boa Vista. |

Use `true` para solicitar o adicional desejado. A disponibilidade e a cobrança dependem do plano. Não inclua credenciais em URLs de notificação.

### Acompanhar sem iniciar nova coleta

Para consultar o andamento, use `DIAGNOSTICO` com o mesmo documento. Essa leitura não gera nova cobrança. Se precisar consultar uma data específica, acrescente o campo `date` no formato `AAAA-MM-DD`. Sem data, a API procura a consulta de hoje e depois a mais recente. Confirme que o retorno corresponde à consulta que você está acompanhando.

```bash
curl --silent --show-error --fail-with-body \
  'https://irql.credithub.com.br/' \
  --header "Authorization: Bearer ${CREDITHUB_API_KEY:?}" \
  --url-query "q=SELECT FROM 'CONSULTASIMPLES'.'DIAGNOSTICO'" \
  --data-urlencode "documento=${DOCUMENTO:?}"
```

Use intervalos crescentes e limite de tentativas. O diagnóstico informa o estado das fontes. Para incorporar os dados, processe as notificações ou leia a consulta atualizada da mesma conta e dia. Repetir `DOCUMENT` pode provocar nova tentativa de coleta de protestos ou incluir adicionais. Uma consulta em outro dia pode gerar novo consumo.

### Exemplo de integração em JavaScript

Este exemplo de servidor consulta **apenas o andamento** e evita registrar o corpo ou as credenciais.

```javascript
async function consultarAndamento(documento, chave) {
  const url = new URL("https://irql.credithub.com.br/");
  url.searchParams.set("q", "SELECT FROM 'CONSULTASIMPLES'.'DIAGNOSTICO'");
  const resposta = await fetch(url, {
    method: "POST",
    headers: { Authorization: "Bearer " + chave },
    body: new URLSearchParams({ documento }),
    redirect: "error"
  });
  const tipo = resposta.headers.get("content-type") || "";
  if (!resposta.ok || !tipo.includes("application/json")) {
    throw new Error("Confira o retorno da API. HTTP " + resposta.status);
  }
  const { completed, fontes, pendentes } = await resposta.json();
  return { completed, fontes, pendentes };
}
```

### Formato de resposta

O trecho de uma resposta parcial de Consulta Simples pode conter apenas alguns campos em `data`.

```json
{
  "completed": false,
  "data": { "razaoSocial": "Empresa de exemplo" }
}
```

`completed=true` significa que não há processamento pendente. Ainda pode haver fonte indisponível ou dado histórico. Confira os avisos antes de usar o resultado. Um campo ausente não equivale a zero.

Erros podem vir em XML mesmo quando a resposta de sucesso é JSON. Confira o código HTTP, o `Content-Type` e a exceção em `header/exception`.

```xml
<BPQL>
  <header>
    <exception id="GENERICO" code="0" source="GENERICO">É necessário uma chave de acesso</exception>
  </header>
  <body/>
</BPQL>
```

### Campos da Resposta

**Para Consultas CNPJ:**

- `cnpj`: Número do CNPJ da empresa.
- `capitalSocial`: Valor do capital social da empresa.
- `razaoSocial`: Razão social da empresa.
- `nomeFantasia`: Nome fantasia da empresa.
- `dataAbertura`: Data de abertura da empresa.
- `idadeEmpresa`: Idade da empresa calculada em anos.
- `faixaIdade`: Faixa etária da empresa.
- `quantidadeFuncionarios`: Número de funcionários da empresa.
- `faixaFuncionarios`: Faixa de quantidade de funcionários da empresa.
- `porteEmpresa`: Porte da empresa (MEI, Microempresa, Empresa de Pequeno Porte, etc.).
- `receitaStatus`: Status na Receita Federal.
- `dataReceitaStatus`: Data da última atualização do status na Receita Federal.
- `cnae`: Código CNAE principal da empresa.
- `cnaeDescricao`: Descrição do código CNAE principal.
- `cnaeGrupo`: Grupo CNAE ao qual a empresa pertence.
- `cnaeSubgrupo`: Subgrupo CNAE ao qual a empresa pertence.
- `tipoEmpresa`: Tipo de empresa (ex.: Sociedade Limitada, Empresa Individual, etc.).
- `naturezaJuridica`: Natureza jurídica da empresa.
- `site`: Website da empresa, se disponível.
- `regimeTributario`: Regime tributário da empresa (Simples Nacional, Lucro Presumido, etc.).
- `enderecos`: Lista de endereços da empresa.
- `telefones`: Lista de números de telefone da empresa.
- `emails`: Lista de endereços de email da empresa.
- `cnaesSecundarios`: Lista de códigos CNAE secundários.
- `quadroSocietario`: Composição do quadro societário da empresa.

**Para Consultas CPF:**

- `cpf`: Número do CPF da pessoa.
- `nome`: Nome completo da pessoa.
- `sexo`: Sexo da pessoa.
- `dataNascimento`: Data de nascimento da pessoa.
- `idade`: Idade da pessoa calculada em anos.
- `faixaIdade`: Faixa etária da pessoa.
- `signo`: Signo zodiacal da pessoa.
- `rg`: Número do RG da pessoa.
- `ufRg`: Unidade Federativa (UF) emissora do RG.
- `status`: Status do CPF na Receita Federal.
- `statusData`: Data da última atualização do status na Receita Federal.
- `maeNome`: Nome da mãe da pessoa.
- `obitoProvavel`: Indicação de possível óbito.
- `tituloEleitoral`: Número do título de eleitor.
- `grauInstrucao`: Grau de instrução da pessoa.
- `dependentes`: Número de dependentes.
- `estadoCivil`: Estado civil da pessoa.
- `renda`: Renda mensal estimada.
- `ppe`: Indicação de Pessoa Politicamente Exposta (PPE).
- `pis`: Número do PIS.
- `telefonesMoveis`: Lista de números de telefone móvel.
- `enderecos`: Lista de endereços da pessoa.
- `emails`: Lista de endereços de email da pessoa.

**Campos Comuns para CNPJ e CPF:**

- `participacoesEmpresas`: Lista de participações em outras empresas.
- `quantidade_dividas`: Número total de dívidas.
- `valor_total_dividas`: Valor total das dívidas.
- `dividas`: Lista detalhada de dívidas.
- `historico_consultas`: Histórico de consultas realizadas.
- `ccf`: Informações sobre Cheques sem Fundo (CCF).
- `rfb`: Informações adicionais da Receita Federal.
- `protestos`: Registro de protestos.
- `data.processos[]` contém os processos retornados na Consulta Simples. Confira os totais em `data.processosResumo`. Veja o [guia de processos judiciais](API-Processos-Juridicos.md).
- `veiculos`: Veja documentação nas seções abaixo (se solicitado via parâmetro `veiculos`).
- `pefin|refin`: Veja documentação nas seções **PEFIN/REFIN Serasa** e **PEFIN/REFIN Boa Vista** (se solicitado via parâmetro `pefin|refin`).
- `completed` indica se ainda há processamento pendente. Acompanhe os estados das fontes pelo diagnóstico.

# PEFIN/REFIN Serasa

**Estrutura Geral**

```json
{
  "msg": "",
  "status": "sucesso",
  "parametro": "12345678000199",
  "informacoes": [
    {
      "user": {
        "Razao_Social": "EMPRESA EXEMPLO LTDA",
        "CNPJ": "12345678000199",
        "Nire": "",
        "Data_da_Fundacao": "15/03/2010",
        "Insc._Estadual": "",
        "Situacao_CNPJ": "ATIVA",
        "Data": "05/06/2026",
        "Natureza_Juridica": "2062-SOCIEDADE EMPRESARIA LIMITADA",
        "Ramo_de_Atividade_Primario": "6201500-DESENVOLVIMENTO DE PROGRAMAS DE COMPUTADOR SOB ENCOMENDA"
      },
      "bello": [
        {
          "ocorrencia": "",
          "entrada": "",
          "vencimento": "10/04/2026",
          "valor": "1.250,00",
          "informante": "EXEMPLO",
          "contrato": "0000000001",
          "avalista": "NAO",
          "cidade": "",
          "uf": "",
          "situacao": "",
          "credor": "CREDOR EXEMPLO S/A",
          "orgaoemissor": "SerasaExperian-Pefin",
          "totalpendencias": "1",
          "totalcredores": "",
          "totalvalor": "1.250,00",
          "categoria": "PENDÊNCIAS FINANCEIRAS",
          "modalidade": "OUTRAS OPER"
        },
        {
          "ocorrencia": "",
          "entrada": "",
          "vencimento": "11/02/2026",
          "valor": "3.500,00",
          "informante": "EXEMPLO",
          "contrato": "0000000002",
          "avalista": "NAO",
          "cidade": "",
          "uf": "",
          "situacao": "",
          "credor": "CREDOR EXEMPLO S/A",
          "orgaoemissor": "SerasaExperian-Pefin",
          "totalpendencias": "1",
          "totalcredores": "",
          "totalvalor": "3.500,00",
          "categoria": "PENDÊNCIAS FINANCEIRAS",
          "modalidade": "OUTRAS OPER"
        }
      ],
      "valorTotalPendencias": 4750.0,
      "total": 2,
      "valorTotalPendenciasFinanceiras": 4750.0,
      "totalPendenciasFinanceiras": 2,
      "valorTotalPendenciasRefin": 0,
      "totalPendenciasRefin": 0,
      "valorTotalPendenciasVencidas": 0,
      "totalPendenciasVencidas": 0
    }
  ]
}
```

### Descrição dos Campos

| Campo         | Descrição                                                         | Tipo   | Observações                                     |
| :------------ | :---------------------------------------------------------------- | :----- | :---------------------------------------------- |
| `msg`         | Mensagem de status da consulta (geralmente vazia).                | String |                                                 |
| `status`      | Status da consulta (`"sucesso"` indica consulta bem-sucedida).    | String |                                                 |
| `parametro`   | Parâmetro de entrada da consulta (normalmente o CNPJ da empresa). | String |                                                 |
| `informacoes` | Array contendo informações detalhadas sobre a empresa consultada. | Array  | Cada elemento é um objeto com dados da empresa. |

### Estrutura "informacoes" (Objeto da Empresa)

Cada objeto dentro do array `informacoes` contém os seguintes campos:

#### Dados Cadastrais (`user`)

| Campo                        | Descrição                                                                                        | Tipo   | Observações |
| :--------------------------- | :----------------------------------------------------------------------------------------------- | :----- | :---------- |
| `Razao_Social`               | Razão social da empresa.                                                                         | String |             |
| `CNPJ`                       | CNPJ da empresa.                                                                                 | String |             |
| `Nire`                       | Número de Identificação do Registro de Empresas (geralmente vazio para empresas limitadas).      | String |             |
| `Data_da_Fundacao`           | Data de fundação da empresa (formato: "DD/MM/AAAA").                                             | String |             |
| `Insc._Estadual`             | Inscrição Estadual da empresa (pode estar vazia dependendo da atividade).                        | String |             |
| `Situacao_CNPJ`              | Situação cadastral do CNPJ na Receita Federal ("ATIVA", "INAPTA", etc.).                         | String |             |
| `Data`                       | Data da consulta (formato: "DD/MM/AAAA").                                                        | String |             |
| `Natureza_Juridica`          | Código e descrição da natureza jurídica da empresa (ex: "2062 - SOCIEDADE EMPRESARIA LIMITADA"). | String |             |
| `Ramo_de_Atividade_Primario` | Código e descrição do ramo de atividade principal da empresa (CNAE).                             | String |             |

#### Pendências Financeiras (`bello`)

| Campo             | Descrição                                                                                            | Tipo   | Observações                                                       |
| :---------------- | :--------------------------------------------------------------------------------------------------- | :----- | :---------------------------------------------------------------- |
| `ocorrencia`      | Número da ocorrência (geralmente vazio).                                                             | String |                                                                   |
| `entrada`         | Data de entrada da pendência (geralmente vazio).                                                     | String |                                                                   |
| `vencimento`      | Data de vencimento da pendência (formato: "DD/MM/AAAA").                                             | String |                                                                   |
| `valor`           | Valor da pendência (formato: "X.XXX,XX", com ponto separando milhares e vírgula separando decimais). | String |                                                                   |
| `informante`      | Identificador do informante da pendência.                                                            | String |                                                                   |
| `contrato`        | Número do contrato relacionado à pendência.                                                          | String |                                                                   |
| `avalista`        | Indica se há avalista na pendência ("SIM" ou "NAO").                                                 | String |                                                                   |
| `cidade`          | Cidade do credor (geralmente vazio).                                                                 | String |                                                                   |
| `uf`              | Estado do credor (geralmente vazio).                                                                 | String |                                                                   |
| `situacao`        | Situação da pendência (geralmente vazio).                                                            | String |                                                                   |
| `credor`          | Nome do credor.                                                                                      | String |                                                                   |
| `orgaoemissor`    | Órgão emissor da informação sobre a pendência.                                                       | String |                                                                   |
| `totalpendencias` | Total de pendências com o mesmo credor (normalmente "1").                                            | String |                                                                   |
| `totalcredores`   | Total de credores da empresa (pode estar vazio).                                                     | String |                                                                   |
| `totalvalor`      | Valor total das pendências com o mesmo credor (igual ao `valor` se houver apenas uma pendência).     | String | Formato: "X.XXX,XX" (ponto para milhares, vírgula para decimais). |
| `categoria`       | Categoria da pendência ("PENDÊNCIAS FINANCEIRAS", "DÍVIDAS VENCIDAS", "RESTRIÇÕES FINANCEIRAS").     | String |                                                                   |
| `modalidade`      | Modalidade da pendência ("OUTRAS OPER").                                                             | String |                                                                   |

#### Resumo das Pendências

| Campo                             | Descrição                                                                        | Tipo   | Observações |
| :-------------------------------- | :------------------------------------------------------------------------------- | :----- | :---------- |
| `valorTotalPendencias`            | Valor total de todas as pendências da empresa (formato: "X.XXX,XX").             | Number |             |
| `total`                           | Número total de pendências da empresa.                                           | Number |             |
| `valorTotalPendenciasFinanceiras` | Valor total das pendências financeiras (formato: "X.XXX,XX").                    | Number |             |
| `totalPendenciasFinanceiras`      | Número total de pendências financeiras.                                          | Number |             |
| `valorTotalPendenciasRefin`       | Valor total das pendências relacionadas a refinanciamento (formato: "X.XXX,XX"). | Number |             |
| `totalPendenciasRefin`            | Número total de pendências relacionadas a refinanciamento.                       | Number |             |
| `valorTotalPendenciasVencidas`    | Valor total das pendências vencidas (formato: "X.XXX,XX").                       | Number |             |
| `totalPendenciasVencidas`         | Número total de pendências vencidas.                                             | Number |             |

# PEFIN/REFIN Boa Vista

**Estrutura Geral**

```json
{
  "dadosCadastrais": [
    {
      "CpfCnpj": "12345678000199",
      "Protocolo": "",
      "NomeRazao": "EMPRESA EXEMPLO LTDA",
      "NomeFantasia": "EMPRESA EXEMPLO",
      "NascimentoFundacao": "15/03/2010",
      "Idade": "15/03/2010",
      "Sexo": "",
      "Signo": "",
      "NomeMae": "",
      "NomePai": "",
      "Rg": "",
      "OrigemCpf": "",
      "DataSituacaoCadastral": "05/06/2026",
      "SituacaoCadastral": "ATIVO",
      "CapitalSocial": null,
      "NaturezaJuridica": "",
      "AtividadeEconomicaPrincipal": "",
      "AtividadeEconomicaSecundaria": null,
      "Endereco": null,
      "Numero": null,
      "Complemento": null,
      "Bairro": null,
      "Cidade": null,
      "Uf": null,
      "Cep": null,
      "DataConsulta": "05/06/2026 10:00:00"
    }
  ],
  "spc": [
    [
      {
        "NomeAssociado": "BANCO EXEMPLO S/A",
        "Valor": "1500,00",
        "DataDeInclusao": "22/01/2026",
        "DataDoVencimento": "05/12/2025",
        "Entidade": "",
        "NumeroContrato": "0000000001",
        "CompradorFiadorAvalista": "COMPRADOR",
        "TelefoneAssociado": "",
        "CidadeAssociado": "",
        "UfAssociado": ""
      },
      {
        "NomeAssociado": "BANCO EXEMPLO S/A",
        "Valor": "3200,50",
        "DataDeInclusao": "04/01/2026",
        "DataDoVencimento": "18/11/2025",
        "Entidade": "",
        "NumeroContrato": "0000000002",
        "CompradorFiadorAvalista": "COMPRADOR",
        "TelefoneAssociado": "",
        "CidadeAssociado": "",
        "UfAssociado": ""
      }
    ]
  ]
}
```

### Campos Principais

| Campo               | Descrição                                                                                 | Tipo  | Observações                                        |
| :------------------ | :---------------------------------------------------------------------------------------- | :---- | :------------------------------------------------- |
| `dadosCadastrais`   | Array contendo informações cadastrais da empresa ou indivíduo.                            | Array | Contém um único objeto com os detalhes cadastrais. |
| `spc`               | Array de arrays, cada um contendo objetos que representam pendências financeiras no SPC.  | Array | Cada sub-array agrupa pendências do mesmo credor.  |
| `consultaRealizada` | Array possivelmente usado para armazenar informações sobre a consulta (vazio no exemplo). | Array |                                                    |

### Detalhes dos Campos em `dadosCadastrais`

| Campo                                                                | Descrição                                                                                                    | Tipo   | Observações                    |
| :------------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------- | :----- | :----------------------------- |
| `CpfCnpj`                                                            | CPF (indivíduo) ou CNPJ (empresa).                                                                           | String |                                |
| `Protocolo`                                                          | Protocolo da consulta (pode estar vazio).                                                                    | String |                                |
| `NomeRazao`                                                          | Nome completo (indivíduo) ou Razão Social (empresa).                                                         | String |                                |
| `NomeFantasia`                                                       | Nome Fantasia da empresa (se houver).                                                                        | String |                                |
| `NascimentoFundacao`                                                 | Data de nascimento (indivíduo) ou fundação (empresa).                                                        | String | Formato: "DD/MM/AAAA"          |
| `Idade`                                                              | Idade do indivíduo ou tempo de existência da empresa (parece duplicar a informação de `NascimentoFundacao`). | String | Formato: "DD/MM/AAAA"          |
| `Sexo`                                                               | Sexo do indivíduo (M/F) ou vazio para empresas.                                                              | String |                                |
| `Signo`                                                              | Signo astrológico do indivíduo (se disponível) ou vazio para empresas.                                       | String |                                |
| `NomeMae`                                                            | Nome da mãe do indivíduo (se disponível) ou vazio para empresas.                                             | String |                                |
| `NomePai`                                                            | Nome do pai do indivíduo (se disponível) ou vazio para empresas.                                             | String |                                |
| `Rg`                                                                 | Número do RG do indivíduo (se disponível) ou vazio para empresas.                                            | String |                                |
| `OrigemCpf`                                                          | Origem do CPF (se disponível) ou vazio.                                                                      | String |                                |
| `DataSituacaoCadastral`                                              | Data da última atualização da situação cadastral.                                                            | String | Formato: "DD/MM/AAAA"          |
| `SituacaoCadastral`                                                  | Situação cadastral atual do CPF ou CNPJ (ex: "ATIVO", "INATIVO", "SUSPENSO").                                | String |                                |
| `CapitalSocial`                                                      | Capital social da empresa (valor numérico) ou nulo para indivíduos.                                          | Number |                                |
| `NaturezaJuridica`                                                   | Natureza jurídica da empresa (ex: "Sociedade Empresária Limitada") ou vazio para indivíduos.                 | String |                                |
| `AtividadeEconomicaPrincipal`                                        | Código da atividade econômica principal da empresa (CNAE) ou vazio para indivíduos.                          | String |                                |
| `AtividadeEconomicaSecundaria`                                       | Array de códigos de atividades econômicas secundárias da empresa (CNAE) ou nulo para indivíduos.             | Array  |                                |
| `Endereco`, `Numero`, `Complemento`, `Bairro`, `Cidade`, `Uf`, `Cep` | Informações de endereço (podem estar vazias).                                                                | String |                                |
| `DataConsulta`                                                       | Data e hora em que a consulta foi realizada.                                                                 | String | Formato: "DD/MM/AAAA HH:MM:SS" |

### Detalhes dos Campos em `spc`

| Campo                     | Descrição                                                                     | Tipo   | Observações                                                  |
| :------------------------ | :---------------------------------------------------------------------------- | :----- | :----------------------------------------------------------- |
| `NomeAssociado`           | Nome da empresa credora que registrou a pendência.                            | String |                                                              |
| `Valor`                   | Valor da pendência.                                                           | String | Formato: "XXXX,XX" (utilizar vírgula como separador decimal) |
| `DataDeInclusao`          | Data de inclusão da pendência no SPC.                                         | String | Formato: "DD/MM/AAAA"                                        |
| `DataDoVencimento`        | Data original de vencimento da dívida.                                        | String | Formato: "DD/MM/AAAA"                                        |
| `Entidade`                | Entidade relacionada à pendência (pode estar vazio).                          | String |                                                              |
| `NumeroContrato`          | Número do contrato relacionado à pendência.                                   | String |                                                              |
| `CompradorFiadorAvalista` | Indica o papel do devedor na pendência ("COMPRADOR", "FIADOR" ou "AVALISTA"). | String |                                                              |
| `TelefoneAssociado`       | Telefone da empresa credora (pode estar vazio).                               | String |                                                              |
| `CidadeAssociado`         | Cidade da empresa credora (pode estar vazio).                                 | String |                                                              |
| `UfAssociado`             | Estado da empresa credora (pode estar vazio).                                 | String |                                                              |

# Consulta Veículos

## Estrutura JSON de Veículos

Este JSON contém informações sobre um ou mais veículos.

```json
[
  {
    "placa": "ABC1D23",
    "municipio": "São Paulo",
    "uf": "SP",
    "renavam": "00000000001",
    "chassi": "9BWZZZ377VT000001",
    "motor": "MOTOR000001",
    "ano_fabricacao": "2020",
    "ano_modelo": "2021",
    "marca_modelo": "MARCA/MODELO EXEMPLO 1.0",
    "procedencia": "",
    "especie": "",
    "combustivel": "FLEX",
    "cor": "PRATA"
  }
]
```

### Descrição dos Campos

| Campo            | Descrição                                      | Tipo   | Observações                    |
| :--------------- | :--------------------------------------------- | :----- | :----------------------------- |
| `veiculos`       | Array contendo objetos com dados dos veículos. | Array  |                                |
| `placa`          | Placa do veículo.                              | String |                                |
| `municipio`      | Município de registro do veículo.              | String |                                |
| `uf`             | Estado de registro do veículo (sigla).         | String |                                |
| `renavam`        | Número do RENAVAM.                             | String |                                |
| `chassi`         | Número do chassi.                              | String |                                |
| `motor`          | Número do motor.                               | String |                                |
| `ano_fabricacao` | Ano de fabricação.                             | String | Formato numérico (ex: "2016"). |
| `ano_modelo`     | Ano do modelo.                                 | String | Formato numérico (ex: "2017"). |
| `marca_modelo`   | Marca e modelo do veículo.                     | String |                                |
| `procedencia`    | Procedência do veículo.                        | String | Pode estar vazio.              |
| `especie`        | Espécie do veículo.                            | String | Pode estar vazio.              |
| `combustivel`    | Tipo de combustível.                           | String |                                |
| `cor`            | Cor do veículo.                                | String |                                |

### Observações

- Alguns campos podem estar vazios ou nulos, dependendo da disponibilidade de informações.
- A estrutura da resposta pode sofrer alterações futuras. Consulte a documentação oficial do CreditHub para obter informações atualizadas.

Para mais detalhes e atualizações, consulte a [documentação oficial do CreditHub](https://github.com/iCheques/api-simples-doc/blob/main/README.md).
