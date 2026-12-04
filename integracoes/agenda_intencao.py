"""Detecta pedidos de Google Agenda e se são leitura ou escrita.

Não chama rede, não acessa credenciais e não executa escrita.
"""
import re

LEITURAS = (
    r"\bagenda\b", r"\bcalend[aá]rio\b", r"\bcompromissos?\b",
    r"\breuni(?:[ãa]o|[õo]es)\b", r"\beventos?\b", r"\bhor[aá]rios? livres?\b",
    r"\bdisponibilidade\b",
)
ESCRITAS = (
    r"\b(?:agende|agendar|marque|marcar|crie|criar|adicione|adicionar)\b",
    r"\b(?:exclua|excluir|delete|deletar|cancele|cancelar|remarque|remarcar)\b",
    r"\b(?:altere|alterar|edite|editar|mude|mudar)\b",
)

def identificar(texto):
    pedido = str(texto or "").lower()
    if not any(re.search(p, pedido) for p in LEITURAS):
        return None
    if any(re.search(p, pedido) for p in ESCRITAS):
        return {"permitido": False, "aviso": "Com o Codex, só consigo consultar o Google Agenda. Para marcar ou alterar compromissos, use o Claude como cérebro."}
    return {"permitido": True}
