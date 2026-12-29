psql palco -c "CREATE INDEX ON criticas USING gin (to_tsvector('portuguese', corpo))"
