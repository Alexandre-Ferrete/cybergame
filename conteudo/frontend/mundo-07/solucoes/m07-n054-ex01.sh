cat > ~/site/app.ts <<'FIM'
function linha(texto: string): void {
  const p = document.createElement("p");
  p.textContent = texto;
  document.body.append(p);
}

const botao = document.querySelector("#luz");
if (botao) {
  botao.addEventListener("click", () => linha("Luz acesa"));
}

linha("Aberto das 10 às 18");
FIM
sleep 1        # o app.js nasce a seguir
