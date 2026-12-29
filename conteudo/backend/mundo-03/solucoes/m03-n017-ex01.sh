cat > ~/porta.sql <<'FIM'
SELECT r.nome, p.titulo, r.lugares
FROM reservas r
JOIN sessoes s ON s.id = r.sessao
JOIN pecas p ON p.id = s.peca
ORDER BY r.nome;
FIM
