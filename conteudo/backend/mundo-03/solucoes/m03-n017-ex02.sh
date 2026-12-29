sed -i 's/^JOIN/LEFT JOIN/; s/sum(r.lugares)/coalesce(sum(r.lugares), 0)/' ~/vendas.sql
