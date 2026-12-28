{ echo tipo,valor; echo dominio,catalogos.casa-da-cera.test; echo dominio,encera.test; echo ip,203.0.113.120; echo sha256,$(sha256sum < ~/amostra.bin | cut -d' ' -f1); } > ~/partilha.csv
