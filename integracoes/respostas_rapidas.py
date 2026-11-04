"""Respostas sociais instantaneas, sem Codex, rede ou acesso a dados pessoais.

Intencionalmente conservador: somente frases completas e conhecidas.
Perguntas com contexto, tarefas ou ferramentas passam pelo cerebro principal.
"""
import re
import unicodedata

def _normalizar(texto):
    texto = unicodedata.normalize("NFKD", str(texto or "").casefold())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[^a-z0-9\s]", " ", texto)
    texto = re.sub(r"\s+", " ", texto).strip()
    texto = re.sub(r"^(?:ei |ola |oi )?jarvis\s+", "", texto)
    texto = re.sub(r"\s+jarvis$", "", texto)
    return texto.strip()

RESPOSTAS = {
    "oi": "Olá! Estou ouvindo.",
    "ola": "Olá! Como posso ajudar?",
    "e ai": "Estou aqui! O que você precisa?",
    "bom dia": "Bom dia! Como posso ajudar?",
    "boa tarde": "Boa tarde! Como posso ajudar?",
    "boa noite": "Boa noite! Como posso ajudar?",
    "tudo bem": "Tudo certo por aqui! E com você?",
    "tudo bem com voce": "Tudo certo por aqui! E com você?",
    "como voce esta": "Estou pronto para ajudar!",
    "como vai voce": "Estou aqui e pronto para ajudar!",
    "obrigado": "Por nada!",
    "obrigada": "Por nada!",
    "muito obrigado": "Disponha!",
    "muito obrigada": "Disponha!",
    "valeu": "Por nada!",
    "beleza": "Combinado!",
    "perfeito": "Perfeito!",
    "show": "Ótimo!",
    "entendi": "Certo!",
    "ok": "Certo!",
    "certo": "Certo!",
    "ta bom": "Combinado!",
    "ate logo": "Até logo!",
    "tchau": "Até mais!",
    "quem e voce": "Sou o JARVIS, seu assistente pessoal.",
    "qual e seu nome": "Meu nome é JARVIS.",
    "qual seu nome": "Meu nome é JARVIS.",
    "voce esta ai": "Estou aqui!",
    "esta me ouvindo": "Sim, estou ouvindo!",
    "consegue me ouvir": "Sim! Estou ouvindo.",
}

def responder(texto):
    normalizado = _normalizar(texto)
    if not normalizado or len(normalizado) > 42:
        return None
    from integracoes.estilo_chat import ler
    prefs = ler()
    if prefs.get('instrucao'):
        return None  # Respeita instruções de estilo personalizadas também nos atalhos.
    # Perguntas puramente locais de hora/data não precisam de IA nem de rede.
    from datetime import datetime
    if normalizado in ('que horas sao', 'qual e a hora', 'qual horario agora',
                       'que horas sao agora', 'qual a hora agora'):
        agora = datetime.now().astimezone()
        return f'Agora são {agora.hour} horas e {agora.minute:02d} minutos.'
    if normalizado in ('que dia e hoje', 'qual a data de hoje', 'qual e a data de hoje'):
        agora = datetime.now().astimezone()
        return f'Hoje é dia {agora.day} de {("janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro")[agora.month - 1]} de {agora.year}.'
    resposta = RESPOSTAS.get(normalizado)
    if resposta is None:
        return None
    # Honra o estilo salvo sem comprometer os ajustes personalizados.
    from integracoes.estilo_chat import ler
    prefs = ler()
    if prefs.get("instrucao"):
        return None  # instruções personalizadas exigem interpretação pelo cérebro.
    if prefs.get("tom") == "formal" and normalizado in ("oi", "ola", "e ai"):
        return "Olá. Como posso auxiliá-lo?"
    if prefs.get("tom") == "gentil" and normalizado in ("oi", "ola"):
        return "Olá! Que bom falar com você. Como posso ajudar?"
    if prefs.get("tom") == "direto" and normalizado in ("oi", "ola"):
        return "Olá! Pode falar."
    return resposta
