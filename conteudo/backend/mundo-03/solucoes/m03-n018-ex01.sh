psql palco <<'FIM'
UPDATE pecas SET preco = 0 WHERE titulo = 'Ensaio aberto';
UPDATE pecas SET preco = 9 WHERE titulo = 'Otelo';
DELETE FROM reservas WHERE nome = 'TESTE';
FIM
