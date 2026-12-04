"""Instalação guiada do JARVIS para quem não é técnico.

O agente (Claude Code ou Codex) usa este script passo a passo. O aluno só cola a chave
e clica em "Conectar"; o script abre a página certa e espera a conexão sozinho.

  python assistente_instalacao.py status            -> checklist do que falta
  python assistente_instalacao.py abrir <item>      -> abre a página/janela certa
  python assistente_instalacao.py esperar <item>    -> espera até o item ficar pronto (até 10 min)

Itens: chave, elevenlabs, whatsapp, agenda, gmail
(Com a voz grátis, JARVIS_FALA=edge, o item "chave" vira "vozgratis": instale com
 python -m pip install -r requisitos-voz-gratis.txt e teste com python validar_voz_gratis.py)

Nunca imprime chaves, tokens, QR, telefones nem conteúdo de mensagens/e-mails.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))
SEM_JANELA = getattr(subprocess, "CREATE_NO_WINDOW", 0)
URL_CONECTORES_CLAUDE = "https://claude.ai/settings/connectors"
URL_CHAVE_ELEVEN = "https://elevenlabs.io/app/settings/api-keys"


def env():
    valores = {}
    try:
        for linha in (RAIZ / ".env").read_text(encoding="utf-8").splitlines():
            if "=" in linha and not linha.strip().startswith("#"):
                k, v = linha.split("=", 1)
                valores[k.strip()] = v.strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    return valores


def cerebro():
    return env().get("JARVIS_CEREBRO", "claude").strip() or "claude"

# ------------------------------------------------------------ verificações

PLANOS_PAGOS = ("pro", "max", "ultra", "team", "enterprise")


def conta_cerebro():
    """(ok, motivo). Nunca imprime e-mail nem token."""
    if cerebro() == "codex":
        try:
            import server
            codex = server.achar_codex()
            if not codex:
                return False, "Codex não instalado. Instale o app Codex (Microsoft Store no Windows, site da OpenAI no Mac) e faça login."
            saida = subprocess.run([codex, "login", "status"], capture_output=True, text=True,
                                   timeout=30, creationflags=SEM_JANELA)
            texto = (saida.stdout + saida.stderr).lower()
            if "logged in" in texto and "not logged" not in texto:
                return True, "Codex logado."
            return False, "Codex sem login. Abra o app Codex e entre com sua conta ChatGPT (plano pago)."
        except Exception:
            return False, "Não consegui verificar o Codex."
    claude = shutil.which("claude")
    if not claude:
        return False, "Claude Code não instalado."
    try:
        st = json.loads(subprocess.run([claude, "auth", "status"], capture_output=True, text=True,
                                       timeout=30, creationflags=SEM_JANELA).stdout)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return False, "Não consegui verificar o login do Claude Code."
    if not st.get("loggedIn"):
        return False, ("Claude Code sem login. No navegador, entre na MESMA conta Claude paga (Pro ou Max) "
                       "antes de autorizar.")
    plano = str(st.get("subscriptionType") or st.get("planTier") or "").lower()
    if st.get("authMethod") == "claude.ai" and plano not in PLANOS_PAGOS:
        return False, ("A conta logada no Claude Code é gratuita. O JARVIS precisa de Claude Pro ou Max. "
                       "Saia e entre com a conta paga, ou assine o Pro, ou use o Codex como cérebro.")
    return True, f"Claude Code logado (plano {plano or 'API'})."


def tem_chave():
    return bool(env().get("ELEVENLABS_API_KEY"))


def voz_gratis():
    return env().get("JARVIS_FALA", "").strip().lower() == "edge"


def usa_whisper_local():
    return env().get("JARVIS_TRANSCRICAO", "").strip().lower() == "local"


def voz_gratis_instalada():
    import importlib.util
    pacotes = (["edge_tts"] if voz_gratis() else []) + (["faster_whisper"] if usa_whisper_local() else [])
    return all(importlib.util.find_spec(p) is not None for p in pacotes)


def whatsapp_pronto():
    try:
        from integracoes.whatsapp_bridge import executar
        st = executar("get_session_status")
        return all(re.search(rf'"{k}"\s*:\s*true', st) for k in ("connected", "loggedIn", "ready"))
    except Exception:
        return False


def _conectores_claude():
    claude = shutil.which("claude")
    if not claude:
        return set()
    try:
        saida = subprocess.run([claude, "-p", "ok", "--output-format", "stream-json", "--verbose",
                                "--max-turns", "1"], input="", capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=120, cwd=str(RAIZ / ".estado"),
                               creationflags=SEM_JANELA).stdout
        init = json.loads(saida.splitlines()[0])
        return {s["name"] for s in init.get("mcp_servers", []) if s.get("status") == "connected"}
    except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
        return set()


def _apps_codex():
    try:
        import server  # reaproveita a sessão do Codex do próprio JARVIS
        s = server.SessaoCodex()
        s.iniciar()
        s.apps_prontas.wait(timeout=25)
        apps = set(s.apps_ids)
        s.parar()
        return apps
    except Exception:
        return set()


def conectado(app):
    """app: 'Google Calendar' ou 'Gmail'."""
    if cerebro() == "codex":
        return app in _apps_codex()
    return ("claude.ai " + app) in _conectores_claude()


ITENS = {
    "chave": ("Chave ElevenLabs", tem_chave),
    "vozgratis": ("Voz grátis instalada (Edge + Whisper local)", voz_gratis_instalada),
    "whatsapp": ("WhatsApp", whatsapp_pronto),
    "agenda": ("Google Agenda", lambda: conectado("Google Calendar")),
    "gmail": ("Gmail", lambda: conectado("Gmail")),
}

# ------------------------------------------------------------ abrir páginas


def abrir_codex_desktop():
    if sys.platform == "darwin":
        return subprocess.run(["open", "-a", "Codex"]).returncode == 0
    try:
        app_id = subprocess.run(["powershell", "-NoProfile", "-Command",
                                 "(Get-StartApps | Where-Object Name -like 'Codex*' | Select-Object -First 1).AppID"],
                                capture_output=True, text=True, timeout=20, creationflags=SEM_JANELA).stdout.strip()
        if app_id:
            subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + app_id])
            return True
    except (OSError, subprocess.TimeoutExpired):
        pass
    return False


def abrir(item):
    if item == "elevenlabs":
        webbrowser.open(URL_CHAVE_ELEVEN)
        print("Abri a página de chaves da ElevenLabs. Crie uma chave com acesso a Text to Speech e Speech to Text e copie.")
    elif item == "chave":
        # Janela própria com entrada oculta: a chave nunca passa pelo chat nem pelo terminal do agente.
        if sys.platform == "darwin":
            comando = f"cd '{RAIZ}' && '{sys.executable}' configurar.py --cerebro {cerebro()} --pedir-chave"
            subprocess.Popen(["osascript", "-e", 'tell application "Terminal" to activate',
                              "-e", f'tell application "Terminal" to do script "{comando}"'])
        else:
            cmd = f'"{sys.executable}" "{RAIZ / "configurar.py"}" --cerebro {cerebro()} --pedir-chave & pause'
            subprocess.Popen(["cmd", "/c", "start", "Chave ElevenLabs", "cmd", "/c", cmd], cwd=str(RAIZ))
        print("Abri uma janela pedindo a chave ElevenLabs. Cole a chave (ela fica oculta), aperte Enter e feche a janela.")
    elif item == "whatsapp":
        subprocess.run(["node", str(RAIZ / "integracoes" / "parear_whatsapp.mjs")], cwd=str(RAIZ))
    elif item in ("agenda", "gmail"):
        nome = "Google Calendar" if item == "agenda" else "Gmail"
        if cerebro() == "codex":
            abrir_codex_desktop()
            print(f"Abri o Codex. Clique em Plugins, procure {nome}, clique em Conectar e entre com sua conta Google.")
        else:
            webbrowser.open(URL_CONECTORES_CLAUDE)
            print(f"Abri os Conectores do Claude. Procure {nome}, clique em Conectar e entre com sua conta Google.")
    else:
        sys.exit("Item desconhecido. Use: chave, elevenlabs, whatsapp, agenda ou gmail.")


def esperar(item, limite=600):
    nome, verificar = ITENS[item]
    inicio = time.time()
    while time.time() - inicio < limite:
        if verificar():
            print(f"{nome}: CONECTADO.")
            return 0
        time.sleep(20)
    print(f"{nome}: ainda não conectado após {limite // 60} minutos.")
    return 1


def status():
    print(f"Cérebro: {cerebro()}")
    ok, motivo = conta_cerebro()
    print(f"[{'OK' if ok else 'FALTA'}] Conta do cérebro: {motivo}")
    if not ok:
        print("Resolva a conta do cérebro antes dos outros itens.")
        return
    print("Voz: " + ("grátis (Edge)" if voz_gratis() else "ElevenLabs")
          + " | Transcrição: " + ("Whisper local" if usa_whisper_local() else "ElevenLabs"))
    for chave, (nome, verificar) in ITENS.items():
        if chave == "chave" and voz_gratis() and usa_whisper_local():
            continue  # voz grátis completa: não precisa de chave ElevenLabs
        if chave == "vozgratis" and not (voz_gratis() or usa_whisper_local()):
            continue
        print(f"[{'OK' if verificar() else 'FALTA'}] {nome}")


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("status", "abrir", "esperar", "conta"):
        sys.exit(__doc__)
    if sys.argv[1] == "conta":
        ok, motivo = conta_cerebro()
        print(("OK: " if ok else "FALTA: ") + motivo)
        sys.exit(0 if ok else 1)
    if sys.argv[1] == "status":
        status()
    elif len(sys.argv) < 3:
        sys.exit("Diga o item: chave, elevenlabs, whatsapp, agenda ou gmail.")
    elif sys.argv[1] == "abrir":
        abrir(sys.argv[2])
    else:
        sys.exit(esperar(sys.argv[2]))


if __name__ == "__main__":
    main()
