#!/usr/bin/env python3
"""Configura o JARVIS localmente sem expor chaves; remove variáveis duplicadas."""
import argparse
import getpass
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".env"
EXEMPLO = ROOT / ".env.example"
CHAVES_GERENCIADAS = {"ELEVENLABS_API_KEY", "JARVIS_CEREBRO", "JARVIS_PASTA",
                     "JARVIS_TRANSCRICAO", "JARVIS_MODELO_VOZ"}

def atualizar(caminho, valores):
    origem = caminho if caminho.exists() else EXEMPLO
    linhas = origem.read_text(encoding="utf-8-sig").splitlines()
    # No .env, a última ocorrência é a que o JARVIS usa. Preserve-a quando
    # o aluno não estiver substituindo o valor, eliminando duplicações antigas.
    ultimos = {}
    for linha in linhas:
        if "=" in linha and not linha.lstrip().startswith("#"):
            chave, valor = linha.split("=", 1)
            chave = chave.strip()
            if chave in CHAVES_GERENCIADAS:
                ultimos[chave] = valor.strip()
    ultimos.update(valores)
    novas, gravadas = [], set()
    for linha in linhas:
        if "=" in linha and not linha.lstrip().startswith("#"):
            chave = linha.split("=", 1)[0].strip()
            if chave in CHAVES_GERENCIADAS:
                if chave not in gravadas:
                    novas.append(chave + "=" + ultimos.get(chave, ""))
                    gravadas.add(chave)
                continue
        novas.append(linha)
    for chave, valor in ultimos.items():
        if chave not in gravadas:
            novas.append(chave + "=" + valor)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_name(caminho.name + ".tmp")
    temporario.write_text("\n".join(novas) + "\n", encoding="utf-8")
    if os.name != "nt":
        try: temporario.chmod(0o600)
        except OSError: pass
    temporario.replace(caminho)

def configurar(cerebro="ollama", pedir_chave=False):
    if cerebro not in ("ollama", "codex", "claude"):
        raise ValueError("Use ollama, codex ou claude.")
    valores = {"JARVIS_CEREBRO": cerebro, "JARVIS_PASTA": str(ROOT),
               "JARVIS_TRANSCRICAO": "elevenlabs",
               "JARVIS_MODELO_VOZ": "eleven_flash_v2_5"}
    if pedir_chave:
        chave = getpass.getpass("Cole a chave ElevenLabs (oculta; Enter para manter): ").strip()
        if chave:
            if "\n" in chave or "\r" in chave or "=" in chave or " " in chave:
                raise ValueError("Formato de chave inesperado.")
            valores["ELEVENLABS_API_KEY"] = chave
    atualizar(ENV, valores)
    print("Configuração salva em .env, sem entradas duplicadas.")
    print("Cérebro escolhido: " + cerebro)
    print("Credenciais não exibidas.")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Prepara .env sem edição manual ou duplicação de chaves")
    ap.add_argument("--cerebro", choices=("ollama", "codex", "claude"), default="ollama")
    ap.add_argument("--pedir-chave", action="store_true", help="Solicita a chave em entrada local oculta")
    args = ap.parse_args()
    configurar(args.cerebro, args.pedir_chave)
