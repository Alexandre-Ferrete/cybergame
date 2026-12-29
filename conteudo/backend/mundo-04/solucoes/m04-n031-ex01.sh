cat > ~/frageis.sql <<'FIM'
SELECT nome, ficha->>'peso'
FROM adereco
WHERE ficha->>'material' = 'vidro' AND (ficha->>'peso')::numeric > 2
ORDER BY (ficha->>'peso')::numeric DESC;
FIM
