#!/usr/bin/env python3
"""Preparação segura do .env para a aula 1. Pode ser executado pelo Codex/Claude.
A chave é solicitada sem eco e nunca vai na linha de comando nem no Git.
"""
import argparse
import getpass
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".env"
EXEMPLO = ROOT / ".env.example"

def atualizar(caminho, valores):
    linhas = caminho.read_text(encoding="utf-8").splitlines() if caminho.exists() else EXEMPLO.read_text(encoding="utf-8").splitlines()
    encontradas = set()
    novas = []
    for linha in linhas:
        if "=" in linha and not linha.lstrip().startswith("#"):
            nome = linha.split("=", 1)[0].strip()
            if nome in valores:
                novas.append(nome + "=" + valores[nome])
                encontradas.add(nome)
                continue
        novas.append(linha)
    for nome, valor in valores.items():
        if nome not in encontradas:
            novas.append(nome + "=" + valor)
    caminho.write_text("\n".join(novas) + "\n", encoding="utf-8")
    if os.name != "nt":
        try: caminho.chmod(0o600)
        except OSError: pass

def configurar(cerebro="ollama", pedir_chave=False):
    if cerebro not in ("ollama", "codex", "claude"):
        raise ValueError("Use ollama, codex ou claude.")
    valores = {"JARVIS_CEREBRO": cerebro, "JARVIS_PASTA": str(ROOT),
               "JARVIS_TRANSCRICAO":"elevenlabs",
               "JARVIS_MODELO_VOZ":"eleven_flash_v2_5"}
    if pedir_chave:
        chave = getpass.getpass("Cole a chave ElevenLabs (oculta; Enter para manter): ").strip()
        if chave:
            if "\n" in chave or "\r" in chave:
                raise ValueError("Chave inválida.")
            valores["ELEVENLABS_API_KEY"] = chave
    atualizar(ENV, valores)
    print("Configuração salva localmente em .env (ignorado pelo Git).")
    print("Cérebro escolhido: " + cerebro)
    print("Nenhuma chave foi exibida.")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Configurar JARVIS sem abrir editor de código")
    ap.add_argument("--cerebro", choices=("ollama","codex","claude"), default="ollama")
    ap.add_argument("--pedir-chave", action="store_true", help="Solicita chave ElevenLabs sem exibi-la")
    args=ap.parse_args()
    configurar(args.cerebro,args.pedir_chave)
