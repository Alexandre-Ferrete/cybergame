cat > ~/discurso.sql <<'FIM'
SELECT p.titulo, coalesce(sum(v.lugares), 0) AS lugares, coalesce(sum(v.lugares * v.preco_pago), 0) AS receita
FROM pecas p
LEFT JOIN vendas v ON v.peca = p.id
GROUP BY p.id
ORDER BY receita DESC, p.titulo;
FIM
