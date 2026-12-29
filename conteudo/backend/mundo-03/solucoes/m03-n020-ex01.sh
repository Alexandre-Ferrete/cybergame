psql palco <<'FIM'
DELETE FROM reservas WHERE id NOT IN (SELECT min(id) FROM reservas GROUP BY sessao, nome);
ALTER TABLE reservas ADD UNIQUE (sessao, nome);
FIM
