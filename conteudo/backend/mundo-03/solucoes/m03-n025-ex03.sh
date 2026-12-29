cd ~
psql palco <<'FIM'
CREATE TABLE manha (LIKE reservas);
\copy manha FROM manha.csv CSV HEADER
INSERT INTO reservas SELECT * FROM manha WHERE id <> 5 AND id NOT IN (SELECT id FROM reservas);
DROP TABLE manha;
FIM
