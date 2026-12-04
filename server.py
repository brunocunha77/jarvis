#!/usr/bin/env python3
"""JARVIS: assistente de voz em cima do Claude Code ou Codex.

Você segura a barra de espaço e fala. O áudio vira texto (whisper local ou
ElevenLabs Scribe ou Whisper local), o texto vai pra uma sessão do Claude Code aberta
na sua pasta de trabalho, e a resposta volta falada (ElevenLabs ou voz grátis Edge).

Só usa a biblioteca padrão do Python (3.9+). Rodar:  python3 server.py
"""
import json
import os
import queue
import random
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import urllib.error
import urllib.request
import uuid
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
WEB = RAIZ / "web"
ESTADO = RAIZ / ".estado"


# ---------------------------------------------------------------- configuração

_CODEX_CACHE = []


def achar_codex():
    """Acha o Codex: no PATH (CLI via npm) ou dentro do app Codex Desktop do Windows (Microsoft Store)."""
    if _CODEX_CACHE:
        return _CODEX_CACHE[0]
    achado = shutil.which("codex")
    if not achado and sys.platform == "win32":
        try:
            pasta = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "(Get-AppxPackage -Name OpenAI.Codex | Sort-Object Version -Descending | Select-Object -First 1).InstallLocation"],
                capture_output=True, text=True, timeout=20,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout.strip()
            candidato = Path(pasta) / "app" / "resources" / "codex.exe" if pasta else None
            if candidato and candidato.exists():
                achado = str(candidato)
        except (OSError, subprocess.TimeoutExpired):
            pass
    if not achado and sys.platform == "darwin":
        # Codex Desktop do Mac traz o CLI dentro do app.
        for base in (Path("/Applications/Codex.app"), Path.home() / "Applications" / "Codex.app"):
            for candidato in (base / "Contents" / "Resources" / "codex",
                              base / "Contents" / "Resources" / "bin" / "codex"):
                if candidato.exists():
                    achado = str(candidato)
                    break
            if achado:
                break
    if achado:
        _CODEX_CACHE.append(achado)
    return achado


def ler_env(caminho):
    valores = {}
    try:
        for linha in Path(caminho).expanduser().read_text(encoding="utf-8").splitlines():
            linha = linha.strip()
            if not linha or linha.startswith("#") or "=" not in linha:
                continue
            k, v = linha.split("=", 1)
            valores[k.strip()] = v.strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    return valores


def carregar_config():
    # Ordem: variável de ambiente > .env do projeto > ~/.config/vortex-marketing/.env
    base = ler_env("~/.config/vortex-marketing/.env")
    base.update(ler_env(RAIZ / ".env"))
    base.update({k: v for k, v in os.environ.items() if k.startswith(("JARVIS_", "ELEVENLABS_", "WHISPER_"))})
    pasta = Path(base.get("JARVIS_PASTA") or Path.home()).expanduser()
    return {
        "pasta": pasta,
        "porta": int(base.get("JARVIS_PORTA", "8790")),
        "cerebro": base.get("JARVIS_CEREBRO", "claude").strip().lower(),
        "modelo": base.get("JARVIS_MODELO", "sonnet"),
        "esforco": base.get("JARVIS_ESFORCO", "low"),
        # leve: o Claude abre numa pasta vazia com a sua pasta anexada (responde em ~1 s);
        # completo: abre direto na sua pasta, carregando o CLAUDE.md e a memória dela (bem mais lento)
        "contexto": base.get("JARVIS_CONTEXTO", "leve"),
        "persona": base.get("JARVIS_PERSONA", "persona.md"),
        "eleven_key": base.get("ELEVENLABS_API_KEY", ""),
        "voz": base.get("JARVIS_VOZ", "xHUwLsLfyqiYOIVTzLRW"),
        "modelo_voz": base.get("JARVIS_MODELO_VOZ", "eleven_flash_v2_5"),
        "velocidade_voz": float(base.get("JARVIS_VELOCIDADE_VOZ", "1.0")),
        "transcricao": base.get("JARVIS_TRANSCRICAO", "auto").strip().lower(),
        # Quem fala: elevenlabs (pago) | edge (grátis, vozes da Microsoft) | auto (ElevenLabs se tiver chave)
        "fala": base.get("JARVIS_FALA", "auto").strip().lower(),
        "voz_edge": base.get("JARVIS_VOZ_EDGE", "pt-BR-AntonioNeural"),
        # Whisper local (JARVIS_TRANSCRICAO=local): base (PC simples) | small (PC bom) | large-v3-turbo (placa NVIDIA)
        "whisper_modelo": base.get("JARVIS_WHISPER_MODELO", "small"),
        "whisper_dispositivo": base.get("JARVIS_WHISPER_DISPOSITIVO", "auto").strip().lower(),
        "whisper_url": base.get("WHISPER_URL", "http://127.0.0.1:8178").rstrip("/"),
        "bloquear": base.get("JARVIS_BLOQUEAR_FERRAMENTAS", ""),
        "aquecer": base.get("JARVIS_AQUECER", "1") == "1",
        "aquecer_atalhos": base.get("JARVIS_AQUECER_ATALHOS", ""),
        "codex_modelo": base.get("JARVIS_CODEX_MODELO", ""),
        "codex_esforco": base.get("JARVIS_CODEX_ESFORCO", "low"),
        "codex_rede": base.get("JARVIS_CODEX_REDE", "0") == "1",
    }


CFG = carregar_config()


def motor_fala():
    """'elevenlabs', 'edge' ou '' (sem voz: responde só em texto)."""
    escolha = CFG["fala"]
    if escolha == "elevenlabs":
        return "elevenlabs" if CFG["eleven_key"] else ""
    if escolha in ("edge", "gratis", "grátis"):
        return "edge"
    return "elevenlabs" if CFG["eleven_key"] else "edge"  # auto


def tem_voz():
    if motor_fala() == "edge":
        import importlib.util
        return importlib.util.find_spec("edge_tts") is not None
    return motor_fala() == "elevenlabs"


PREFS = ESTADO / "preferencias.json"  # o que se escolhe na engrenagem vale mais que o .env


def assinatura_env():
    """Identifica uma nova gravação do .env sem ler ou registrar os segredos."""
    try:
        estado = (RAIZ / ".env").stat()
        return estado.st_mtime_ns, estado.st_size
    except FileNotFoundError:
        return None


ENV_ASSINATURA = assinatura_env()


