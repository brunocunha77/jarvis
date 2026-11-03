"""Preferências de conversa ajustáveis por mensagens de texto ou voz.
Salvas somente em .estado/estilo_chat.json, fora do Git. Sem editar prompts em código.
"""
import json
import re
import threading
from pathlib import Path

ARQUIVO = Path(__file__).resolve().parent.parent / ".estado" / "estilo_chat.json"
_TRAVA = threading.RLock()
PADRAO = {"tom": "natural", "tamanho": "curto", "tratamento": "voce", "instrucao": ""}

def ler():
    with _TRAVA:
        try:
            dado = json.loads(ARQUIVO.read_text(encoding="utf-8"))
            return {**PADRAO, **{k: v for k, v in dado.items() if k in PADRAO}}
        except (FileNotFoundError, ValueError, OSError, TypeError):
            return PADRAO.copy()

def salvar(dados):
    with _TRAVA:
        ARQUIVO.parent.mkdir(parents=True, exist_ok=True)
        novo = {**PADRAO, **{k:v for k,v in dados.items() if k in PADRAO}}
        tmp = ARQUIVO.with_suffix(".tmp")
        tmp.write_text(json.dumps(novo, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(ARQUIVO)
        return novo

def instrucao_sistema():
    p = ler()
    tom = {"direto":"Seja objetivo, sem introduções nem rodeios.",
           "gentil":"Fale com gentileza, cordialidade e acolhimento, sem exageros.",
           "natural":"Fale naturalmente, com clareza e educação.",
           "formal":"Use tom profissional e formal.",
           "descontraido":"Use tom descontraído e simples."}.get(p["tom"], "")
    tamanho = {"curto":"Prefira uma ou duas frases.",
               "detalhado":"Explique com mais detalhes quando necessário.",
               "normal":"Seja claro, com extensão proporcional à pergunta."}.get(p["tamanho"], "")
    tratamento = "Não chame o usuário de Senhor." if p["tratamento"]=="voce" else "Pode tratar o usuário por Senhor."
    extra = str(p.get("instrucao") or "")[:350]
    return "Preferências do usuário: "+tom+" "+tamanho+" "+tratamento+(" Instrução adicional de estilo: "+extra if extra else "")

def adaptar_resposta_factual(frase):
    """Aplica tom às respostas determinísticas do WhatsApp sem inventar dados."""
    p = ler()
    if p["tom"] == "gentil":
        return "Claro! " + frase
    if p["tom"] == "formal":
        return "Segue a informação solicitada. " + frase
    if p["tom"] == "direto":
        frase = re.sub(r"^(?:Encontrei conversas recentes com: |As conversas que podem estar aguardando sua resposta são: )", "", frase)
    return frase

def aplicar(texto):
    """Devolve resposta de confirmação se a fala for pedido de alteração; senão None."""
    frase = texto.strip()
    s = frase.casefold()
    prefixo = r"(?:jarvis[,.! ]+)?"
    consulta = re.fullmatch(prefixo+r"(?:qual (?:é |e )?(?:seu|o) (?:estilo|tom)|como (?:você|voce) (?:está|esta) configurado|quais são suas preferências)[?!. ]*", s)
    if consulta:
        p = ler()
        return f"Meu estilo está configurado como {p['tom']}, com respostas {p['tamanho']}."
    if re.fullmatch(prefixo+r"(?:volte ao (?:seu )?(?:jeito|estilo|tom) (?:normal|padrão|padrao)|restaure (?:seu )?(?:estilo|tom) padrão|redefina (?:seu )?estilo|apague minhas preferências de estilo)[?!. ]*", s):
        salvar(PADRAO)
        return "Voltei ao meu estilo padrão. Vou manter esse jeito nas próximas conversas."
    novo = ler()
    mudanca = None
    # Ajustes explícitos da forma de falar. Não interceptar perguntas comuns.
    if re.search(r"(?:seja|fique|responda|fale|quero que (?:você|voce) (?:seja|fale|responda)|prefiro que (?:você|voce) (?:seja|fale|responda)).{0,45}\b(?:mais )?(?:direto|objetivo|conciso|curto|breve)\b", s):
        novo["tom"] = "direto"; novo["tamanho"] = "curto"; mudanca = "mais direto e objetivo"
    elif re.search(r"(?:seja|fique|responda|fale|quero que (?:você|voce) (?:seja|fale|responda)).{0,50}\b(?:mais )?(?:gentil|educado|carinhoso|acolhedor|simpático|simpatico)\b", s):
        novo["tom"] = "gentil"; mudanca = "mais gentil"
    elif re.search(r"(?:seja|fique|responda|fale).{0,35}\b(?:mais )?(?:formal|profissional)\b", s):
        novo["tom"] = "formal"; mudanca = "mais formal"
    elif re.search(r"(?:seja|fique|responda|fale).{0,35}\b(?:mais )?(?:descontraído|descontraido|informal)\b", s):
        novo["tom"] = "descontraido"; mudanca = "mais descontraído"
    elif re.search(r"(?:seja|responda|fale|dê|de).{0,40}\b(?:mais detalhes|detalhadas|detalhado|mais explicações|mais explicacoes)\b", s):
        novo["tamanho"] = "detalhado"; mudanca = "mais detalhado"
    elif re.search(r"(?:não|nao) (?:me )?chame de senhor", s):
        novo["tratamento"] = "voce"; mudanca = "sem chamar você de Senhor"
    elif re.search(r"(?:pode )?me chame de senhor", s):
        novo["tratamento"] = "senhor"; mudanca = "tratando você por Senhor"
    else:
        # Personalização declarada: apenas instruções de estilo, não comandos operacionais.
        m = re.fullmatch(prefixo+r"(?:ajuste (?:seu |o )?estilo para|configure (?:seu |o )?tom para|guarde esta instrução de estilo|guarde esta instrucao de estilo|personalize seu jeito de falar para)\s*[:\-]?\s*(.{5,350})", frase, re.I|re.S)
        if m:
            instrucao=m.group(1).strip().strip(".")
            if re.search(r"\b(?:token|senha|chave|api key|envie|apague|exclua|execute|terminal|script|comando)\b", instrucao, re.I):
                return "Posso guardar preferências de linguagem e personalidade, não ordens de acesso ou execução."
            novo["instrucao"] = instrucao
            mudanca = "com a instrução de estilo personalizada"
    if mudanca is None:
        return None
    salvar(novo)
    return "Combinado. A partir de agora vou falar "+mudanca+". Essa preferência ficou salva."
