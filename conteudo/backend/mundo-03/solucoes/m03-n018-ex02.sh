psql palco <<'FIM'
DELETE FROM reservas WHERE nome IS NULL OR lugares < 1 OR peca NOT IN (SELECT id FROM pecas);
ALTER TABLE reservas ALTER COLUMN nome SET NOT NULL;
ALTER TABLE reservas ADD CHECK (lugares > 0);
ALTER TABLE reservas ADD FOREIGN KEY (peca) REFERENCES pecas;
FIM
