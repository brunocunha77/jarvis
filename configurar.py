#!/usr/bin/env python3
"""Configura o JARVIS localmente sem expor chaves; remove variáveis duplicadas.

  python configurar.py --cerebro claude                  -> voz ElevenLabs (padrão)
  python configurar.py --cerebro claude --voz gratis     -> voz grátis (Edge) + Whisper local
  python configurar.py --cerebro claude --voz elevenlabs --transcricao local
                                                         -> voz ElevenLabs, mas transcrição no PC
  --whisper auto|leve|medio|forte escolhe o tamanho do Whisper (auto olha o computador).
"""
import argparse
import getpass
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENV = ROOT / ".env"
EXEMPLO = ROOT / ".env.example"
CHAVES_GERENCIADAS = {"ELEVENLABS_API_KEY", "JARVIS_CEREBRO", "JARVIS_PASTA",
                     "JARVIS_TRANSCRICAO", "JARVIS_MODELO_VOZ", "JARVIS_FALA",
                     "JARVIS_WHISPER_MODELO"}
MODELOS_WHISPER = {"leve": "base", "medio": "small", "forte": "large-v3-turbo"}


def ler_env(caminho):
    valores = {}
    try:
        for linha in caminho.read_text(encoding="utf-8-sig").splitlines():
            if "=" in linha and not linha.lstrip().startswith("#"):
                k, v = linha.split("=", 1)
                valores[k.strip()] = v.strip()
    except FileNotFoundError:
        pass
    return valores


def memoria_gb():
    try:
        if os.name == "nt":
            import ctypes

            class Estado(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            e = Estado()
            e.dwLength = ctypes.sizeof(Estado)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(e))
            return e.ullTotalPhys / 1024 ** 3
        if sys.platform == "darwin":
            return int(subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True,
                                      text=True).stdout.strip()) / 1024 ** 3
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1024 ** 3
    except Exception:
        return 8


def tem_nvidia():
    if not shutil.which("nvidia-smi"):
        return False
    try:
        return subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True,
                              timeout=15).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def forca_do_pc():
    """leve, medio ou forte, olhando placa de vídeo, memória e processador."""
    if tem_nvidia():
        return "forte"
    if memoria_gb() >= 15 and (os.cpu_count() or 1) >= 8:
        return "medio"
    return "leve"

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

def configurar(cerebro="ollama", pedir_chave=False, voz=None, transcricao=None, whisper="auto"):
    if cerebro not in ("ollama", "codex", "claude"):
        raise ValueError("Use ollama, codex ou claude.")
    atual = ler_env(ENV)
    valores = {"JARVIS_CEREBRO": cerebro, "JARVIS_PASTA": str(ROOT),
               "JARVIS_MODELO_VOZ": "eleven_flash_v2_5"}
    # Sem --voz, mantém o que já estava escolhido (ElevenLabs para quem nunca escolheu).
    if voz is None and "JARVIS_FALA" not in atual:
        voz = "elevenlabs"
    if voz == "gratis":
        valores["JARVIS_FALA"] = "edge"
        transcricao = transcricao or "local"
    elif voz == "elevenlabs":
        valores["JARVIS_FALA"] = "elevenlabs"
        transcricao = transcricao or "elevenlabs"
    if transcricao:
        valores["JARVIS_TRANSCRICAO"] = transcricao
    if transcricao == "local" or (transcricao is None and atual.get("JARVIS_TRANSCRICAO") == "local"):
        if whisper != "auto" or "JARVIS_WHISPER_MODELO" not in atual:
            forca = forca_do_pc() if whisper == "auto" else whisper
            valores["JARVIS_WHISPER_MODELO"] = MODELOS_WHISPER[forca]
    if pedir_chave:
        chave = getpass.getpass("Cole a chave ElevenLabs (oculta; Enter para manter): ").strip()
        if chave:
            if "\n" in chave or "\r" in chave or "=" in chave or " " in chave:
                raise ValueError("Formato de chave inesperado.")
            valores["ELEVENLABS_API_KEY"] = chave
    atualizar(ENV, valores)
    print("Configuração salva em .env, sem entradas duplicadas.")
    print("Cérebro escolhido: " + cerebro)
    final = ler_env(ENV)
    print("Voz: " + ("grátis (Edge)" if final.get("JARVIS_FALA") == "edge" else "ElevenLabs"))
    if final.get("JARVIS_TRANSCRICAO") == "local":
        print("Transcrição: Whisper local, modelo " + final.get("JARVIS_WHISPER_MODELO", "small"))
    else:
        print("Transcrição: ElevenLabs")
    print("Credenciais não exibidas.")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Prepara .env sem edição manual ou duplicação de chaves")
    ap.add_argument("--cerebro", choices=("ollama", "codex", "claude"), default="ollama")
    ap.add_argument("--pedir-chave", action="store_true", help="Solicita a chave em entrada local oculta")
    ap.add_argument("--voz", choices=("elevenlabs", "gratis"),
                    help="elevenlabs (pago) ou gratis (Edge + Whisper local). Sem isso, mantém a escolha atual.")
    ap.add_argument("--transcricao", choices=("elevenlabs", "local"),
                    help="Onde transcrever a sua fala (local = Whisper no computador)")
    ap.add_argument("--whisper", choices=("auto", "leve", "medio", "forte"), default="auto",
                    help="Tamanho do Whisper local: auto olha o computador")
    args = ap.parse_args()
    configurar(args.cerebro, args.pedir_chave, args.voz, args.transcricao, args.whisper)
