cat > ~/procura.sql <<'FIM'
SELECT id, titulo
FROM pecas
WHERE to_tsvector('portuguese', corpo) @@ websearch_to_tsquery('portuguese', 'fantasma perdido')
ORDER BY ts_rank(to_tsvector('portuguese', corpo), websearch_to_tsquery('portuguese', 'fantasma perdido')) DESC, id;
FIM
