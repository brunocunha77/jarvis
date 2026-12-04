#!/usr/bin/env python3
"""Valida a voz grátis do JARVIS: Edge TTS (fala) e Whisper local (transcrição).

Gera uma frase com a voz Edge e transcreve com o Whisper no próprio computador.
Na primeira vez, baixa o modelo do Whisper (de 150 MB a 1,6 GB, conforme o tamanho).
Não usa chave nenhuma e não grava o áudio de teste.

  python validar_voz_gratis.py
"""
import asyncio
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FRASE = "Olá, Senhor. Teste da voz do Jarvis."


def ler_env(caminho):
    valores = {}
    try:
        for linha in caminho.read_text(encoding="utf-8-sig").splitlines():
            if "=" in linha and not linha.lstrip().startswith("#"):
                k, v = linha.split("=", 1)
                valores[k.strip()] = v.strip().strip('"').strip("'")
    except FileNotFoundError:
        pass
    return valores


def gerar_fala(voz):
    import edge_tts

    async def falar():
        audio = bytearray()
        async for parte in edge_tts.Communicate(FRASE, voz).stream():
            if parte["type"] == "audio":
                audio.extend(parte["data"])
        return bytes(audio)

    return asyncio.run(falar())


def transcrever(audio):
    sys.path.insert(0, str(ROOT))
    import server  # usa o mesmo Whisper do JARVIS (placa NVIDIA se tiver, senão o processador)
    server.CFG["transcricao"] = "local"
    server.carregar_whisper_local()
    inicio = time.time()
    texto = server.transcrever_local(audio, "audio/mpeg")
    return texto, time.time() - inicio


def main():
    env = ler_env(ROOT / ".env")
    voz = env.get("JARVIS_VOZ_EDGE", "pt-BR-AntonioNeural")
    modelo = env.get("JARVIS_WHISPER_MODELO", "small")
    try:
        import edge_tts  # noqa: F401
        import faster_whisper  # noqa: F401
    except ImportError:
        print("FALHA: falta instalar. Rode: python -m pip install -r requisitos-voz-gratis.txt")
        return 2

    print(f"Testando a voz grátis ({voz})...")
    try:
        audio = gerar_fala(voz)
        if not audio:
            raise RuntimeError("não veio áudio")
        print(f"Voz: OK ({len(audio) // 1024} KB de áudio).")
    except Exception as erro:
        print("Voz: FALHOU — " + type(erro).__name__ + ": " + str(erro)[:200])
        print("A voz grátis precisa de internet. Confira a conexão, antivírus ou firewall.")
        return 1

    print(f"Testando o Whisper local (modelo {modelo}). Na 1ª vez ele baixa o modelo, pode demorar...")
    try:
        texto, segundos = transcrever(audio)
    except Exception as erro:
        print("Whisper: FALHOU — " + type(erro).__name__ + ": " + str(erro)[:200])
        return 1
    if "jarvis" not in texto.lower() and "teste" not in texto.lower():
        print("Whisper: transcreveu, mas o texto saiu diferente: " + texto[:120])
        return 1
    print(f"Whisper: OK em {segundos:.1f} s. Entendeu: {texto}")
    if segundos > 4:
        print("Ficou lento neste computador. Sugestão: python configurar.py --cerebro <o seu> --whisper leve")
    print("Voz grátis pronta.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
