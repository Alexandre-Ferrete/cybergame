psql palco <<'FIM'
UPDATE adereco SET ficha = ficha || '{"embalado": true}' WHERE ficha->>'material' = 'vidro';
FIM
