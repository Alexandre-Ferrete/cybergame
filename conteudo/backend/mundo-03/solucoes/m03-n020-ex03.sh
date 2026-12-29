cat > ~/cheias.sql <<'FIM'
SELECT s.id, a.nome, sum(r.lugares) - a.lotacao
FROM sessoes s
JOIN salas a ON a.id = s.sala
JOIN reservas r ON r.sessao = s.id
GROUP BY s.id, a.id
HAVING sum(r.lugares) > a.lotacao
ORDER BY s.id;
FIM
