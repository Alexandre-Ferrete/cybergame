sed -i 's|"GET " + self.path)|"GET " + self.path, self.headers.get("traceparent"))|; s|^\( *\)pedido = urllib.*|&\n\1pedido.add_header("traceparent", passo.traceparent())|' ~/montra.py
reinicia-montra
