psql palco <<'FIM'
CREATE TABLE clientes (id int GENERATED ALWAYS AS IDENTITY PRIMARY KEY, nome text NOT NULL, telefone text NOT NULL);
INSERT INTO clientes (nome, telefone) SELECT DISTINCT nome, telefone FROM vendas;
ALTER TABLE vendas ADD COLUMN cliente int REFERENCES clientes;
UPDATE vendas v SET cliente = c.id FROM clientes c WHERE c.nome = v.nome AND c.telefone = v.telefone;
ALTER TABLE vendas DROP COLUMN nome, DROP COLUMN telefone;
FIM
