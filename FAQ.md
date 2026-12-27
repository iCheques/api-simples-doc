# Perguntas frequentes sobre a Consulta Simples

[Guia de integração](./README.md) · [Especificação YAML](./swagger.yaml) · [OpenAPI em JSON](https://docs.credithub.com.br/openapi.json)

## Qual endereço devo usar?

Faça uma requisição HTTPS a partir do seu servidor.

```http
GET /simples/{SUA_API_KEY}/{CNPJ_OU_CPF_A_SER_PESQUISADO}?async=true HTTP/1.1
Host: irql.credithub.com.br
Accept: application/json
```

Envie 11 dígitos para CPF ou 14 para CNPJ numérico, sem máscara. A chave e o documento ficam na URL. Não exponha a chamada no navegador, em mensagens de suporte ou nos registros de acesso.

## Por que a primeira resposta demora mesmo com async=true?

A primeira tentativa de obter protestos ocorre durante a requisição. Com `async=true`, a API pode retornar antes da conclusão das demais fontes. Sem essa opção, há uma espera adicional, mas a resposta ainda pode ser parcial.

## Como receber os dados que faltam?

Informe `callback` com uma URL HTTPS pública sob controle da sua organização. Seu receptor deve aceitar notificações por POST com JSON. Use a codificação de parâmetros da biblioteca HTTP para preservar o endereço completo.

## Posso alterar o destino das notificações?

Sim. Ao repetir a chamada para a mesma conta, documento e dia, uma nova URL pode substituir a anterior. Omitir `callback` preserva o destino configurado. A troca não garante o reenvio de atualizações anteriores.

## Quantas notificações vou receber?

A quantidade varia. Atualizações podem chegar em paralelo, repetidas ou fora de ordem. Guarde os dados recebidos e evite que uma resposta parcial apague campos já preenchidos. A última mensagem recebida pode não ser a mais completa.

## O que significa completed?

`false` indica que ainda há processamento pendente. `true` indica que o processamento terminou. Verifique os avisos, a data dos dados e a disponibilidade de cada resultado. Uma falha na obtenção de protestos, por exemplo, não comprova que o documento esteja livre de ocorrências.

## Posso repetir a chamada?

A mesma consulta pode reaproveitar dados da conta para aquele documento no mesmo dia. Uma nova requisição não garante dados mais recentes nem gratuidade. Prefira as notificações para acompanhar o progresso. Se precisar repetir, limite o número de tentativas e aumente o intervalo entre elas.

## O que fazer se a resposta não for JSON?

Confira o status HTTP e o tipo de conteúdo. Quando a API devolver XML, a mensagem de erro pode estar em `header/exception`. Revise o formato do documento, a credencial e as permissões da conta antes de tentar novamente. Não compartilhe a URL completa nem o conteúdo de respostas com dados pessoais.

## Como testar sem realizar uma consulta?

Use a resposta fictícia do [guia](./README.md) para simular o processamento no seu ambiente. Teste uma resposta parcial, uma atualização mais completa e a chegada repetida da primeira mensagem. Confira se o receptor mantém os dados mais completos e evita duplicatas.
