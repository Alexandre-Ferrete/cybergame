cat > ~/site/app.ts <<'FIM'
type Estado = "aberta" | "fechada" | "em obras";

function aviso(estado: Estado): string {
  switch (estado) {
    case "aberta": return "Pode entrar.";
    case "fechada": return "Volte amanhã.";
    case "em obras": return "Traga capacete.";
  }
}

function linha(texto: string): void {
  const p = document.createElement("p");
  p.textContent = texto;
  document.body.append(p);
}

linha(aviso("aberta"));
linha(aviso("em obras"));
FIM
sleep 1        # o app.js nasce a seguir
