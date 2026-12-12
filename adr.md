# ADR-001: Armazenamento de 1 milhão de eventos/dia — Firehose + S3 vs. DynamoDB

- **Status:** Aceito
- **Contexto:** O pipeline de eventos esportivos (baseado no fluxo de partidas do Manchester United FC) passa a receber **1.000.000 de eventos/dia** (~30.000.000 de eventos/mês) na região `us-east-1`. Precisamos escolher entre gravar em lote no **Amazon S3 via Amazon Data Firehose** ou persistir no **Amazon DynamoDB**.

## Premissas da estimativa (AWS Pricing Calculator — us-east-1)
- Volume: 1.000.000 eventos/dia × 30 dias = 30.000.000 eventos/mês (~11,57 eventos/s em média, com picos).
- Tamanho médio do evento: ~1 KB (arredondado a 5 KB por registro no Firehose para cobrança de ingestão; 1 WCU/WRU por escrita de até 1 KB no DynamoDB).
- Volume bruto mensal de dados: ~30 milhões × 1 KB ≈ 28,6 GiB/mês (~30 GB/mês); volume faturável de ingestão no Firehose (arredondado a 5 KB): 30.000.000 × 5 KB ≈ 143,05 GiB/mês.
- Retenção/armazenamento: ~30 GB/mês acumulados (ou retidos no mês) em S3 Standard / DynamoDB.

## Alternativas e custo mensal estimado (ilustrativo pelas premissas)
- **Alternativa A — Amazon Data Firehose + Amazon S3 (~USD 5 a USD 10/mês):** Ingestão no Firehose cobrada por GB ingerido em incrementos de 5 KB (US$ 0,029/GB nos primeiros 500 TB em `us-east-1` → ~143 GiB ≈ **USD 4,15/mês**), mais armazenamento/requisições no S3 (~**USD 1 a USD 5/mês**).
- **Alternativa B — Amazon DynamoDB On-Demand (~USD 40 a USD 50/mês):** 30.000.000 de requisições de escrita por mês (~US$ 1,25 por milhão de WRUs em `us-east-1` → **~USD 37,50/mês**), mais armazenamento de ~30 GB (~US$ 0,25/GB-mês após isenção → **~USD 7,50/mês**).

## Decisão
Escolhemos **Amazon Data Firehose + Amazon S3**.

## Justificativa (além do preço)
- **Operação:** Sem necessidade de modelar chaves de partição/ordenação para milhões de eventos analíticos nem gerenciar capacidade; o Firehose entrega arquivos prontos no S3 e o README já documenta o comportamento de buffer.
- **Elasticidade:** Absorve picos de eventos (como dias de rodada ou gols em sequência) entregando em lotes no S3 sem exigir ajuste de throughput provisionado.
- **Latência:** O buffer de 60s+ adiciona atraso até o arquivo aparecer no S3, o que é aceitável para ingestão analítica/histórica e processamento posterior em lote.

## Quando a decisão mudaria
Mudaríamos para o **DynamoDB** se o sistema exigisse **leitura/escrita transacional de baixa latência (milissegundos)** por chave de evento/partida em tempo real (ex.: placar ao vivo consultado por aplicação web/mobile) ou buscas pontuais por ID sem varrer arquivos no S3.