psql palco -c 'DROP TABLE salas'
cat > ~/migracoes/004_salas.sql <<'FIM'
BEGIN;
CREATE TABLE salas (id int PRIMARY KEY, nome text NOT NULL);
INSERT INTO salas VALUES (1, 'Grande'), (2, 'Cave');
ALTER TABLE sessoes ADD COLUMN sala int NOT NULL DEFAULT 1 REFERENCES salas;
COMMIT;
FIM
~/migra
