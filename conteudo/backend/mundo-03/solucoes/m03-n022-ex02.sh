cat > ~/marco.sql <<'FIM'
SELECT count(*), sum(lugares)
FROM vendas
WHERE dia >= '2025-03-01' AND dia < '2025-04-01';
FIM
