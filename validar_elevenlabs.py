#!/usr/bin/env python3
"""Valida ElevenLabs para o JARVIS usando TTS e STT, não /v1/user.

O endpoint /v1/user pode retornar 401 em chaves restritas sem user_read;
isso NÃO significa que TTS e STT estejam inválidos.
Não registra chave, conteúdo da resposta nem áudio de teste em arquivos.
Atenção: testes reais de TTS/STT podem consumir créditos.
"""
import argparse
import json
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def ler_env(caminho):
    valores = {}
    contagem = {}
    for linha in caminho.read_text(encoding="utf-8-sig").splitlines():
        if "=" not in linha or linha.lstrip().startswith("#"):
            continue
        chave, valor = linha.split("=", 1)
        chave = chave.strip()
        valores[chave] = valor.strip().strip('"').strip("'")
        contagem[chave] = contagem.get(chave, 0) + 1
    return valores, contagem

def requisicao(url, chave, body, content_type, timeout=35):
    req = urllib.request.Request(url, data=body, method="POST",
        headers={"xi-api-key": chave, "Content-Type": content_type})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        bruto = exc.read(1600)
        try:
            detalhe = json.loads(bruto.decode("utf-8", "replace")).get("detail", {})
            if isinstance(detalhe, dict):
                codigo = detalhe.get("code") or detalhe.get("status") or detalhe.get("type") or "api_error"
            else:
                codigo = "api_error"
        except (ValueError, AttributeError):
            codigo = "api_error"
        raise RuntimeError(f"HTTP {exc.code} ({codigo})") from None

def multipart(audio):
    fronteira = "----Jarvis" + uuid.uuid4().hex
    separador = fronteira.encode()
    partes = []
    def campo(nome, valor):
        partes.append(b"--"+separador+b"\r\n"+f'Content-Disposition: form-data; name="{nome}"'.encode()
                      +b"\r\n\r\n"+valor.encode()+b"\r\n")
    campo("model_id", "scribe_v1")
    campo("language_code", "por")
    partes.append(b"--"+separador+b'\r\nContent-Disposition: form-data; name="file"; filename="teste.mp3"\r\n'
                  +b"Content-Type: audio/mpeg\r\n\r\n"+audio+b"\r\n")
    partes.append(b"--"+separador+b"--\r\n")
    return b"".join(partes), "multipart/form-data; boundary="+fronteira

def validar(caminho):
    if not caminho.is_file():
        print("FALHA: .env não encontrado. Execute configurar.py primeiro.")
        return 2
    valores, contagem = ler_env(caminho)
    duplicadas = [c for c in ("ELEVENLABS_API_KEY", "JARVIS_VOZ") if contagem.get(c, 0) > 1]
    if duplicadas:
        print("FALHA: variáveis duplicadas no .env. Execute configurar.py para corrigir.")
        return 2
    chave = valores.get("ELEVENLABS_API_KEY", "")
    voz = valores.get("JARVIS_VOZ", "xHUwLsLfyqiYOIVTzLRW")
    if not chave:
        print("FALHA: preencha a chave ElevenLabs no .env usando entrada oculta.")
        return 2
    print("Testando Text to Speech com a chave do .env...")
    dados = json.dumps({"text": "Olá, teste do Jarvis.",
                        "model_id": "eleven_flash_v2_5"}, ensure_ascii=False).encode("utf-8")
    try:
        status, audio = requisicao(
            "https://api.elevenlabs.io/v1/text-to-speech/"+voz,
            chave, dados, "application/json")
        if status != 200 or not audio:
            raise RuntimeError("TTS não retornou áudio.")
        print("TTS: OK (HTTP 200).")
    except (RuntimeError, OSError, TimeoutError) as exc:
        print("TTS: FALHOU — "+str(exc))
        print("Confira escopo text_to_speech, voz autorizada e créditos; não conclua que a chave é inválida usando /v1/user.")
        return 1
    print("Testando Speech to Text com o áudio gerado...")
    corpo, tipo = multipart(audio)
    try:
        status, conteudo = requisicao(
            "https://api.elevenlabs.io/v1/speech-to-text", chave, corpo, tipo)
        if status != 200:
            raise RuntimeError("STT sem resposta válida.")
        json.loads(conteudo.decode("utf-8"))
        print("STT: OK (HTTP 200).")
    except (RuntimeError, OSError, TimeoutError, ValueError) as exc:
        print("STT: FALHOU — "+str(exc))
        print("Confira escopo speech_to_text e créditos; TTS pode continuar funcional.")
        return 1
    print("ElevenLabs pronto para voz e transcrição. /v1/user não é requisito.")
    return 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Validação funcional TTS/STT ElevenLabs")
    ap.add_argument("--env", type=Path, default=ROOT / ".env",
                    help="Caminho do arquivo .env local")
    args = ap.parse_args()
    sys.exit(validar(args.env))
