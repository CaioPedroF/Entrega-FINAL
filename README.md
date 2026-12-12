# Trabalho Final PDN — Pipeline e Custo do Manchester United FC

- **Clube:** Manchester United FC
- **Região AWS:** `us-east-1`
- **Bucket S3:** `pdn-trabalho-2025000633-30715`

## O que foi feito

- **Parte 1 — Job no EMR Serverless:** Preparei o bucket `pdn-trabalho-2025000633-30715` na região `us-east-1`, enviei `raw/jogos.json` (Premier League 2024/25) e `scripts/job.py` para o S3, configurei a role `EMRServerlessTrabalhoRole` com acesso restrito ao bucket e validei a lógica do `job.py` fora do EMR Serverless (obtendo `38` jogos, `11` vitórias, `44` gols pró, `54` gols contra, média de `2.58` gols por jogo e `"Everton FC"` como adversário contra quem mais marcou). A criação da aplicação e a execução do job no EMR Serverless na AWS falharam com `SubscriptionRequiredException` devido às restrições do plano gratuito da conta, motivo pelo qual `emr_application_id` e `emr_job_run_id` ficaram vazios no `entrega.json`.
- **Parte 2 — Pipeline de streaming (Kinesis + Firehose):** Criei o stream `pdn-manutd-stream` no Amazon Kinesis Data Streams, a role `FirehoseManchesterStreamingRole` e o delivery stream `pdn-manutd-firehose` no Amazon Data Firehose apontando para `s3://pdn-trabalho-2025000633-30715/streaming/` com `firehose_buffer_segundos = 60`. O produtor enviou cada um dos `38` jogos do Manchester United FC uma única vez sem falhas (`Total enviados: 38 Falhas: 0`), e após o buffering o S3 recebeu exatamente `38` registros (`eventos_no_s3: 38`, igual a `jogos: 38`).
- **Parte 3 — ADR:** Redigi o `adr.md` avaliando a escala de `1.000.000` de eventos/dia no cenário de streaming (`Firehose + S3` vs. `DynamoDB` na `us-east-1`), declarando as premissas usadas na estimativa de custo mensal e justificando a escolha além do preço (operação, elasticidade e latência), bem como as condições em que a decisão mudaria.

## Conexão com o conteúdo

- **Por que o dado não aparece no S3 na hora no Firehose:** O Amazon Data Firehose acumula os registros em um buffer antes de gravar no S3, liberando o lote apenas quando atinge o tempo configurado (`60` segundos no meu teste) ou o limite de tamanho em MB (`SizeInMBs`). Fazer isso evita gerar dezenas de arquivos minúsculos a cada evento isolado, reduz chamadas de escrita ao S3 e deixa os arquivos mais adequados para leituras analíticas posteriores.
- **Por que EMR Serverless e não um cluster:** No EMR Serverless, não há necessidade de provisionar ou gerenciar instâncias manualmente nem manter cluster ligado quando não há job rodando, pois os recursos são alocados sob demanda para a execução. Um cluster tradicional (ou transient) exige gerenciar ciclo de vida de nós/instâncias e pode gerar tempo de inicialização ou ociosidade mal dimensionada se o uso for intermitente.
- **O que a RuntimeRole do job permite:** A role assumida em tempo de execução define quais serviços e recursos da AWS o job pode acessar. Na minha configuração, a política associada restringe o acesso ao bucket `pdn-trabalho-2025000633-30715` (leitura/escrita/listagem apenas nele), aplicando o princípio do menor privilégio em vez de conceder acesso irrestrito a toda a conta.

## Limpeza

Antes de encerrar o ambiente na `us-east-1`, removi os recursos criados para evitar custos residuais:

- **Firehose:** Delivery stream `pdn-manutd-firehose` apagado via `aws firehose delete-delivery-stream`.
- **Kinesis:** Data stream `pdn-manutd-stream` apagado via `aws kinesis delete-stream`.
- **Bucket S3:** Objetos removidos e bucket `pdn-trabalho-2025000633-30715` apagado via `aws s3 rm --recursive` e `aws s3 rb`.
- **IAM:** Políticas inline e roles `FirehoseManchesterStreamingRole` e `EMRServerlessTrabalhoRole` removidas após o encerramento dos testes.
- **SageMaker:** Não utilizado / sem endpoint ativo.