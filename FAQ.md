# Perguntas frequentes sobre a Consulta Simples

[Guia de integração](./README.md) · [Especificação YAML](./swagger.yaml) · [OpenAPI em JSON](https://docs.credithub.com.br/openapi.json)

## Como autenticar uma consulta?

Na versão `3.0.0`, faça uma requisição HTTPS a partir do seu servidor. Envie a chave no cabeçalho `Authorization`.

```http
GET /simples/{documento}?async=true HTTP/1.1
Host: irql.credithub.com.br
Authorization: Bearer <CHAVE_DA_CONTA>
Accept: application/json
```

Use um espaço entre `Bearer` e a chave. Se a ferramenta de integração incluir o prefixo automaticamente, informe apenas a chave no campo de autenticação. Mantenha a credencial no servidor e oculte o cabeçalho, o documento e os dados pessoais dos registros de acesso.

## Como informar um documento que começa com zero?

Substitua `{documento}` por uma sequência de 11 dígitos para CPF ou 14 para CNPJ numérico, sem pontuação e sem espaços. Guarde o documento como texto desde a entrada, inclusive ao importar planilhas. Uma conversão para número pode remover os zeros à esquerda. Se a quantidade de dígitos estiver incorreta, confira o documento original antes de consultar.

## O que devo conferir se receber HTTP 400?

Confira a quantidade de dígitos do documento e envie a requisição sem corpo. Use somente os parâmetros opcionais descritos na [especificação](./swagger.yaml). Cada nome pode aparecer no máximo uma vez. Se o endereço de notificação tiver parâmetros próprios, codifique a URL completa para que ela chegue como um único valor de `callback`.

## O que devo conferir se receber HTTP 401?

A falta do cabeçalho de autorização ou um formato Bearer inválido gera HTTP 401 em JSON. Confirme se a chave está ativa e se a aplicação enviou o cabeçalho de autorização uma única vez, com o prefixo correto. Verifique se o proxy preserva o cabeçalho. Evite registrar a chave ou enviar a requisição completa ao suporte.

## Por que a primeira resposta demora mesmo com async=true?

A primeira tentativa de obter protestos ocorre durante a requisição. Com `async=true`, a API pode retornar antes da conclusão das demais fontes. Sem essa opção, há uma espera adicional, mas a resposta ainda pode ser parcial.

## Como receber os dados que faltam?

Informe `callback` com uma URL HTTPS pública sob controle da sua organização. Seu receptor deve aceitar notificações em JSON. Use a codificação de parâmetros da biblioteca HTTP para preservar o endereço completo.

## Posso alterar o destino das notificações?

Sim. Ao repetir a chamada para a mesma conta, documento e dia, uma nova URL pode substituir a anterior. Omitir `callback` preserva o destino configurado. A troca não garante o reenvio de atualizações anteriores.

## Quantas notificações vou receber?

A quantidade varia. Atualizações podem chegar em paralelo, repetidas ou fora de ordem. Guarde os dados recebidos e evite que uma resposta parcial apague campos já preenchidos. A última mensagem recebida pode não ser a mais completa.

## O que significa completed?

`false` indica que ainda há processamento pendente. `true` indica que o processamento terminou. Verifique os avisos, a data dos dados e a disponibilidade de cada resultado. Uma falha na obtenção de protestos, por exemplo, não comprova que o documento esteja livre de ocorrências.

## Posso repetir a chamada?

A mesma consulta pode reaproveitar dados da conta para aquele documento no mesmo dia. Uma nova requisição não garante dados mais recentes nem gratuidade. Prefira as notificações para acompanhar o progresso e evite que caches ou pré-carregamentos repitam a consulta. Se precisar repetir, limite o número de tentativas e aumente o intervalo entre elas.

## O que fazer se a resposta não for JSON?

Confira o status HTTP e o tipo de conteúdo. Quando a API devolver XML, a mensagem de erro pode estar em `header/exception`. Revise o formato do documento, a credencial e as permissões da conta antes de tentar novamente. Não compartilhe a URL completa nem o conteúdo de respostas com dados pessoais.

## Como testar sem realizar uma consulta?

Use a resposta fictícia do [guia](./README.md) para simular o processamento no seu ambiente. Teste uma resposta parcial, uma atualização mais completa e a chegada repetida da primeira mensagem. Confira se o receptor mantém os dados mais completos e evita duplicatas.
