sudo sed -i 's/^\(base\|estado\)\( *\)0.0.0.0  /\1\2127.0.0.1/; /^impressora/d' /etc/servicos.conf
reinicia-servicos
