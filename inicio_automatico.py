"""Liga ou desliga a abertura automática do JARVIS quando o Windows inicia.

  python inicio_automatico.py --ativar
  python inicio_automatico.py --desativar
  python inicio_automatico.py --status

Cria (ou apaga) um atalho .cmd na pasta Inicializar do usuário. Não exige administrador.
"""
import argparse
import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
NOME = "JARVIS.cmd"


def pasta_inicializar():
    return Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def main():
    if sys.platform != "win32":
        sys.exit("Início automático disponível só no Windows nesta versão.")
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--ativar", action="store_true")
    g.add_argument("--desativar", action="store_true")
    g.add_argument("--status", action="store_true")
    a = ap.parse_args()
    atalho = pasta_inicializar() / NOME
    if a.status:
        print("Início automático: " + ("ATIVO" if atalho.exists() else "desligado"))
    elif a.ativar:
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


if __name__ == "__main__":
    main()