def carregar_vozes():
    """Só as vozes do motor em uso (no vozes.json, "motor": "edge" marca as grátis)."""
    try:
        todas = json.loads((RAIZ / "vozes.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return []
    motor = motor_fala() or "elevenlabs"
    return [v for v in todas if v.get("motor", "elevenlabs") == motor]


def carregar_preferencias():
    try:
        p = json.loads(PREFS.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return
    if p.get("voz"):
        CFG["voz"] = p["voz"]
    if VOZES and CFG["voz"] not in {v["id"] for v in VOZES}:
        # Trocou de ElevenLabs para a voz grátis (ou o contrário): usa a voz padrão do motor novo.
        padrao = CFG["voz_edge"] if motor_fala() == "edge" else "xHUwLsLfyqiYOIVTzLRW"
        CFG["voz"] = padrao if padrao in {v["id"] for v in VOZES} else VOZES[0]["id"]
    if p.get("velocidade"):
        CFG["velocidade_voz"] = float(p["velocidade"])


def salvar_preferencias():
    ESTADO.mkdir(exist_ok=True)
    PREFS.write_text(json.dumps({"voz": CFG["voz"], "velocidade": CFG["velocidade_voz"]}), encoding="utf-8")


def preparar_vozes():
    global VOZES
    VOZES = carregar_vozes()
    if motor_fala() == "edge":
        CFG["voz"] = CFG["voz_edge"]
    carregar_preferencias()


VOZES = []
preparar_vozes()
AMOSTRA = "Às suas ordens, Senhor. É assim que eu vou falar com o senhor daqui pra frente."


def persona():
    for nome in (CFG.get("persona") or "persona.md", "persona.md", "persona.example.md"):
        p = RAIZ / nome
        if p.exists():
            return p.read_text(encoding="utf-8")
    return ""


# ------------------------------------------------------------ eventos pra tela

class Eventos:
    """Fila de eventos que a página recebe por Server-Sent Events."""

    def __init__(self):
        self.ouvintes = []
        self.lock = threading.Lock()
        self.ultimo_estado = {"tipo": "estado", "estado": "iniciando"}

    def emitir(self, evento):
        if evento.get("tipo") == "estado":
            self.ultimo_estado = evento
        with self.lock:
            for q in list(self.ouvintes):
                q.put(evento)

    def assinar(self):
        q = queue.Queue()
        with self.lock:
            self.ouvintes.append(q)
        q.put(self.ultimo_estado)
        return q

    def sair(self, q):
        with self.lock:
            if q in self.ouvintes:
                self.ouvintes.remove(q)


EVENTOS = Eventos()


def log(registro):
    ESTADO.mkdir(exist_ok=True)
    registro["quando"] = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(ESTADO / "log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")


# --------------------------------------------------- rótulos do que ele está usando

NOMES_SERVIDOR = {
    "geracorte": "GeraCorte",
    "geragrupos": "GeraGrupos",
    "panda-video": "Panda Video",
    "claude_ai_Google_Calendar": "Agenda",
    "claude_ai_Gmail": "Gmail",
    "claude_ai_Google_Drive": "Drive",
}


INTERNAS = {"ToolSearch", "TodoWrite", "BashOutput", "KillShell", "ListMcpResourcesTool", "ReadMcpResourceTool"}


def rotulo_ferramenta(nome, entrada):
    entrada = entrada or {}
    if nome in INTERNAS:
        return None
    if nome.startswith("mcp__"):
        servidor = nome.split("__")[1]
        for chave, rot in NOMES_SERVIDOR.items():
            if chave.lower() in servidor.lower():
                return rot
        return servidor.replace("claude_ai_", "").replace("_", " ")
    if nome == "Bash":
        cmd = entrada.get("command", "")
        if re.search(r"zernio\.py|redes_resumo|isca_resumo", cmd):
            return "Redes sociais"
        if "supabase" in cmd or "psql" in cmd:
            return "Banco de dados"
        if "Memória" in cmd or "/memory" in cmd:
            return "Memória"
        if "TaskNotes" in cmd:
            return "Kanban"
        if re.match(r"\s*(grep|rg|find|cat|head|tail|ls)\b", cmd):
            return "Lendo o vault"
        return "Terminal"
    caminho = str(entrada.get("file_path") or entrada.get("path") or entrada.get("pattern") or "")
    if nome in ("Write", "Edit", "MultiEdit"):
        if "TaskNotes" in caminho:
            return "Kanban"
        return "Escrevendo nota"
    if nome in ("Read", "Grep", "Glob", "LS"):
        if "Memória" in caminho or "memory" in caminho:
            return "Memória"
        if "TaskNotes" in caminho:
            return "Kanban"
        return "Lendo o vault"
    if nome == "Skill":
        return "Skill " + str(entrada.get("skill", ""))
    if nome in ("WebSearch", "WebFetch"):
        return "Internet"
    if nome in ("Task", "Agent"):
        return "Agente"
    return nome


# ---------------------------------------------------------- sessões dos agentes

# Vai junto de cada fala: o modelo tende a se alongar quando acha muita coisa.
LEMBRETE = ("\n\n[modo voz: pergunta simples (conversa, confirmação, algo que você já sabe) = responda direto, "
            "sem aviso e sem ferramenta. Só se precisar de ferramenta, comece com uma frase curta de aviso (até 10 palavras). "
            "Resposta final em no máximo 2 frases curtas, até 30 palavras. Trate-o por Senhor.]")
ESPERA_AVISO = 0.3  # só fala "um instante" se o trabalho com ferramenta passar disso


class TurnoClaude:
    """Uma pergunta em andamento: recebe o aviso rápido e a resposta final."""

    def __init__(self, ao_avisar=None):
        self.fila = queue.Queue()
        self.entregue = False
        self.avisou = False
        self.ao_avisar = ao_avisar
        self.agendado = False
        self.trava = threading.Lock()
        self.marcas = {"envio": time.time()}  # tempos de cada etapa, pro log

    def marcar(self, nome):
        self.marcas.setdefault(nome, round(time.time() - self.marcas["envio"], 2))

    def entregar(self, resultado):
        if not self.entregue:
            self.entregue = True
            self.fila.put(resultado)

    def avisar(self, frase=None):
        """Fala o aviso rápido uma vez só por pergunta (o primeiro gatilho que chegar)."""
        with self.trava:
            if self.avisou or self.entregue or not self.ao_avisar:
                return
            self.avisou = True
        self.ao_avisar(frase)

    def pedir_aviso(self, frase=None):
        """Ele começou a usar ferramenta: se a resposta não sair em ESPERA_AVISO s, avisa."""
        with self.trava:
            if self.avisou or self.agendado:
                return
            self.agendado = True
        relogio = threading.Timer(ESPERA_AVISO, self.avisar, args=(frase,))
        relogio.daemon = True
        relogio.start()


class SessaoClaude:
    """Um processo do Claude Code que fica aberto e recebe uma fala por vez."""

    def __init__(self):
        self.proc = None
        self.lock = threading.Lock()
        self.turno = None
        self.livre = threading.Event()  # o Claude fecha a rodada uns segundos depois da resposta
        self.livre.set()
        self.ferramentas_turno = []

    def comando(self):
        claude = shutil.which("claude") or "claude"
        trava = f'"{sys.executable}" "{RAIZ / "hooks" / "trava.py"}"'
        ajustes = {"hooks": {"PreToolUse": [{"matcher": "*", "hooks": [{"type": "command", "command": trava}]}]}}
        cmd = [
            claude, "-p",
            "--input-format", "stream-json",
            "--output-format", "stream-json",
            "--verbose",
            "--include-partial-messages",  # avisa o fim do texto antes de fechar a rodada
            "--permission-mode", "bypassPermissions",
            "--settings", json.dumps(ajustes),
            "--append-system-prompt", persona() + self.nota_pasta(),
        ]
        if CFG["contexto"] == "leve":
            cmd += ["--add-dir", str(CFG["pasta"])]
        if CFG["modelo"]:
            cmd += ["--model", CFG["modelo"]]
        if CFG["esforco"]:
            cmd += ["--effort", CFG["esforco"]]
        if CFG["bloquear"]:
            cmd += ["--disallowedTools", CFG["bloquear"]]
        return cmd

    def nota_pasta(self):
        return (f"\n\n## Pasta de trabalho\nA pasta de trabalho dele é `{CFG['pasta']}`. Caminhos relativos citados "
                "acima ficam dentro dela. Antes de criar ou mudar algo lá, leia o CLAUDE.md dela (só a parte que interessa).")

    def pasta_de_abertura(self):
        if CFG["contexto"] == "leve":
            leve = RAIZ / "cerebro"  # pasta vazia: o Claude não carrega o CLAUDE.md nem a memória da sua pasta
            leve.mkdir(exist_ok=True)
            return str(leve)
        return str(CFG["pasta"])

    def interromper(self):
        """Barra de espaço no meio do trabalho: o Claude para na hora e a conversa continua."""
        turno = self.turno
        if not self.vivo() or not turno or turno.entregue:
            return False
        try:
            msg = {"type": "control_request", "request_id": uuid.uuid4().hex[:8], "request": {"subtype": "interrupt"}}
            self.proc.stdin.write(json.dumps(msg) + "\n")
            self.proc.stdin.flush()
        except (BrokenPipeError, OSError):
            pass
        turno.entregar({"result": "", "interrompido": True})
        return True

    def iniciar(self):
        ESTADO.mkdir(exist_ok=True)
        env = os.environ.copy()
        env["JARVIS_ESTADO"] = str(ESTADO)
        env["JARVIS_PASTA"] = str(CFG["pasta"])
        self.livre.set()
        self.proc = subprocess.Popen(
            self.comando(), cwd=self.pasta_de_abertura(), env=env,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, bufsize=1, encoding="utf-8",
        )
        threading.Thread(target=self._ler_saida, args=(self.proc,), daemon=True).start()
        threading.Thread(target=self._ler_erros, args=(self.proc,), daemon=True).start()

    def parar(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None

    def vivo(self):
        return self.proc is not None and self.proc.poll() is None

    def _ler_saida(self, proc):
        iniciou = False
        texto_msg = ""  # texto da mensagem que o Claude está escrevendo agora
        for linha in proc.stdout:
            try:
                e = json.loads(linha)
            except ValueError:
                continue
            tipo = e.get("type")
            turno = self.turno
            if tipo == "system" and e.get("subtype") == "init":
                # O Claude manda esse aviso a cada pergunta; só o primeiro de cada processo interessa.
                if not iniciou:
                    iniciou = True
                    servidores = [(m.get("name"), m.get("status")) for m in e.get("mcp_servers", [])]
                    log({"evento": "init", "modelo": e.get("model"), "mcp": servidores,
                         "ferramentas": len(e.get("tools", []))})
            elif tipo == "stream_event":
                ev = e.get("event") or {}
                if ev.get("type") == "message_start":
                    texto_msg = ""
                    if turno:
                        turno.marcar("1a_mensagem_s")
                elif ev.get("type") == "message_delta" and (ev.get("delta") or {}).get("stop_reason") == "end_turn":
                    # Resposta final pronta: entrega já, sem esperar o Claude fechar a rodada.
                    if turno and texto_msg.strip():
                        turno.entregar({"result": texto_msg, "cedo": True})
            elif tipo == "assistant":
                for bloco in e.get("message", {}).get("content", []) or []:
                    if bloco.get("type") == "text":
                        texto_msg = (texto_msg + " " + bloco.get("text", "")).strip()
                    elif bloco.get("type") == "tool_use":
                        if turno:
                            turno.marcar("ferramenta_s")
                        # Texto escrito antes da primeira ferramenta = aviso rápido ("Um instante, Senhor.").
                        # Se ele foi direto pra ferramenta, toca uma frase pronta.
                        if turno:
                            turno.pedir_aviso(texto_msg or None)
                        texto_msg = ""
                        rot = rotulo_ferramenta(bloco.get("name", ""), bloco.get("input"))
                        resumo = json.dumps(bloco.get("input") or {}, ensure_ascii=False)[:160]
                        self.ferramentas_turno.append(f"{bloco.get('name')} {resumo}")
                        if rot:
                            EVENTOS.emitir({"tipo": "ferramenta", "rotulo": rot})
            elif tipo == "result":
                if turno:
                    turno.entregar(e)
                self.livre.set()
        if self.turno:
            self.turno.entregar({"type": "result", "is_error": True, "result": "A sessão do Claude fechou."})
        self.livre.set()

    def _ler_erros(self, proc):
        ESTADO.mkdir(exist_ok=True)
        with open(ESTADO / "claude-erros.log", "a", encoding="utf-8") as f:
            for linha in proc.stderr:
                f.write(linha)
                f.flush()

    def perguntar(self, texto, limite=300, ao_avisar=None, aviso_apos=None):
        with self.lock:
            if not self.vivo():
                self.iniciar()
            espera = time.time()
            self.livre.wait(timeout=20)  # espera o Claude fechar a rodada anterior
            turno = TurnoClaude(ao_avisar)
            turno.marcas["esperou_rodada_s"] = round(time.time() - espera, 2)
            self.turno = turno
            self.livre.clear()
            self.ferramentas_turno = []
            msg = {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": texto + LEMBRETE}]}}
            self.proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
            self.proc.stdin.flush()
            if aviso_apos:  # pergunta de dado: se demorar, fala "Um instante, Senhor."
                relogio = threading.Timer(aviso_apos, turno.avisar)
                relogio.daemon = True
                relogio.start()
            try:
                return turno.fila.get(timeout=limite)
            except queue.Empty:
                self.parar()
                return {"is_error": True, "result": "Senhor, demorei demais e reiniciei a conversa. Pode repetir?"}


class SessaoCodex:
    """Ponte JSON-RPC para o Codex app-server, mantendo uma thread por sessão."""

    def __init__(self):
        self.proc = None
        self.lock = threading.Lock()
        self.escrita = threading.Lock()
        self.turno = None
        self.thread_id = None
        self.turn_id = None
        self.pronto = threading.Event()
        self.erro_inicio = None
        self.ferramentas_turno = []
        self.texto = ""
        self.contador = 10
        self.calendar_app_id = None
        self.apps_ids = {}  # runtimeName -> id dos apps conectados no Codex (ex.: Google Calendar, Gmail)
        self.apps_prontas = threading.Event()
        # Cache efemero somente em memoria, max. 60 s para a mesma consulta.
        self.calendar_cache = {}

    def _id(self):
        self.contador += 1
        return self.contador

    def _enviar(self, mensagem):
        if not self.vivo():
            raise RuntimeError("A sessão do Codex não está ativa.")
        with self.escrita:
            self.proc.stdin.write(json.dumps(mensagem, ensure_ascii=False) + "\n")
            self.proc.stdin.flush()

    def nota_pasta(self):
        return (f"\n\n## Pasta de trabalho\nA pasta de trabalho dele é `{CFG['pasta']}`. Caminhos relativos citados "
                "acima ficam dentro dela. Antes de criar ou mudar algo lá, leia o AGENTS.md dela (só a parte que interessa).")

    def iniciar(self):
        codex = achar_codex()
        if not codex:
            raise RuntimeError("Não achei o Codex (comando 'codex'). Abra o app do Codex e confirme a instalação.")
        ESTADO.mkdir(exist_ok=True)
        self.pronto.clear()
        self.apps_prontas.clear()
        self.calendar_app_id = None
        self.erro_inicio = None
        self.thread_id = None
        # Bloqueio real no processo Codex: tools de escrita nao ficam habilitadas.
        # -c se aplica apenas ao filho do JARVIS, nao muda o Codex Desktop do aluno.
        ferramentas_escrita_agenda = (
            "create_event", "update_event", "delete_event",
            "respond_event", "set_event_label_silently",
        )
        cmd = [codex]
        for ferramenta in ferramentas_escrita_agenda:
            cmd.extend(["-c", f"apps.google_calendar.tools.{ferramenta}.enabled=false"])
        cmd.append("app-server")
        self.proc = subprocess.Popen(
            cmd, cwd=str(CFG["pasta"]),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, bufsize=1, encoding="utf-8",
        )
        threading.Thread(target=self._ler_saida, args=(self.proc,), daemon=True).start()
        threading.Thread(target=self._ler_erros, args=(self.proc,), daemon=True).start()
        self._enviar({
            "method": "initialize", "id": 1,
            "params": {"clientInfo": {"name": "jarvis", "title": "JARVIS", "version": "1.0.0"}},
        })
        if not self.pronto.wait(timeout=25):
            self.parar()
            raise RuntimeError("O Codex não respondeu ao iniciar. Confira se você está logado no app/CLI do Codex.")
        if self.erro_inicio:
            erro = self.erro_inicio
            self.parar()
            raise RuntimeError(erro)

    def parar(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None
        self.thread_id = None
        self.turn_id = None

    def vivo(self):
        return self.proc is not None and self.proc.poll() is None

    def _criar_thread(self):
        params = {
            "cwd": str(CFG["pasta"].resolve()),
            "approvalPolicy": "on-request",
            "sandbox": "workspace-write",
            "developerInstructions": persona() + self.nota_pasta(),
            "serviceName": "jarvis",
        }
        if CFG["codex_modelo"]:
            params["model"] = CFG["codex_modelo"]
        self._enviar({"method": "thread/start", "id": 2, "params": params})

    def _responder_aprovacao(self, mensagem):
        """A mesma confirmação por voz do JARVIS libera apenas a ação em curso."""
        metodo = mensagem.get("method", "")
        if metodo not in ("tool/requestUserInput", "mcpServer/elicitation/request") and not metodo.endswith("requestApproval"):
            return False
        confirmado = (ESTADO / "confirmado").exists()
        if metodo in ("item/commandExecution/requestApproval", "item/fileChange/requestApproval"):
            resultado = {"decision": "accept" if confirmado else "decline"}
        elif metodo == "item/permissions/requestApproval":
            resultado = {"permissions": {}}
        elif metodo == "tool/requestUserInput":
            resultado = {"answers": {}}
        else:
            resultado = {"action": "decline", "content": None}
        self._enviar({"id": mensagem.get("id"), "result": resultado})
        if self.turno:
            self.turno.marcar("aprovacao_s")
        return True

    def _registrar_item(self, item):
        tipo = item.get("type", "")
        if tipo == "commandExecution":
            comando = " ".join(item.get("command") or [])
            rot, resumo = rotulo_ferramenta("Bash", {"command": comando}), comando[:160]
        elif tipo == "fileChange":
            rot, resumo = "Escrevendo nota", "alteração de arquivo"
        elif tipo == "webSearch":
            rot, resumo = "Internet", str(item.get("query") or "")[:160]
        elif tipo == "mcpToolCall":
            rot = rotulo_ferramenta("mcp__" + str(item.get("server") or "") + "__" + str(item.get("tool") or ""), {})
            resumo = str(item.get("tool") or "")[:160]
        else:
            return
        self.ferramentas_turno.append(f"{tipo} {resumo}")
        if self.turno:
            self.turno.marcar("ferramenta_s")
            self.turno.pedir_aviso()
        if rot:
            EVENTOS.emitir({"tipo": "ferramenta", "rotulo": rot})

    def _ler_saida(self, proc):
        for linha in proc.stdout:
            try:
                mensagem = json.loads(linha)
            except ValueError:
                continue
            if mensagem.get("id") == 1:
                if mensagem.get("error"):
                    self.erro_inicio = mensagem["error"].get("message", "Não foi possível iniciar o Codex.")
                    self.pronto.set()
                else:
                    self._enviar({"method": "initialized", "params": {}})
                    self._criar_thread()
                continue
            if mensagem.get("id") == 2:
                resultado = mensagem.get("result") or {}
                if mensagem.get("error") or not (resultado.get("thread") or {}).get("id"):
                    erro = mensagem.get("error") or {}
                    self.erro_inicio = erro.get("message", "Não foi possível criar a conversa do Codex.")
                else:
                    self.thread_id = resultado["thread"]["id"]
                    # Consulta apenas metadados dos apps conectados; nao le eventos.
                    self._enviar({"method": "app/installed", "id": 3,
                                  "params": {"threadId": self.thread_id, "forceRefresh": False}})
                self.pronto.set()
                continue
            if mensagem.get("id") == 3:
                apps = (mensagem.get("result") or {}).get("apps") or []
                self.apps_ids = {a.get("runtimeName"): a.get("id") for a in apps
                                 if a.get("runtimeName") and a.get("id")
                                 and a.get("enabled") and a.get("callable")}
                self.calendar_app_id = self.apps_ids.get("Google Calendar")
                self.apps_prontas.set()
                continue
            if mensagem.get("id") is not None:
                continue
            if self._responder_aprovacao(mensagem):
                continue
            metodo = mensagem.get("method")
            params = mensagem.get("params") or {}
            if metodo == "item/started":
                self._registrar_item(params.get("item") or {})
            elif metodo == "item/agentMessage/delta":
                self.texto += params.get("delta") or ""
                if self.turno:
                    self.turno.marcar("1a_mensagem_s")
            elif metodo == "item/completed":
                item = params.get("item") or {}
                if item.get("type") == "agentMessage" and item.get("text"):
                    self.texto = item["text"]
            elif metodo == "turn/started":
                self.turn_id = (params.get("turn") or {}).get("id")
            elif metodo == "turn/completed":
                turno = params.get("turn") or {}
                ativo = self.turno
                if ativo and not ativo.entregue:
                    erro = turno.get("error") or {}
                    falhou = turno.get("status") == "failed"
                    texto = self.texto.strip() or erro.get("message") or "O Codex não retornou uma resposta."
                    ativo.entregar({"result": texto, "is_error": falhou})
                self.turn_id = None
        if self.turno and not self.turno.entregue:
            self.turno.entregar({"is_error": True, "result": "A sessão do Codex fechou."})

    def _ler_erros(self, proc):
        ESTADO.mkdir(exist_ok=True)
        with open(ESTADO / "codex-erros.log", "a", encoding="utf-8") as f:
            for linha in proc.stderr:
                f.write(linha)
                f.flush()

    def interromper(self):
        turno = self.turno
        if not self.vivo() or not turno or turno.entregue or not self.thread_id or not self.turn_id:
            return False
        try:
            self._enviar({"method": "turn/interrupt", "id": self._id(),
                          "params": {"threadId": self.thread_id, "turnId": self.turn_id}})
        except (BrokenPipeError, OSError, RuntimeError):
            pass
        turno.entregar({"result": "", "interrompido": True})
        return True

    def perguntar(self, texto, limite=300, ao_avisar=None, aviso_apos=None, app_name=None, apps=None):
        if apps:
            return self._perguntar_apps(texto, apps, limite, ao_avisar, aviso_apos)
        with self.lock:
            chave_cache = None
            if app_name == 'Google Calendar':
                import datetime as dt
                chave_cache = (dt.date.today().isoformat(), ' '.join(texto.casefold().split()))
                salvo = self.calendar_cache.get(chave_cache)
                if salvo and time.monotonic() - salvo[0] < 60:
                    self.ferramentas_turno = ['Google Calendar: resposta recente em memoria']
                    self.turno = None
                    return {'result': salvo[1], 'is_error': False}
            if not self.vivo() or not self.thread_id:
                self.iniciar()
            if app_name == "Google Calendar":
                self.apps_prontas.wait(timeout=20)
                if not self.calendar_app_id:
                    return {"is_error": True, "result": (
                        "O Google Agenda ainda não está disponível nesta sessão do Codex. "
                        "Conecte o plugin Google Calendar no aplicativo Codex e reinicie o JARVIS.")}
            turno = TurnoClaude(ao_avisar)
            self.turno = turno
            self.turn_id = None
            self.texto = ""
            self.ferramentas_turno = []
            params = {
                "threadId": self.thread_id,
                "input": [{"type": "text", "text": texto + LEMBRETE}],
                "effort": CFG["codex_esforco"] or None,
                "sandboxPolicy": {
                    "type": "workspaceWrite",
                    "writableRoots": [str(CFG["pasta"].resolve())],
                    "networkAccess": CFG["codex_rede"],
                },
                "approvalPolicy": "on-request",
            }
            if CFG["codex_modelo"]:
                params["model"] = CFG["codex_modelo"]
            if app_name == "Google Calendar":
                params["input"] = [
                    {"type": "text", "text": (
                        "$google-calendar Consulte o Google Agenda somente com search_events "
                        "ou get_availability, sem outras ferramentas. Nunca altere eventos. "
                        "Responda em português, com precisão e em até 2 frases, sem introdução. "
                        "Se a consulta falhar, não invente dados. Pedido: " + texto)},
                    {"type": "mention", "name": "Google Calendar",
                     "path": "app://" + self.calendar_app_id},
                ]
                params["sandboxPolicy"] = {"type": "readOnly"}
            self._enviar({"method": "turn/start", "id": self._id(), "params": params})
            if aviso_apos:
                relogio = threading.Timer(aviso_apos, turno.avisar)
                relogio.daemon = True
                relogio.start()
            try:
                resposta = turno.fila.get(timeout=limite)
                resposta_texto = str(resposta.get('result') or '')
                if (chave_cache and not resposta.get('is_error') and not resposta.get('interrompido')
                        and self.ferramentas_turno and resposta_texto
                        and not any(erro in resposta_texto.casefold() for erro in
                                    ('não consegui', 'nao consegui', 'consulta_falhou', 'não foi possível'))):
                    self.calendar_cache = {chave_cache: (time.monotonic(), resposta_texto)}
                return resposta
            except queue.Empty:
                self.interromper()
                return {"is_error": True, "result": "Senhor, demorei demais e interrompi a conversa. Pode repetir?"}

    def _perguntar_apps(self, texto, apps, limite, ao_avisar, aviso_apos):
        """Rotinas (resumo do dia, e-mails, WhatsApp -> agenda) usando os plugins do Codex Desktop.
        Somente leitura: sandbox readOnly e escrita da agenda desabilitada no processo."""
        with self.lock:
            if not self.vivo() or not self.thread_id:
                self.iniciar()
            self.apps_prontas.wait(timeout=20)
            mencoes = [{"type": "mention", "name": nome, "path": "app://" + self.apps_ids[nome]}
                       for nome in apps if self.apps_ids.get(nome)]
            faltando = [nome for nome in apps if not self.apps_ids.get(nome)]
            if not mencoes:
                return {"is_error": False, "result": (
                    f"Conecte o plugin {' e '.join(faltando)} no aplicativo Codex e reinicie o JARVIS.")}
            turno = TurnoClaude(ao_avisar)
            self.turno = turno
            self.turn_id = None
            self.texto = ""
            self.ferramentas_turno = []
            aviso = ("Neste modo você só pode CONSULTAR: não crie, altere nem exclua eventos e não envie nem "
                     "altere e-mails. Se faltar um evento na agenda, apenas diga qual falta. "
                     + (f"Plugins não conectados (pule essa parte): {', '.join(faltando)}. " if faltando else "")
                     + "Responda em português, para ser falado. ")
            params = {
                "threadId": self.thread_id,
                "input": [{"type": "text", "text": aviso + texto}] + mencoes,
                "effort": CFG["codex_esforco"] or None,
                "sandboxPolicy": {"type": "readOnly"},
                "approvalPolicy": "on-request",
            }
            if CFG["codex_modelo"]:
                params["model"] = CFG["codex_modelo"]
            self._enviar({"method": "turn/start", "id": self._id(), "params": params})
            if aviso_apos:
                relogio = threading.Timer(aviso_apos, turno.avisar)
                relogio.daemon = True
                relogio.start()
            try:
                return turno.fila.get(timeout=limite)
            except queue.Empty:
                self.interromper()
                return {"is_error": True, "result": "Senhor, demorei demais e interrompi a conversa. Pode repetir?"}


class SessaoTeste:
    """Diagnóstico de voz sem consumo de Codex ou execução de comandos."""

    def __init__(self):
        self.turno = None
        self.ferramentas_turno = []

    def parar(self):
        pass

    def interromper(self):
        return False

    def perguntar(self, texto, limite=300, ao_avisar=None, aviso_apos=None):
        pedido = " ".join(normalizar(texto))
        if any(p in pedido for p in ("conte uma historia", "resposta longa", "fale bastante")):
            resposta = ("Claro, Senhor. Estou testando a continuidade da minha voz. "
                        "Esta é uma resposta mais longa para verificar se o áudio toca sem cortes, "
                        "sem pausas artificiais e sem atrasos entre as palavras. "
                        "O Codex está temporariamente fora deste teste, mas a transcrição "
                        "e o ElevenLabs continuam funcionando normalmente.")
        elif any(p in pedido for p in ("quem e voce", "se apresente", "seu nome")):
            resposta = "Sou o JARVIS, Senhor. Neste momento estou em modo de teste de voz."
        elif any(p in pedido for p in ("hora", "horas")):
            resposta = "Agora são " + time.strftime("%H horas e %M minutos") + ", Senhor."
        else:
            resposta = ("Entendido, Senhor. Ouvi a sua mensagem e estou respondendo "
                        "pelo ElevenLabs, sem consumir o limite do Codex.")
        return {"result": resposta, "is_error": False}


class SessaoOllama:
    """IA local real: Qwen3 via Ollama. Não executa comandos nem usa Codex."""

    def __init__(self):
        self.turno = None
        self.ferramentas_turno = []
        self.historico = []
        self.lock = threading.Lock()

    def parar(self):
        pass

    def interromper(self):
        return False

    def perguntar(self, texto, limite=300, ao_avisar=None, aviso_apos=None):
        with self.lock:
            # O roteador comum do servidor já resolveu WhatsApp e estilo.
            self.ferramentas_turno = []
            texto_modelo = texto
            mensagens = [{"role": "system", "content":
                "/no_think\nVocê é JARVIS, assistente de voz em português brasileiro. "
                "Responda EXCLUSIVAMENTE em português do Brasil. "
                "Não escreva pensamentos internos, análise ou tradução da pergunta. "
                "Responda diretamente ao que o usuário perguntou, respeitando as preferências de tamanho e tom. "
                "Você pode explicar Java, mas não pode fingir executar comandos no computador. "
                "Não diga números de telefone ou IDs de contatos a menos que o usuário peça explicitamente. "
                + __import__("integracoes.estilo_chat", fromlist=["instrucao_sistema"]).instrucao_sistema()}]
            mensagens += self.historico[-8:]
            mensagens.append({"role": "user", "content": texto_modelo})
            corpo = json.dumps({
                "model": "qwen3:4b", "messages": mensagens,
                "stream": False, "think": False,
                "format": {
                    "type": "object",
                    "properties": {"resposta": {"type": "string",
                        "description": "Somente a resposta final em português brasileiro, sem raciocínio"}},
                    "required": ["resposta"]
                },
                "options": {"num_predict": 90, "num_ctx": 1024, "temperature": 0.2},
                "keep_alive": "30m",
            }, ensure_ascii=False).encode("utf-8")
            req = urllib.request.Request(
                "http://127.0.0.1:11434/api/chat", data=corpo,
                headers={"Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=90) as r:
                    resultado = json.loads(r.read().decode("utf-8"))
                conteudo = (resultado.get("message") or {}).get("content", "").strip()
                try:
                    resposta = json.loads(conteudo)["resposta"].strip()
                except (ValueError, KeyError, TypeError, AttributeError):
                    raise RuntimeError("O modelo não retornou uma resposta final válida em português.")
                if not resposta:
                    raise RuntimeError("Ollama não retornou texto.")
                self.historico.extend([{"role": "user", "content": texto},
                                       {"role": "assistant", "content": resposta}])
                self.historico = self.historico[-10:]
                return {"result": resposta, "is_error": False}
            except Exception as erro:
                return {"result": "Não consegui responder pelo modelo local: " + str(erro),
                        "is_error": True}


def criar_sessao():
    if CFG["cerebro"] == "teste":
        return SessaoTeste()
    if CFG["cerebro"] == "ollama":
        return SessaoOllama()
    return SessaoCodex() if CFG["cerebro"] == "codex" else SessaoClaude()


SESSAO = criar_sessao()


def recarregar_config_se_mudou():
    """Aplica o .env salvo e reinicia somente a sessão do agente."""
    global ENV_ASSINATURA, SESSAO
    assinatura = assinatura_env()
    if assinatura == ENV_ASSINATURA:
        return False

    nova = carregar_config()
    if nova["cerebro"] not in ("claude", "codex", "teste", "ollama"):
        EVENTOS.emitir({"tipo": "aviso", "texto": "Configuração não aplicada: JARVIS_CEREBRO deve ser claude, codex ou ollama."})
        return False
    if not nova["pasta"].is_dir():
        EVENTOS.emitir({"tipo": "aviso", "texto": "Configuração não aplicada: JARVIS_PASTA não existe."})
        return False

    SESSAO.parar()
    CFG.clear()
    CFG.update(nova)
    preparar_vozes()
    SESSAO = criar_sessao()
    ENV_ASSINATURA = assinatura
    log({"evento": "config_recarregada", "cerebro": CFG["cerebro"]})
    EVENTOS.emitir({"tipo": "aviso", "texto": "Configuração atualizada. A próxima resposta usará o novo agente."})
    return True


# ---------------------------------------------------------------- transcrição

def multipart(campos, nome_arquivo, conteudo, mime, campo_arquivo="file"):
    limite = uuid.uuid4().hex
    partes = []
    for k, v in campos.items():
        partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    partes.append(
        f'--{limite}\r\nContent-Disposition: form-data; name="{campo_arquivo}"; filename="{nome_arquivo}"\r\n'
        f"Content-Type: {mime}\r\n\r\n".encode() + conteudo + b"\r\n"
    )
    partes.append(f"--{limite}--\r\n".encode())
    return b"".join(partes), f"multipart/form-data; boundary={limite}"


def para_wav(audio, mime):
    ext = ".mp4" if "mp4" in mime else ".ogg" if "ogg" in mime else ".webm"
    with tempfile.TemporaryDirectory() as tmp:
        entrada = Path(tmp) / ("fala" + ext)
        saida = Path(tmp) / "fala.wav"
        entrada.write_bytes(audio)
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(entrada), "-ar", "16000", "-ac", "1", str(saida)],
            check=True,
        )
        return saida.read_bytes()


def transcrever_whisper(audio, mime):
    wav = para_wav(audio, mime)
    corpo, tipo = multipart({"response_format": "json", "temperature": "0.0"}, "fala.wav", wav, "audio/wav")
    req = urllib.request.Request(CFG["whisper_url"] + "/inference", data=corpo, headers={"Content-Type": tipo})
    with urllib.request.urlopen(req, timeout=25) as r:  # passou disso, usa o ElevenLabs
        return json.loads(r.read().decode("utf-8")).get("text", "")


WHISPER_LOCAL = {"chave": None, "modelo": None}
WHISPER_TRAVA = threading.Lock()


def carregar_whisper_local():
    """Carrega o Whisper no próprio computador (faster-whisper). Na 1ª vez baixa o modelo."""
    chave = (CFG["whisper_modelo"], CFG["whisper_dispositivo"])
    with WHISPER_TRAVA:
        if WHISPER_LOCAL["chave"] == chave:
            return WHISPER_LOCAL["modelo"]
        try:
            from faster_whisper import WhisperModel
        except ImportError as erro:
            raise RuntimeError("Whisper local não instalado. Peça ao agente: "
                               "pip install -r requisitos-voz-gratis.txt") from erro
        modelo = None
        dispositivo = CFG["whisper_dispositivo"]
        if dispositivo in ("auto", "cuda"):
            try:
                import ctranslate2
                if ctranslate2.get_cuda_device_count() > 0:
                    modelo = WhisperModel(CFG["whisper_modelo"], device="cuda", compute_type="float16")
                    import numpy
                    list(modelo.transcribe(numpy.zeros(16000, dtype="float32"), language="pt")[0])
            except Exception as erro:  # placa sem CUDA/cuDNN instalado: usa o processador
                log({"evento": "whisper_gpu_falhou", "erro": repr(erro)[:300]})
                modelo = None
        if modelo is None:
            nucleos = os.cpu_count() or 4
            modelo = WhisperModel(CFG["whisper_modelo"], device="cpu", compute_type="int8",
                                  cpu_threads=max(1, min(8, nucleos - 1)))
        WHISPER_LOCAL.update(chave=chave, modelo=modelo)
        log({"evento": "whisper_local_pronto", "modelo": CFG["whisper_modelo"]})
        return modelo


def transcrever_local(audio, mime):
    import io
    modelo = carregar_whisper_local()
    segmentos, _ = modelo.transcribe(io.BytesIO(audio), language="pt", beam_size=1,
                                     vad_filter=True, condition_on_previous_text=False,
                                     initial_prompt="Jarvis, Senhor.")
    return " ".join(s.text.strip() for s in segmentos)


def transcrever_scribe(audio, mime):
    corpo, tipo = multipart({"model_id": "scribe_v1", "language_code": "por"}, "fala.webm", audio, mime)
    req = urllib.request.Request(
        "https://api.elevenlabs.io/v1/speech-to-text", data=corpo,
        headers={"Content-Type": tipo, "xi-api-key": CFG["eleven_key"]},
    )
    for tentativa in range(3):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.loads(r.read().decode("utf-8")).get("text", "")
        except urllib.error.HTTPError as erro:
            detalhe = erro.read(600).decode("utf-8", "replace")
            if erro.code == 429 and "system_busy" in detalhe and tentativa < 2:
                time.sleep(0.7 * (tentativa + 1))
                continue
            log({"evento": "scribe_falhou", "codigo": erro.code, "detalhe": detalhe})
            raise RuntimeError("ElevenLabs indisponível no momento. "
                               "Tente falar novamente ou use a tecla T para digitar.") from erro


# Frases que o whisper "inventa" quando o áudio é quase só silêncio (vêm de legendas de vídeo).
ALUCINACOES = [
    re.compile(p) for p in (
        r"^legendas? (por|pela|de)\b", r"\bruberti\b", r"\bamara org\b",
        r"\bobrigad[oa] por assistir", r"\binscreva se\b",
    )
]


def transcrever(audio, mime):
    modo = CFG["transcricao"]
    texto = ""
    if modo == "local":
        try:
            texto = transcrever_local(audio, mime)
        except Exception as erro:
            if not CFG["eleven_key"]:
                raise
            log({"evento": "whisper_local_falhou", "erro": repr(erro)[:300]})
            texto = transcrever_scribe(audio, mime)
    elif modo in ("auto", "whisper"):
        try:
            texto = transcrever_whisper(audio, mime)
        except Exception as erro:  # whisper fora do ar
            if modo == "whisper":
                raise
            log({"evento": "whisper_falhou", "erro": str(erro)})
            texto = transcrever_scribe(audio, mime)
    else:
        texto = transcrever_scribe(audio, mime)
    texto = re.sub(r"\[[^\]]*\]|\([^)]*\)", " ", texto)  # [BLANK_AUDIO], (música)
    texto = " ".join(texto.split())
    limpo = " ".join(normalizar(texto))
    if len(limpo.replace(" ", "")) < 2 or any(p.search(limpo) for p in ALUCINACOES):  # "ok" confirma a trava
        log({"evento": "transcricao_descartada", "texto": texto})
        return ""
    return texto


# ---------------------------------------------------------------- confirmação

def normalizar(texto):
    sem_acento = unicodedata.normalize("NFD", texto.lower())
    sem_acento = "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9 ]", " ", sem_acento).split()


AFIRMACOES = {"sim", "confirma", "confirmo", "confirmado", "pode", "manda", "isso", "ok", "okay",
              "fechado", "vai", "faz", "beleza", "claro", "positivo", "certo", "bora"}


def eh_confirmacao(texto):
    palavras = normalizar(texto)
    return 0 < len(palavras) <= 6 and palavras[0] in AFIRMACOES and "nao" not in palavras


def pediu_confirmacao(resposta):
    return "confirma" in " ".join(normalizar(resposta[-80:]))


# ------------------------------------------------------------------ resposta falada

def limpar_para_fala(texto):
    texto = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", texto)  # [link](url) -> link
    texto = re.sub(r"https?://\S+", "", texto)
    texto = re.sub(r"[*_#`>|]", "", texto)
    texto = re.sub(r"^\s*[-•]\s*", "", texto, flags=re.M)
    texto = " ".join(texto.split())
    return texto[:700]


class Fala:
    """Gera a voz uma vez só (ElevenLabs ou Edge) e entrega aos pedaços pra quem pedir."""

    todas = {}

    def __init__(self, texto, voz=None, velocidade=None):
        self.pedacos = bytearray()
        self.pronto = False
        self.erro = None
        self.cond = threading.Condition()
        self.voz = voz or CFG["voz"]
        self.velocidade = velocidade if velocidade is not None else CFG["velocidade_voz"]
        threading.Thread(target=self._gerar, args=(texto,), daemon=True).start()

    def esperar(self, limite=60):
        with self.cond:
            fim = time.time() + limite
            while not self.pronto and time.time() < fim:
                self.cond.wait(timeout=1)
        return bytes(self.pedacos) if self.pronto and not self.erro else b""

    def _guardar(self, pedaco):
        with self.cond:
            self.pedacos.extend(pedaco)
            self.cond.notify_all()

    def _gerar(self, texto):
        if motor_fala() == "edge":
            return self._gerar_edge(texto)
        url = (f"https://api.elevenlabs.io/v1/text-to-speech/{self.voz}/stream"
               "?output_format=mp3_44100_128")
        pedido = {"text": texto, "model_id": CFG["modelo_voz"]}
        if self.velocidade != 1.0:
            pedido["voice_settings"] = {"speed": self.velocidade}
        corpo = json.dumps(pedido).encode()
        req = urllib.request.Request(url, data=corpo, headers={
            "xi-api-key": CFG["eleven_key"], "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                while True:
                    pedaco = r.read(4096)
                    if not pedaco:
                        break
                    self._guardar(pedaco)
        except urllib.error.HTTPError as erro:
            self.erro = erro.code
            log({"evento": "voz_falhou", "codigo": erro.code, "detalhe": erro.read()[:300].decode("utf-8", "ignore")})
        except Exception as erro:
            self.erro = repr(erro)
            log({"evento": "voz_falhou", "detalhe": repr(erro)})
        finally:
            with self.cond:
                self.pronto = True
                self.cond.notify_all()

    def _gerar_edge(self, texto):
        """Voz grátis (Microsoft Edge). Precisa de internet, mas não de conta nem chave."""
        import asyncio
        ritmo = f"{round((self.velocidade - 1) * 100):+d}%"

        async def falar():
            import edge_tts
            async for parte in edge_tts.Communicate(texto, self.voz, rate=ritmo).stream():
                if parte["type"] == "audio":
                    self._guardar(parte["data"])

        try:
            asyncio.run(falar())
            if not self.pedacos:
                self.erro = "sem áudio"
                log({"evento": "voz_falhou", "motor": "edge", "detalhe": "sem áudio"})
        except Exception as erro:
            self.erro = repr(erro)
            log({"evento": "voz_falhou", "motor": "edge", "detalhe": repr(erro)[:300]})
        finally:
            with self.cond:
                self.pronto = True
                self.cond.notify_all()

    def ler(self):
        pos = 0
        while True:
            with self.cond:
                while pos >= len(self.pedacos) and not self.pronto:
                    self.cond.wait(timeout=30)
                novo = bytes(self.pedacos[pos:])
                acabou = self.pronto
            pos += len(novo)
            if novo:
                yield novo
            if acabou and pos >= len(self.pedacos):
                return

    fixas = {}  # frases prontas: geradas uma vez quando o JARVIS abre

    @classmethod
    def fixa(cls, texto):
        chave = f"{CFG['voz']}|{CFG['velocidade_voz']}|{texto}"
        id_fala = "f" + uuid.uuid5(uuid.NAMESPACE_URL, chave).hex[:11]
        if id_fala not in cls.fixas:
            cls.fixas[id_fala] = cls(texto)
        return id_fala

    @classmethod
    def criar(cls, texto):
        id_fala = uuid.uuid4().hex[:12]
        cls.todas[id_fala] = cls(texto)
        for antigo in list(cls.todas)[:-20]:  # guarda só as últimas 20
            cls.todas.pop(antigo, None)
        return id_fala


# Ditas quando ele vai trabalhar e não escreveu o próprio aviso.
AVISOS_PRONTOS = ["Um instante, Senhor.", "Deixa comigo, Senhor.", "Verificando, Senhor.",
                  "Já volto com isso, Senhor.", "Consultando, Senhor."]


# ---------------------------------------------------------------- pré-busca
# Pergunta que bate com um gatilho de gatilhos.json já sai com o dado buscado:
# O atalho roda enquanto a pergunta vai para o agente e ele só precisa falar.

def carregar_gatilhos():
    try:
        return json.loads((RAIZ / "gatilhos.json").read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return []


GATILHOS = carregar_gatilhos()


def periodo_falado(texto):
    t = " ".join(normalizar(texto))
    if re.search(r"\b(semana|ultimos dias|7 dias|sete dias)\b", t):
        return ["--ultimos", "7"]
    if re.search(r"\b(mes|30 dias|trinta dias)\b", t):
        return ["--ultimos", "30"]
    if re.search(r"\bontem\b", t):
        return ["--dia", "ontem"]
    return ["--dia", "hoje"]


def prebusca(texto):
    palavras = set(normalizar(texto))
    comandos = []
    for g in GATILHOS:
        alvos = {" ".join(normalizar(p)) for p in g.get("palavras", [])}
        if palavras & alvos:
            cmd = [sys.executable, str(RAIZ / "atalhos" / g["comando"][0])] + g["comando"][1:]
            if g.get("periodo"):
                cmd += periodo_falado(texto)
            comandos.append((g["nome"], cmd))
    if not comandos:
        return ""

    def rodar(item):
        nome, cmd = item
        try:
            r = subprocess.run(cmd, cwd=str(RAIZ), capture_output=True, text=True, timeout=8)
            return f"{nome}: {r.stdout.strip()}" if r.returncode == 0 and r.stdout.strip() else ""
        except Exception:
            return ""

    with ThreadPoolExecutor(max_workers=len(comandos)) as grupo:
        linhas = [l for l in grupo.map(rodar, comandos) if l]
    if not linhas:
        return ""
    return ("\n\n[dados que o JARVIS já buscou agora pra esta pergunta. Responda direto com eles, "
            "sem rodar comando e sem aviso. Só rode algo se faltar o que ele pediu:]\n" + "\n".join(linhas))


class Turno:
    ocupado = threading.Lock()
    aguardando_confirmacao = False
    interrompido = False  # você apertou espaço no meio: esse pedido não fala mais nada


def interromper():
    if not Turno.ocupado.locked():
        return False
    Turno.interrompido = True
    SESSAO.interromper()
    log({"evento": "interrompido"})
    return True


def executar_rotina(rotina, texto, avisar):
    """Resumo do dia, e-mails importantes e compromissos combinados no WhatsApp."""
    from integracoes import rotinas
    if CFG["cerebro"] not in ("claude", "codex"):
        return {"result": "Essa função precisa do Claude ou do Codex como cérebro.", "is_error": False}
    avisar()  # coletar o WhatsApp leva alguns segundos
    if rotina == "whatsapp_pergunta":
        prompt = rotinas.prompt_whatsapp_pergunta(texto)
        if not prompt:
            return {"result": "Não encontrei nada no WhatsApp dos últimos sete dias sobre isso.", "is_error": False}
        return SESSAO.perguntar(prompt, ao_avisar=avisar)  # sem plugins: só os dados lidos aqui
    if rotina == "whatsapp_agenda":
        prompt = rotinas.prompt_whatsapp_agenda(texto)
        if not prompt:
            return {"result": "Não encontrei conversas dos últimos três dias no WhatsApp.", "is_error": False}
        apps = ["Google Calendar"]
        SESSAO.ferramentas_turno = ["WhatsApp MCP leitura: conversas recentes"]
    elif rotina == "emails":
        prompt = rotinas.prompt_emails(texto)
        apps = ["Gmail"]
    else:
        prompt = rotinas.prompt_resumo_dia(texto)
        apps = ["Google Calendar", "Gmail"]
    if CFG["cerebro"] == "codex":
        return SESSAO.perguntar(prompt, apps=apps, ao_avisar=avisar)
    return SESSAO.perguntar(prompt, ao_avisar=avisar)


def processar(audio=None, mime="audio/webm", texto=None):
    # Se o pedido anterior foi interrompido, ele libera em instantes: espera um pouco.
    if not Turno.ocupado.acquire(timeout=10 if Turno.interrompido else 0.01):
        EVENTOS.emitir({"tipo": "aviso", "texto": "Ainda estou no pedido anterior, Senhor."})
        return
    token = ESTADO / "confirmado"
    inicio = time.time()
    registro = {"evento": "turno"}
    try:
        recarregar_config_se_mudou()
        if audio is not None:
            EVENTOS.emitir({"tipo": "estado", "estado": "transcrevendo"})
            texto = transcrever(audio, mime)
            registro["transcricao_s"] = round(time.time() - inicio, 2)
            if Turno.interrompido:
                registro["interrompido"] = True
                return
        texto = (texto or "").strip()
        if not texto:
            EVENTOS.emitir({"tipo": "aviso", "texto": "Não consegui ouvir. Segure o espaço e fale de novo."})
            EVENTOS.emitir({"tipo": "estado", "estado": "parado"})
            return
        EVENTOS.emitir({"tipo": "voce", "texto": texto})
        from integracoes.whatsapp_bridge import identificar as detectar_whatsapp
        from integracoes.agenda_intencao import identificar as detectar_agenda
        from integracoes.respostas_rapidas import responder as resposta_rapida
        from integracoes import rotinas
        resposta_importantes = rotinas.comando_importantes(texto)
        rotina = rotinas.identificar(texto) if resposta_importantes is None else None
        livre = resposta_importantes is None and rotina is None
        consulta_privada = livre and detectar_whatsapp(texto) is not None
        consulta_agenda = detectar_agenda(texto) if livre and not consulta_privada else None
        registro["voce"] = ("[consulta WhatsApp privada]" if consulta_privada
                            else "[consulta Google Agenda privada]" if consulta_agenda
                            else f"[rotina privada: {rotina}]" if rotina else texto)

        # A trava só abre quando ele pediu "Confirma?" e você respondeu que sim.
        if Turno.aguardando_confirmacao and eh_confirmacao(texto):
            ESTADO.mkdir(exist_ok=True)
            token.write_text(str(time.time()))
            registro["confirmou"] = True

        EVENTOS.emitir({"tipo": "estado", "estado": "pensando"})
        t_cerebro = time.time()

        def avisar(frase=None):
            # "Um instante, Senhor." sai na hora, enquanto ele trabalha.
            if Turno.interrompido:
                return
            frase = limpar_para_fala(frase or "")[:160]
            pronta = not frase
            if pronta:
                frase = random.choice(AVISOS_PRONTOS)
            registro["aviso"] = frase + (" (pronta)" if pronta else "")
            registro["aviso_s"] = round(time.time() - inicio, 2)
            if tem_voz():
                id_fala = Fala.fixa(frase) if pronta else Fala.criar(frase)
                EVENTOS.emitir({"tipo": "fala", "texto": frase, "audio": f"/api/voz/{id_fala}"})

        from integracoes.estilo_chat import aplicar as ajustar_estilo
        confirmacao_estilo = ajustar_estilo(texto)
        if confirmacao_estilo is not None:
            SESSAO.ferramentas_turno = ["preferencias_chat"]
            r = {"result": confirmacao_estilo, "is_error": False}
            registro["preferencia_salva"] = True
        elif resposta_importantes is not None:
            SESSAO.ferramentas_turno = ["pessoas_importantes"]
            r = {"result": resposta_importantes, "is_error": False}
        elif rotina:
            r = executar_rotina(rotina, texto, avisar)
            registro["rota"] = "rotina:" + rotina
        elif (not consulta_privada and not consulta_agenda
              and not Turno.aguardando_confirmacao
              and (resposta_curta := resposta_rapida(texto)) is not None):
            SESSAO.ferramentas_turno = ["resposta_social_local"]
            r = {"result": resposta_curta, "is_error": False}
            registro["rota"] = "resposta_rapida"
        elif consulta_privada:
            from integracoes.whatsapp_bridge import consultar as consultar_whatsapp
            from integracoes.formatar_whatsapp import resposta_factual
            from integracoes.estilo_chat import adaptar_resposta_factual
            resultado_whatsapp = consultar_whatsapp(texto)
            if resultado_whatsapp["ferramenta"] == "pergunta_livre":
                r = executar_rotina("whatsapp_pergunta", texto, avisar)
                SESSAO.ferramentas_turno = ["WhatsApp MCP leitura: busca + conversas recentes"]
                resposta_pronta = None
            elif resultado_whatsapp["ferramenta"] == "erro_leitura":
                resposta_pronta = resultado_whatsapp["conteudo"]
            else:
                resposta_pronta = resposta_factual(resultado_whatsapp["ferramenta"],
                                                  resultado_whatsapp["conteudo"], pedido=texto)
                if resposta_pronta is None:
                    resposta_pronta = "Encontrei informações, mas não consegui resumir essa consulta. Tente pedir as conversas recentes ou mensagens de um contato."
                else:
                    resposta_pronta = adaptar_resposta_factual(resposta_pronta)
            if resposta_pronta is not None:
                SESSAO.ferramentas_turno = ["WhatsApp MCP leitura: " + resultado_whatsapp["ferramenta"]]
                r = {"result": resposta_pronta, "is_error": False}
        elif consulta_agenda:
            if CFG['cerebro'] == 'claude':
                # Claude: conector Google Calendar da conta claude.ai. Consultar passa direto;
                # criar/alterar/excluir passa pela trava (hooks/trava.py) e só roda após "Confirma?" + "sim".
                instrucao_agenda = (
                    "\n\n[Google Agenda] Use o conector Google Calendar. Fuso America/Sao_Paulo. "
                    "Para consultar, responda direto. Para marcar, alterar ou cancelar: primeiro verifique se o "
                    "horário está livre; se estiver ocupado, diga e sugira o horário livre mais próximo. Antes de "
                    "criar ou mudar qualquer evento, diga em uma frase exatamente o que vai fazer (título, dia, "
                    "hora, convidados) e termine com 'Confirma?'. Só convide alguém por e-mail se o dono disser o "
                    "e-mail ou se o contato existir em eventos anteriores. Se o conector Google Calendar não "
                    "estiver disponível, diga: 'Conecte o Google Calendar em claude.ai, em Configurações, "
                    "Conectores, e reinicie o JARVIS.' Responda curto, para ser falado.")
                r = SESSAO.perguntar(texto + instrucao_agenda, ao_avisar=avisar, aviso_apos=2.5)
            elif not consulta_agenda['permitido']:
                r = {'result': consulta_agenda['aviso'], 'is_error': False}
            elif CFG['cerebro'] != 'codex':
                r = {'result': 'A consulta Google Agenda requer Codex ou Claude conectado.', 'is_error': False}
            else:
                r = SESSAO.perguntar(texto, app_name='Google Calendar',
                                    ao_avisar=avisar, aviso_apos=2.5)
        else:
            t_busca = time.time()
            dados = prebusca(texto)
            if dados:
                registro["prebusca_s"] = round(time.time() - t_busca, 2)
            from integracoes.estilo_chat import instrucao_sistema
            r = SESSAO.perguntar(texto + dados + "\n[Preferências de resposta: " +
                                 instrucao_sistema() + "]",
                                 ao_avisar=avisar, aviso_apos=2.5 if dados else None)
        registro["cerebro_s"] = round(time.time() - t_cerebro, 2)
        registro["cedo"] = bool(r.get("cedo"))
        if SESSAO.turno:
            registro["etapas"] = {k: v for k, v in SESSAO.turno.marcas.items() if k != "envio"}
        if Turno.interrompido or r.get("interrompido"):
            registro["interrompido"] = True
            return
        registro["ferramentas"] = SESSAO.ferramentas_turno
        resposta = limpar_para_fala(r.get("result") or "") or "Feito."
        if r.get("is_error"):
            registro["erro"] = "[erro na consulta privada]" if consulta_agenda else r.get("result")
        Turno.aguardando_confirmacao = pediu_confirmacao(resposta)

        if tem_voz():
            # Respostas sociais repetidas reutilizam o mesmo áudio.
            # Evita chamadas extras e deixa a reprodução imediata após a 1ª vez.
            texto_fixo = (registro.get("rota") == "resposta_rapida"
                          and not resposta.startswith(("Agora são", "Hoje é dia")))
            id_audio = Fala.fixa(resposta) if texto_fixo else Fala.criar(resposta)
            audio_url = f"/api/voz/{id_audio}"
        else:
            audio_url = ""
        registro["resposta"] = "[conteúdo privado omitido]" if consulta_privada or consulta_agenda or rotina else resposta
        registro["total_s"] = round(time.time() - inicio, 2)
        EVENTOS.emitir({
            "tipo": "resposta", "texto": resposta, "audio": audio_url,
            "segundos": registro["total_s"], "confirmar": Turno.aguardando_confirmacao,
        })
        EVENTOS.emitir({"tipo": "estado", "estado": "parado"})
    except Exception as erro:
        registro["erro"] = repr(erro)
        EVENTOS.emitir({"tipo": "aviso", "texto": f"Deu erro: {erro}"})
        EVENTOS.emitir({"tipo": "estado", "estado": "parado"})
    finally:
        if token.exists():
            token.unlink()
        log(registro)
        Turno.interrompido = False
        Turno.ocupado.release()


def config_atual():
    return {"voz": CFG["voz"], "velocidade": CFG["velocidade_voz"], "vozes": VOZES}


def gravar_avisos_prontos():
    """Deixa as frases prontas ("Um instante, Senhor.") gravadas na voz escolhida."""
    if tem_voz():
        for frase in AVISOS_PRONTOS:
            Fala.fixa(frase)


def aquecer_atalhos():
    """Roda atalhos lentos quando abre (ex.: o resumo da isca de ontem), pra resposta sair na hora."""
    for comando in filter(None, (c.strip() for c in CFG["aquecer_atalhos"].split(";"))):
        partes = shlex.split(comando)
        try:
            subprocess.run([sys.executable, str(RAIZ / "atalhos" / partes[0])] + partes[1:],
                           cwd=str(RAIZ), capture_output=True, timeout=180)
            log({"evento": "atalho_aquecido", "comando": comando})
        except Exception as erro:
            log({"evento": "atalho_falhou", "comando": comando, "erro": repr(erro)})


def aquecer():
    """Primeira chamada ao abrir: conecta as ferramentas e deixa o agente pronto."""
    threading.Thread(target=aquecer_atalhos, daemon=True).start()
    def aquecer_whatsapp():
        try:
            from integracoes.whatsapp_bridge import executar
            executar("get_session_status")
        except Exception:
            pass
    threading.Thread(target=aquecer_whatsapp, daemon=True).start()
    def aquecer_ollama():
        if CFG["cerebro"] != "ollama":
            return
        try:
            corpo = json.dumps({"model":"qwen3:4b","keep_alive":"30m"}).encode()
            req = urllib.request.Request("http://127.0.0.1:11434/api/generate",
                       data=corpo, headers={"Content-Type":"application/json"})
            with urllib.request.urlopen(req, timeout=70):
                pass
        except Exception:
            pass
    threading.Thread(target=aquecer_ollama, daemon=True).start()
    def aquecer_whisper():
        if CFG["transcricao"] != "local":
            return
        try:
            carregar_whisper_local()  # carrega (e na 1ª vez baixa) antes da primeira fala
        except Exception as erro:
            log({"evento": "whisper_local_falhou", "erro": repr(erro)[:300]})
    threading.Thread(target=aquecer_whisper, daemon=True).start()
    EVENTOS.emitir({"tipo": "estado", "estado": "aquecendo"})
    try:
        if CFG["cerebro"] in ("codex", "claude"):
            SESSAO.iniciar()
        gravar_avisos_prontos()
        if CFG["aquecer"] and CFG["cerebro"] in ("codex", "claude"):
            with Turno.ocupado:
                SESSAO.perguntar("(Mensagem automática de início. Não use ferramentas. Responda só: Pronto.)", limite=120)
    finally:
        EVENTOS.emitir({"tipo": "estado", "estado": "parado"})


# ---------------------------------------------------------------------- HTTP

TIPOS = {".html": "text/html; charset=utf-8", ".js": "application/javascript; charset=utf-8",
         ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".ico": "image/x-icon"}


class Servidor(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def responder(self, codigo, corpo=b"", tipo="application/json"):
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        caminho = self.path.split("?")[0]
        if caminho == "/api/eventos":
            return self.eventos()
        if caminho == "/api/config":
            return self.responder(200, json.dumps(config_atual(), ensure_ascii=False).encode())
        if caminho.startswith("/api/amostra/"):
            return self.amostra(caminho.rsplit("/", 1)[-1])
        if caminho.startswith("/api/voz/"):
            return self.voz(caminho.rsplit("/", 1)[-1])
        if caminho == "/api/saude":
            modelo = CFG["codex_modelo"] if CFG["cerebro"] == "codex" else CFG["modelo"]
            corpo = json.dumps({"cerebro": CFG["cerebro"], "ativo": SESSAO.vivo(), "pasta": str(CFG["pasta"]), "modelo": modelo,
                                "telas": len(EVENTOS.ouvintes)})
            return self.responder(200, corpo.encode())
        arquivo = (WEB / ("index.html" if caminho == "/" else caminho.lstrip("/"))).resolve()
        if WEB.resolve() not in arquivo.parents and arquivo != WEB.resolve() / "index.html":
            return self.responder(404, b"{}")
        if not arquivo.is_file():
            return self.responder(404, b"{}")
        self.responder(200, arquivo.read_bytes(), TIPOS.get(arquivo.suffix, "application/octet-stream"))

    def do_POST(self):
        tamanho = int(self.headers.get("Content-Length", "0"))
        corpo = self.rfile.read(tamanho) if tamanho else b""
        if self.path == "/api/interromper":
            return self.responder(200, json.dumps({"interrompeu": interromper()}).encode())
        if self.path in ("/api/audio", "/api/texto") and Turno.ocupado.locked() and not Turno.interrompido:
            return self.responder(409, b'{"ocupado":true}')  # a tela avisa e espera
        if self.path == "/api/audio":
            if len(corpo) < 2000:  # toque rápido no espaço, sem fala
                return self.responder(200, b'{"ok":false}')
            mime = self.headers.get("Content-Type", "audio/webm")
            threading.Thread(target=processar, kwargs={"audio": corpo, "mime": mime}, daemon=True).start()
            return self.responder(202, b'{"ok":true}')
        if self.path == "/api/texto":
            texto = json.loads(corpo or b"{}").get("texto", "")
            threading.Thread(target=processar, kwargs={"texto": texto}, daemon=True).start()
            return self.responder(202, b'{"ok":true}')
        if self.path == "/api/diag":  # a tela avisa se a voz tocou ou falhou
            try:
                dados = json.loads(corpo or b"{}")
            except ValueError:
                dados = {}
            log({"evento": "tela", "tipo": str(dados.get("evento", ""))[:40],
                 "detalhe": str(dados.get("detalhe", ""))[:300]})
            return self.responder(200, b'{"ok":true}')
        if self.path == "/api/config":
            pedido = json.loads(corpo or b"{}")
            ids = {v["id"] for v in VOZES}
            if pedido.get("voz") in ids:
                CFG["voz"] = pedido["voz"]
            if pedido.get("velocidade") is not None:
                CFG["velocidade_voz"] = round(min(1.2, max(0.7, float(pedido["velocidade"]))), 2)
            salvar_preferencias()
            log({"evento": "config", "voz": CFG["voz"], "velocidade": CFG["velocidade_voz"]})
            threading.Thread(target=gravar_avisos_prontos, daemon=True).start()
            return self.responder(200, json.dumps(config_atual(), ensure_ascii=False).encode())
        if self.path == "/api/reiniciar":
            SESSAO.parar()
            Turno.aguardando_confirmacao = False
            threading.Thread(target=aquecer, daemon=True).start()
            return self.responder(200, b'{"ok":true}')
        self.responder(404, b"{}")

    def eventos(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        q = EVENTOS.assinar()
        try:
            while True:
                try:
                    evento = q.get(timeout=15)
                    dados = "data: " + json.dumps(evento, ensure_ascii=False) + "\n\n"
                except queue.Empty:
                    dados = ": ping\n\n"
                self.wfile.write(dados.encode("utf-8"))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass
        finally:
            EVENTOS.sair(q)

    def amostra(self, voz):
        if voz not in {v["id"] for v in VOZES} or not tem_voz():
            return self.responder(404, b"{}")
        arquivo = ESTADO / "amostras" / f"{voz}-{CFG['velocidade_voz']}.mp3"
        if not arquivo.exists():
            dados = Fala(AMOSTRA, voz=voz).esperar()
            if not dados:
                return self.responder(502, b"{}")
            arquivo.parent.mkdir(parents=True, exist_ok=True)
            arquivo.write_bytes(dados)
        self.responder(200, arquivo.read_bytes(), "audio/mpeg")

    def voz(self, id_fala):
        fala = Fala.todas.get(id_fala) or Fala.fixas.get(id_fala)
        if not fala:
            return self.responder(404, b"{}")
        if fala.pronto and fala.erro:
            return self.responder(502, b"{}")
        self.send_response(200)
        self.send_header("Content-Type", "audio/mpeg")
        self.send_header("Cache-Control", "no-store")
        if fala.pronto:
            self.send_header("Content-Length", str(len(fala.pedacos)))
        self.end_headers()
        try:
            for pedaco in fala.ler():
                self.wfile.write(pedaco)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            pass


def completar_path():
    """Quando abre pelo app (fora do terminal), o PATH vem curto. Procura nos lugares de costume."""
    atual = os.environ.get("PATH", "").split(os.pathsep)
    for pasta in ("~/.npm-global/bin", "~/.local/bin", "~/.claude/local", "/opt/homebrew/bin",
                  "/usr/local/bin", "/opt/homebrew/opt/ffmpeg-full/bin"):
        pasta = os.path.expanduser(pasta)
        if os.path.isdir(pasta) and pasta not in atual:
            atual.append(pasta)
    os.environ["PATH"] = os.pathsep.join(atual)


def iniciar_lembretes():
    """Avisa por voz + notificação do Windows antes dos compromissos de hoje (somente leitura)."""
    env = ler_env(RAIZ / ".env")
    if env.get("JARVIS_LEMBRETES", "1").strip() == "0" or CFG["cerebro"] not in ("claude", "codex"):
        return
    from integracoes.lembretes import Lembretes, buscar_claude, _prompt, _extrair
    ESTADO.mkdir(exist_ok=True)
    if CFG["cerebro"] == "claude":
        def buscar():
            return buscar_claude(ESTADO, CFG["modelo"])
    else:
        def buscar():
            # Codex tem uma conversa só: consulta apenas quando ninguém está falando com ele.
            if not Turno.ocupado.acquire(blocking=False):
                return None
            try:
                r = SESSAO.perguntar(_prompt(), apps=["Google Calendar"])
            finally:
                Turno.ocupado.release()
            return _extrair(r.get("result", ""))

    def falar(frase):
        EVENTOS.emitir({"tipo": "aviso", "texto": frase})
        if tem_voz():
            EVENTOS.emitir({"tipo": "fala", "texto": frase, "audio": f"/api/voz/{Fala.criar(frase)}"})
        log({"evento": "lembrete"})

    try:
        minutos = int(env.get("JARVIS_LEMBRETE_MINUTOS", "15") or 15)
    except ValueError:
        minutos = 15
    Lembretes(buscar, falar, minutos).iniciar()


def main():
    completar_path()
    if not CFG["pasta"].is_dir():
        sys.exit(f"JARVIS_PASTA não existe: {CFG['pasta']}")
    if CFG["cerebro"] not in ("claude", "codex", "teste", "ollama"):
        sys.exit("JARVIS_CEREBRO deve ser 'claude', 'codex' ou 'ollama'.")
    comando = "codex" if CFG["cerebro"] == "codex" else "claude"
    achou = achar_codex() if comando == "codex" else shutil.which(comando)
    if CFG["cerebro"] not in ("teste", "ollama") and not achou:
        nome = "Codex" if CFG["cerebro"] == "codex" else "Claude Code"
        sys.exit(f"Não achei o {nome} (comando '{comando}'). Instale e faça login antes de abrir o JARVIS.")
    if not tem_voz():
        if motor_fala() == "edge":
            print("Aviso: voz grátis não instalada (pip install -r requisitos-voz-gratis.txt). "
                  "Ele vai responder só em texto na tela.")
        else:
            print("Aviso: sem ELEVENLABS_API_KEY. Ele vai responder só em texto na tela.")
    else:
        print("Voz: " + ("grátis (Edge)" if motor_fala() == "edge" else "ElevenLabs")
              + " | Transcrição: " + ("Whisper local, modelo " + CFG["whisper_modelo"]
                                      if CFG["transcricao"] == "local" else CFG["transcricao"]))
    servidor = ThreadingHTTPServer(("127.0.0.1", CFG["porta"]), Servidor)
    servidor.daemon_threads = True
    url = f"http://localhost:{CFG['porta']}"
    print(f"JARVIS no ar em {url}  (pasta: {CFG['pasta']})")

    def encerrar(*_):
        SESSAO.parar()
        os._exit(0)

    signal.signal(signal.SIGTERM, encerrar)
    threading.Thread(target=aquecer, daemon=True).start()
    iniciar_lembretes()
    if "--sem-abrir" not in sys.argv:
        webbrowser.open(url)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        SESSAO.parar()


if __name__ == "__main__":
    main()
