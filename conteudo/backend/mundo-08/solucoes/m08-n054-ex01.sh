psql palco <<'FIM'
CREATE MATERIALIZED VIEW resumo AS SELECT peca, sum(bilhetes) AS bilhetes, sum(bilhetes * preco) AS euros FROM vendas GROUP BY peca;
CREATE UNIQUE INDEX ON resumo (peca);
FIM
echo "REFRESH MATERIALIZED VIEW CONCURRENTLY resumo;" > ~/refresca.sql
