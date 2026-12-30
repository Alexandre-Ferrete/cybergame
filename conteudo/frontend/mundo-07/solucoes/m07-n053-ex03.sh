cat > ~/site/app.ts <<'FIM'
type Tamanho = "pequeno" | "médio" | "grande";

function preco(tamanho: Tamanho): number {
  if (tamanho === "pequeno") return 2;
  if (tamanho === "médio") return 4;
  return 6;
}

function linha(texto: string): void {
  const p = document.createElement("p");
  p.textContent = texto;
  document.body.append(p);
}

linha("Saco pequeno: " + preco("pequeno") + " euros");
linha("Saco grande: " + preco("grande") + " euros");
FIM
sleep 1        # o app.js nasce a seguir
