"""Respostas factuais rápidas para demonstração por voz.
Sem extrapolação do modelo: frases construídas só com dados recebidos do MCP.
"""
import json
import re

def _json_apos_cabecalho(s, prefixo):
    pos=s.find(prefixo)
    if pos < 0:
        return None
    try:
        return json.loads(s[pos:])
    except (TypeError, ValueError):
        return None

def _nome(chat, mostrar_numero=False):
    nome = str(chat.get("name") or "").strip()
    if mostrar_numero:
        numero = str(chat.get("phone_display") or "").strip()
        if numero:
            return (nome + ": " + numero) if nome and not re.fullmatch(r"[+\d\s().-]{7,}", nome) else numero
        return nome or str(chat.get("chat_jid") or "contato sem nome")
    # Não anunciar números, mesmo quando vêm embutidos no nome do contato.
    nome = re.sub(r"\+?\d[\d\s().-]{7,}\d", "", nome).strip(" -+()")
    if nome and not re.fullmatch(r"[+\d\s().-]{7,}", nome) and not re.search(r"@(?:lid|s\.whatsapp\.net|g\.us)$", nome):
        return nome
    return "contato sem nome cadastrado"

def _limpar(s, tamanho=140):
    return " ".join(str(s or "").split())[:tamanho]

def resposta_factual(ferramenta, conteudo, pedido=""):
    from integracoes.estilo_chat import ler
    preferencias = ler()
    mostrar_numero = bool(re.search(r"(?:número|numero|telefone|contato completo|identificador)", pedido, re.I))
    def nome(c):
        return _nome(c, mostrar_numero=mostrar_numero)
    if ferramenta == "get_recent_chats":
        chats=_json_apos_cabecalho(conteudo,"[")
        if not isinstance(chats,list):
            return "Não consegui interpretar a lista de conversas do WhatsApp."
        if not chats:
            return "Não encontrei conversas recentes no WhatsApp."
        nomes=[nome(c) for c in chats[:5]]
        return "Encontrei conversas recentes com: " + "; ".join(nomes) + "."
    if ferramenta == "read_chat_history":
        dados=_json_apos_cabecalho(conteudo,"{")
        if not isinstance(dados,dict):
            return "O WhatsApp respondeu, mas não consegui interpretar o histórico."
        nome_contato=nome(dados.get("chat") or {})
        mensagens=dados.get("messages") or []
        if not mensagens:
            return "Não encontrei mensagens recentes na conversa com "+nome_contato+"."
        partes=[]
        for item in mensagens[:3]:
            msg=_limpar(item.get("text"),180)
            if msg:
                partes.append(msg)
        if not partes:
            return "Encontrei a conversa com "+nome_contato+", mas as últimas mensagens não têm texto disponível."
        return "As mensagens recentes na conversa com "+nome_contato+" são: " + "; depois, ".join(partes) + "."
    if ferramenta == "get_unanswered_chats":
        arr=_json_apos_cabecalho(conteudo,"[")
        if isinstance(arr,list):
            if not arr:
                return "Não encontrei conversas aguardando resposta no período consultado."
            from integracoes.rotinas import eh_importante
            nomes = [nome(a) for a in arr]
            importantes = [n for n in nomes if n != "contato sem nome cadastrado" and eh_importante(n)]
            outros = [n for n in nomes if n not in importantes]
            sem_nome = outros.count("contato sem nome cadastrado")
            com_nome = [n for n in outros if n != "contato sem nome cadastrado"][:5]
            partes = []
            if importantes:
                partes.append("Importantes esperando sua resposta: " + "; ".join(importantes[:5]) + ".")
            if com_nome:
                partes.append(("Também aguardam: " if importantes else "Aguardam sua resposta: ") + "; ".join(com_nome) + ".")
            if sem_nome:
                plural = sem_nome > 1
                partes.append((f"E {sem_nome} contato{'s' if plural else ''} sem nome cadastrado." if partes else
                               f"{sem_nome} contato{'s' if plural else ''} sem nome cadastrado "
                               f"{'aguardam' if plural else 'aguarda'} sua resposta."))
            return " ".join(partes)
    if ferramenta == "search_contacts":
        arr=_json_apos_cabecalho(conteudo,"[")
        if isinstance(arr,list) and not arr:
            return "Não encontrei esse contato no WhatsApp. Tente o nome ou número cadastrado."
        return "Encontrei contatos possíveis. Me diga o nome completo ou o número para consultar o histórico correto."
    if ferramenta == "search_messages":
        dados = _json_apos_cabecalho(conteudo, "{")
        if not isinstance(dados, dict):
            return "O WhatsApp respondeu, mas não consegui interpretar a busca."
        msgs = dados.get("messages") or []
        if not msgs:
            return "Não encontrei mensagens com esse assunto no WhatsApp."
        chats = dados.get("chats") or {}
        partes = []
        for m in msgs[:3]:
            chat = chats.get(m.get("chat_jid")) or {}
            quem = nome(chat) if chat else "contato sem nome cadastrado"
            quando = str(m.get("timestamp") or "")[:10]
            try:
                import datetime as _dt
                quando = _dt.datetime.fromisoformat(str(m.get("timestamp")).replace("Z", "+00:00")).astimezone().strftime("%d/%m às %H:%M")
            except ValueError:
                pass
            texto_msg = _limpar(re.sub(r"\+?\d[\d\s().-]{7,}\d", "[número]", str(m.get("text") or "")), 160)
            partes.append(f"{quem}, em {quando}: {texto_msg}")
        inicio = "Encontrei esta mensagem: " if len(partes) == 1 else f"Encontrei {len(msgs)} mensagens. As mais recentes: "
        return inicio + "; ".join(partes) + "."
    return None
