psql palco <<'FIM'
CREATE TABLE elenco (peca int REFERENCES pecas, ator text, PRIMARY KEY (peca, ator));
INSERT INTO elenco SELECT p.id, a FROM pecas p, string_to_table(p.atores, ', ') a;
ALTER TABLE pecas DROP COLUMN atores;
FIM
