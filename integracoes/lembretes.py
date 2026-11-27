"""Lembretes proativos: o JARVIS avisa por voz e com notificação do Windows antes de cada
compromisso do Google Agenda.

Funciona enquanto o computador e o JARVIS estiverem ligados (sem VPS).
Só LÊ a agenda. Configuração no .env:
  JARVIS_LEMBRETES=1            (0 desliga)
  JARVIS_LEMBRETE_MINUTOS=15    (antecedência do aviso)
"""
import datetime as dt
import json
import re
import shutil
import subprocess
import sys
import threading
import time

ATUALIZAR_A_CADA = 30 * 60   # relê a agenda a cada 30 min
CHECAR_A_CADA = 30           # confere o relógio a cada 30 s


def _prompt():
    agora = dt.datetime.now().strftime("%d/%m/%Y %H:%M")
    return (f"Agora são {agora} (America/Sao_Paulo). Consulte o Google Agenda (somente leitura) e liste os eventos "
            "de HOJE que começam a partir de agora até 23:59. Ignore eventos de dia inteiro. Responda SOMENTE com "
            'JSON, sem nenhum outro texto: [{"inicio":"HH:MM","titulo":"..."}]. Se não houver, responda [].')


def _extrair(texto):
    m = re.search(r"\[[\s\S]*\]", texto or "")
    if not m:
        return None
    try:
        itens = json.loads(m.group(0))
    except ValueError:
        return None
    hoje = dt.date.today()
    eventos = []
    for item in itens if isinstance(itens, list) else []:
        try:
            h, mi = map(int, str(item.get("inicio", "")).split(":")[:2])
            eventos.append((dt.datetime.combine(hoje, dt.time(h, mi)), str(item.get("titulo") or "compromisso")[:80]))
        except (ValueError, AttributeError):
            continue
    return eventos


def buscar_claude(pasta_estado, modelo=None):
    """Consulta avulsa e barata, fora da conversa principal: só a ferramenta de listar eventos é liberada."""
    claude = shutil.which("claude")
    if not claude:
        return None
    cmd = [claude, "-p", _prompt(), "--output-format", "json",
           "--allowedTools", "mcp__claude_ai_Google_Calendar__list_events,mcp__claude_ai_Google_Calendar__search_events"]
    if modelo:
        cmd += ["--model", modelo]
    try:
        saida = subprocess.run(cmd, cwd=str(pasta_estado), capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=180,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).stdout
        return _extrair(json.loads(saida).get("result", ""))
    except (subprocess.TimeoutExpired, ValueError, OSError):
        return None


def notificar_windows(titulo, texto):
    if sys.platform == "darwin":
        t = titulo.replace('"', "'")
        m = texto.replace('"', "'")
        try:
            subprocess.Popen(["osascript", "-e", f'display notification "{m}" with title "{t}" sound name "Glass"'])
        except OSError:
            pass
        return
    if sys.platform != "win32":
        return
    t = titulo.replace("'", "''")
    m = texto.replace("'", "''")
    script = ("Add-Type -AssemblyName System.Windows.Forms; Add-Type -AssemblyName System.Drawing; "
              "$n = New-Object System.Windows.Forms.NotifyIcon; $n.Icon = [System.Drawing.SystemIcons]::Information; "
              f"$n.BalloonTipTitle = '{t}'; $n.BalloonTipText = '{m}'; $n.Visible = $true; "
              "$n.ShowBalloonTip(15000); Start-Sleep -Seconds 16; $n.Dispose()")
    try:
        subprocess.Popen(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", script],
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError:
        pass


class Lembretes:
    def __init__(self, buscar, falar, antecedencia_min=15):
        self.buscar = buscar          # () -> lista de (datetime, titulo) ou None
        self.falar = falar            # (frase) -> None
        self.antecedencia = dt.timedelta(minutes=antecedencia_min)
        self.eventos = []
        self.avisados = set()
        self.ultima_busca = 0.0

    def iniciar(self):
        threading.Thread(target=self._laco, daemon=True).start()

    def _laco(self):
        time.sleep(20)  # deixa o JARVIS terminar de abrir
        while True:
            try:
                if time.time() - self.ultima_busca > ATUALIZAR_A_CADA:
                    novos = self.buscar()
                    if novos is not None:
                        self.eventos = novos
                        self.ultima_busca = time.time()
                    else:
                        self.ultima_busca = time.time() - ATUALIZAR_A_CADA + 300  # tenta de novo em 5 min
                self._checar()
            except Exception:
                pass
            time.sleep(CHECAR_A_CADA)

    def _checar(self):
        agora = dt.datetime.now()
        for inicio, titulo in self.eventos:
            chave = (inicio.isoformat(), titulo)
            falta = inicio - agora
            if chave in self.avisados or falta <= dt.timedelta(0) or falta > self.antecedencia:
                continue
            self.avisados.add(chave)
            minutos = max(1, round(falta.total_seconds() / 60))
            frase = f"Senhor, em {minutos} minutos: {titulo}, às {inicio.strftime('%H:%M')}."
            self.falar(frase)
            notificar_windows("JARVIS — compromisso", f"{inicio.strftime('%H:%M')} · {titulo}")
