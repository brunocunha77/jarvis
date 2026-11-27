"""Cliente JARVIS do WhatsApp MCP, exclusivamente de leitura.
Nenhuma operação de envio, marcação como lido ou reação é permitida.
"""
import json
import re
import subprocess
import threading
from pathlib import Path

NODE_SCRIPT = Path(__file__).with_name("whatsapp_readonly.mjs")
NODE_PERSISTENTE = Path(__file__).with_name("whatsapp_persistente.mjs")
_PROCESSO = None
_LOCK = threading.Lock()
READ_TOOLS = frozenset({"get_session_status", "get_recent_chats", "get_unanswered_chats",
                        "read_chat_history", "search_messages", "search_contacts"})

def executar(nome, argumentos=None, timeout=65):
    if nome not in READ_TOOLS:
        raise ValueError("Ação proibida: somente leitura do WhatsApp.")
    global _PROCESSO
    with _LOCK:
        if _PROCESSO is None or _PROCESSO.poll() is not None:
            _PROCESSO = subprocess.Popen(["node", str(NODE_PERSISTENTE)],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                text=True, encoding="utf-8", errors="replace", bufsize=1)
        try:
            _PROCESSO.stdin.write(json.dumps({"name":nome,"args":argumentos or {}},ensure_ascii=False)+chr(10))
            _PROCESSO.stdin.flush()
            linha = _PROCESSO.stdout.readline().strip()
            if not linha:
                raise RuntimeError("Conexão WhatsApp encerrada; tente novamente.")
            resposta = json.loads(linha)
        except (OSError, ValueError) as e:
            _PROCESSO = None
            raise RuntimeError("Falha no processo WhatsApp MCP.") from e
    if not resposta.get("ok"):
        raise RuntimeError("WhatsApp MCP: " + str(resposta.get("error") or
                           resposta.get("result", {}).get("content", "falha"))[:160])
    textos = [c.get("text", "") for c in resposta.get("result", {}).get("content", [])
              if c.get("type") == "text"]
    return "\n".join(textos)[:14000] or "Nenhum resultado encontrado."

def identificar(pedido):
    frase = pedido.strip()
    l = frase.lower()
    if not re.search(r"whats\s?app|zap|mensage(?:m|ns)|conversas? (?:com|do|da|de)|chats?", l):
        return None
    # Só ORDENS de escrever bloqueiam (imperativo/infinitivo). Perguntas no passado
    # ("quem mandou", "o que ele enviou", "ela apagou?") são leitura e passam.
    if re.search(r"\b(?:envie|envia|enviar|enviem|mande|manda|mandar|mandem|apague|apaga|apagar|exclua|exclui|"
                 r"excluir|delete|deleta|deletar|remova|remove|remover|encaminhe|encaminha|encaminhar|"
                 r"(?:responda|responde|responder|escreva|escreve|escrever)\s+(?:para|pra|pro|ao?|à|o|a)\b|"
                 r"marque\s+como\s+lid|marca\s+como\s+lid|marcar\s+como\s+lid)", l) \
            and not re.search(r"\bquem\s+(?:me\s+|te\s+|nos\s+)?(?:manda|envia)\b", l):
        return ("bloqueio_escrita", {})
    m = re.search(r"\bo\s+que\s+(?:o|a)\s+([\wÀ-ÿ]{2,30}(?:\s+[\wÀ-ÿ]{2,30})?)\s+(?:me\s+)?(?:enviou|mandou|falou|disse|"
                  r"escreveu|respondeu|pediu|perguntou)", frase, re.I)
    if m:
        return ("chat_de_contato", {"nome": m.group(1).strip()})
    m = re.search(r"\bquem\s+(?:foi\s+que\s+)?(?:me\s+|te\s+|nos\s+)?(?:mandou|enviou|passou|pediu|falou|mencionou|"
                  r"perguntou|cobrou)\s+(?:sobre\s+)?(?:a|o|as|os|uma|um|minha|meu|essa|esse|aquela|aquele)?\s*"
                  r"([\wÀ-ÿ0-9 -]{2,50})", frase, re.I)
    if m:
        termo = re.split(r"\s+(?:no|pelo|pro|para|pra|ontem|hoje|semana)\b", m.group(1), flags=re.I)[0].strip(" ?.!,")
        if termo:
            return ("search_messages", {"query": termo, "limit": 12})
    if re.search(r"sem resposta|pendentes?|esperando (?:a |minha |uma )?resposta|aguardando (?:a |minha )?resposta|preciso responder|quem devo responder", l):
        return ("get_unanswered_chats", {"hours_ago": 24})
    m = re.search(r"(?:mensagens?|conversas?|hist[oó]rico|chat) (?:com|do|da|de) ([\wÀ-ÿ0-9 +()-]{2,55})", frase, re.I)
    if m:
        nome = re.split(r"\s+(?:hoje|ontem|no whatsapp|do whatsapp|sobre|que|recentes|da semana)\b", m.group(1), flags=re.I)[0].strip(" ?.!,")
        if nome and nome.lower() not in ("whatsapp", "zap", "hoje", "ontem"):
            return ("chat_de_contato", {"nome": nome})
    m = re.search(r"(?:sobre|contendo|procur(?:a|e)|buscar|pesquis(?:a|e))\s+[\"']?([\wÀ-ÿ0-9 -]{3,65})", frase, re.I)
    if m:
        return ("search_messages", {"query": m.group(1).strip(" ?.!,\"'"), "limit": 12})
    return ("get_recent_chats", {"limit": 10})

