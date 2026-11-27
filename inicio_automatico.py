"""Liga ou desliga a abertura automática do JARVIS quando o computador inicia.

  python inicio_automatico.py --ativar
  python inicio_automatico.py --desativar
  python inicio_automatico.py --status

Windows: cria (ou apaga) um atalho .cmd na pasta Inicializar do usuário.
Mac: cria (ou apaga) um LaunchAgent em ~/Library/LaunchAgents.
Nenhum dos dois exige administrador.
"""
import argparse
import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
NOME = "JARVIS.cmd"
ROTULO_MAC = "com.jarvis.servidor"


def pasta_inicializar():
    return Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def windows(acao):
    atalho = pasta_inicializar() / NOME
    if acao == "status":
        print("Início automático: " + ("ATIVO" if atalho.exists() else "desligado"))
    elif acao == "ativar":
        pythonw = Path(sys.executable).with_name("pythonw.exe")
        exe = pythonw if pythonw.exists() else Path(sys.executable)
        atalho.write_text(
            "@echo off\r\n"
            f'cd /d "{RAIZ}"\r\n'
            f'start "JARVIS" "{exe}" "{RAIZ / "server.py"}"\r\n',
            encoding="utf-8")
        print("Início automático ATIVO: o JARVIS abre sozinho quando o Windows iniciar.")
    else:
        if atalho.exists():
            atalho.unlink()
        print("Início automático desligado.")


def mac(acao):
    plist = Path.home() / "Library" / "LaunchAgents" / f"{ROTULO_MAC}.plist"
    if acao == "status":
        print("Início automático: " + ("ATIVO" if plist.exists() else "desligado"))
    elif acao == "ativar":
        plist.parent.mkdir(parents=True, exist_ok=True)
        estado = RAIZ / ".estado"
        estado.mkdir(exist_ok=True)
        # O PATH do login não inclui Homebrew/npm: passa o PATH atual para achar node, claude e codex.
        caminho = os.environ.get("PATH", "/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin")
        plist.write_text(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>{ROTULO_MAC}</string>
  <key>ProgramArguments</key>
  <array><string>{sys.executable}</string><string>{RAIZ / "server.py"}</string></array>
  <key>WorkingDirectory</key><string>{RAIZ}</string>
  <key>EnvironmentVariables</key><dict><key>PATH</key><string>{caminho}</string></dict>
  <key>RunAtLoad</key><true/>
  <key>StandardOutPath</key><string>{estado / "servidor.log"}</string>
  <key>StandardErrorPath</key><string>{estado / "servidor.log"}</string>
</dict>
</plist>
""", encoding="utf-8")
        subprocess.run(["launchctl", "unload", str(plist)], capture_output=True)
        subprocess.run(["launchctl", "load", str(plist)], capture_output=True)
        print("Início automático ATIVO: o JARVIS abre sozinho quando você entrar no Mac.")
    else:
        if plist.exists():
            subprocess.run(["launchctl", "unload", str(plist)], capture_output=True)
            plist.unlink()
        print("Início automático desligado.")


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--ativar", action="store_true")
    g.add_argument("--desativar", action="store_true")
    g.add_argument("--status", action="store_true")
    a = ap.parse_args()
    acao = "ativar" if a.ativar else "desativar" if a.desativar else "status"
    if sys.platform == "win32":
        windows(acao)
    elif sys.platform == "darwin":
        mac(acao)
    else:
        sys.exit("Início automático disponível no Windows e no Mac.")


if __name__ == "__main__":
    main()
