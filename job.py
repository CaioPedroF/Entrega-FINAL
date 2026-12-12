"""Trabalho final PDN, Parte 1: job PySpark rodado no EMR Serverless.

Lê os jogos do S3 (openfootball), filtra o Manchester United FC, calcula as
6 respostas do entrega.json e grava o resultado em JSON no S3.
"""
import sys
from pyspark.sql import SparkSession, functions as F

CLUBE = "Manchester United FC"

spark = SparkSession.builder.appName("trabalho-final-pdn").getOrCreate()

input_path = sys.argv[1]
output_path = sys.argv[2]

# O JSON tem {"name": ..., "matches": [...]}; explode cria 1 linha por jogo
df = (
    spark.read.option("multiLine", True)
    .json(input_path)
    .selectExpr("explode(matches) as m")
    .filter(F.col("m.score.ft").isNotNull())
)

jogos_clube = (
    df.filter((F.col("m.team1") == CLUBE) | (F.col("m.team2") == CLUBE))
    .select(
        F.when(F.col("m.team1") == CLUBE, F.col("m.team2"))
         .otherwise(F.col("m.team1")).alias("adversario"),
        F.when(F.col("m.team1") == CLUBE, F.col("m.score.ft")[0])
         .otherwise(F.col("m.score.ft")[1]).cast("int").alias("gols_pro"),
        F.when(F.col("m.team1") == CLUBE, F.col("m.score.ft")[1])
         .otherwise(F.col("m.score.ft")[0]).cast("int").alias("gols_contra"),
    )
    .withColumn("vitoria", F.when(F.col("gols_pro") > F.col("gols_contra"), 1).otherwise(0))
)

resumo = jogos_clube.agg(
    F.count("*").alias("jogos"),
    F.sum("vitoria").alias("vitorias"),
    F.sum("gols_pro").alias("gols_pro"),
    F.sum("gols_contra").alias("gols_contra"),
).withColumn(
    "media_gols_por_jogo",
    F.round((F.col("gols_pro") + F.col("gols_contra")) / F.col("jogos"), 2),
)

# Adversário contra quem mais marcou (empate: ordem alfabética crescente)
top_adversario = (
    jogos_clube.groupBy("adversario")
    .agg(F.sum("gols_pro").alias("total_gols"))
    .orderBy(F.desc("total_gols"), F.asc("adversario"))
    .limit(1)
    .select(F.col("adversario").alias("adversario_mais_gols_marcados"))
)

resultado = resumo.crossJoin(top_adversario)

# Grava em JSON único 
resultado.coalesce(1).write.mode("overwrite").json(output_path)

spark.stop()