def _extrair_contatos(texto):
    # O provedor devolve um cabeçalho textual antes de um array JSON.
    inicio = texto.find("[")
    if inicio < 0:
        return []
    try:
        dados = json.loads(texto[inicio:])
        return dados if isinstance(dados, list) else []
    except ValueError:
        return []

def consultar(pedido):
    decisao = identificar(pedido)
    if decisao is None:
        return None
    nome, parametros = decisao
    if nome == "bloqueio_escrita":
        return {"ferramenta": "erro_leitura", "conteudo":
                "Não posso fazer isso, Senhor. Meu acesso ao WhatsApp é somente leitura: não envio, não apago e não altero mensagens."}
    try:
        if nome == "chat_de_contato":
            texto = executar("search_contacts", {"query": parametros["nome"]})
            contatos = _extrair_contatos(texto)
            if len(contatos) == 1:
                contato = contatos[0]
                jid = contato.get("canonical_jid") or contato.get("chat_jid") or contato.get("phone_jid")
                if jid:
                    historico = executar("read_chat_history", {"jid": jid, "limit": 12})
                    return {"ferramenta": "read_chat_history", "conteudo": historico}
            if len(contatos) > 1:
                return {"ferramenta": "search_contacts", "conteudo":
                        "Há mais de um contato correspondente. Peça ao usuário para especificar qual.\n"+texto[:4500]}
            recentes = _extrair_contatos(executar("get_recent_chats", {"limit": 30}))
            nome_alvo = parametros["nome"].casefold()
            encontrados = [c for c in recentes
                           if nome_alvo in str(c.get("name") or "").casefold()
                           or nome_alvo in str(c.get("phone_display") or "").casefold()]
            if len(encontrados) == 1:
                jid = encontrados[0].get("canonical_jid") or encontrados[0].get("chat_jid")
                if jid:
                    historico = executar("read_chat_history", {"jid": jid, "limit": 12})
                    return {"ferramenta": "read_chat_history", "conteudo": historico}
            if len(encontrados) > 1:
                return {"ferramenta": "get_recent_chats", "conteudo":
                        "Mais de uma conversa corresponde ao nome. Peça especificação."}
            return {"ferramenta": "search_contacts", "conteudo": texto}
        resultado = executar(nome, parametros)
        if nome == "search_messages" and re.search(r"Showing 0 |No messages|\"messages\":\s*\[\]", resultado):
            palavras = [p for p in re.findall(r"[\wÀ-ÿ0-9]{3,}", parametros["query"])
                        if p.lower() not in ("chave", "mensagem", "mensagens", "whatsapp", "que", "uma", "foi")]
            if palavras and palavras[-1].lower() != parametros["query"].lower():
                resultado = executar(nome, dict(parametros, query=palavras[-1]))
        return {"ferramenta": nome, "conteudo": resultado}
    except (RuntimeError, subprocess.TimeoutExpired, OSError) as exc:
        return {"ferramenta": "erro_leitura", "conteudo": "Falha na consulta do WhatsApp: " + str(exc)[:170]}
