# Dúvidas sobre a Consulta Simples

## Onde encontro Notícias, Empresas Similares e Histórico na Receita Federal?

Use os [três comandos complementares](API-Consultas-Complementares.md) no mesmo servidor da API. Notícias lê pesquisas disponíveis na conta. Empresas Similares requer a liberação do CNPJ. Histórico na Receita Federal usa o CNPJ ou o CPF acompanhado do nome completo. Cada operação retorna uma resposta independente.

## Como testar a integração sem adquirir uma consulta?

Use os exemplos sintéticos do [OpenAPI](swagger.yaml) e simule as notificações em um receptor local. Teste atualizações repetidas, fora de ordem e com fontes indisponíveis. Não encaminhe dados de clientes a receptores de teste de terceiros.


## Como iniciar a consulta?

Envie a operação `SELECT FROM 'CONSULTASIMPLES'.'DOCUMENT'` com `documento` e, para acompanhar as atualizações, `async=true`. Use o cabeçalho de autorização no endpoint BPQL. A forma de compatibilidade `GET /simples/{apiKey}/{documento}` leva a credencial na URL. Evite registrá-la ou copiá-la em mensagens.

## Quando os dados ficam prontos?

A primeira tentativa de obter os protestos acontece na própria requisição, mesmo com `async=true`. Essa opção dispensa a espera pelas demais fontes. A resposta inicial pode trazer apenas alguns blocos. Consulte `SELECT FROM 'CONSULTASIMPLES'.'DIAGNOSTICO'` com o mesmo `documento` para conferir as pendências sem iniciar nova coleta. Para obter os dados atualizados, leia a Consulta Simples do mesmo dia ou processe as notificações recebidas.

## Posso mudar o destino das notificações?

Sim. Envie o parâmetro `callback` com uma URL pública de sua organização, de preferência HTTPS. Uma nova chamada para a mesma conta, documento e dia pode atualizar o destino. Omitir o parâmetro mantém a configuração anterior. Uma mudança de destino não garante o reenvio de notificações anteriores.

## Quantas notificações vou receber?

Seu endpoint pode receber vários envios por POST com conteúdo JSON. Os envios acompanham o trabalho das fontes e podem ocorrer em paralelo. Não dependa da ordem de chegada nem de uma entrega única. Aceite duplicatas e preserve os dados mais completos. Se necessário, confira o diagnóstico antes de atualizar o estado final.

## O que significa completed?

O valor `false` indica processamento pendente. O valor `true` também pode aparecer quando alguma fonte falhou ou a coleta usou uma cópia anterior. Consulte os estados de cada fonte e os avisos de restrição. Um campo ausente ou zero isolado não comprova que não existem registros.

## Repetir a chamada altera a consulta?

A Consulta Simples aproveita a consulta da mesma conta, documento e dia. Uma nova chamada pode repetir a coleta de protestos quando houve falha ou uso de cópia anterior. Também pode contratar complementos. Para verificar apenas o andamento, use o diagnóstico.

## Onde encontro os processos?

Na Consulta Simples, percorra `data.processos[]`. O total encontrado aparece em `data.processosResumo.totalEncontrados`. A contagem de ocorrências consideradas nos indicadores, `data.processosResumo.ocorrenciasConsideradas`, exclui processos arquivados ou suspensos. Uma situação não confirmada permanece na contagem.

Na consulta direta `JUSBR.DOCUMENTO`, percorra `content[]`. Se `paginacao.proximoCursor` estiver disponível, repita com o mesmo documento e o cursor recebido. O valor de `size` vai de 1 a 100 e o padrão é 100.

## Como consultar a situação ou abrir uma peça?

Use `JUSBR.SITUACAO` para ler a situação de um número CNJ. Para os detalhes, use `JUSBR.PROCESSO`. A resposta pode vir como um processo, uma lista ou uma coleção em `content`. Confira `tramitacaoAtual.documentos` quando presente. Em `JUSBR.BINARIO`, informe `processo` e o identificador da peça em `documento`. Verifique o tipo de conteúdo ao baixar o arquivo ou informe `base64=TRUE` para receber o arquivo codificado em JSON.

## Minha aplicação deve interpretar o campo `push`?

Não dependa dos identificadores internos desse campo. Para acompanhar a execução, use `completed`, `fontes` e `pendentes` no diagnóstico. Para confirmar o recebimento de notificações, registre o processamento no seu receptor sem armazenar o corpo em logs.
