# Aula 1 — Criando seu JARVIS com voz ElevenLabs e WhatsApp

Objetivo: clonar o código do JARVIS, instalar as dependências, configurar o cérebro local e a voz, conectar o WhatsApp via MCP e testar leituras reais. Google Agenda fica para a próxima aula.

## Requisitos no Windows
- Git, Python 3.9+ e Node.js 20+ instalados.
- Ollama instalado e executando. Modelo qwen3:4b (pode ser lento sem GPU).
- Conta ElevenLabs com créditos e chave de API individual.
- WhatsApp pessoal com opção Dispositivos conectados.

## 1. Clonar e instalar
Abra PowerShell:
```powershell
git clone https://github.com/brunocunha77/jarvis.git
cd jarvis
npm install --prefix integracoes
ollama pull qwen3:4b
Copy-Item .env.example .env
Copy-Item persona.example.md persona.md
```
**Importante:** a versão deste curso deve ser publicada no repositório antes da gravação; não use a versão antiga do GitHub sem verificar os arquivos `integracoes/`.

## 2. Configurar ElevenLabs
Abra `.env` e preencha sua própria `ELEVENLABS_API_KEY`, sem mostrar a chave no vídeo.
Mantenha:
```env
JARVIS_CEREBRO=ollama
JARVIS_MODELO_VOZ=eleven_flash_v2_5
JARVIS_TRANSCRICAO=elevenlabs
```
Ajuste `JARVIS_PASTA` para a pasta absoluta onde clonou o projeto. Escolha uma voz que sua conta ElevenLabs tenha permissão de usar.
**Nunca compartilhe .env, códigos OAuth, cookies ou tokens**.

## 2A. Validar ElevenLabs sem confundir permissões
O Codex/Claude deve executar `python validar_elevenlabs.py` após salvar a chave. O script faz TTS e STT reais (consome poucos créditos). Um erro 401 em `/v1/user` isoladamente não invalida uma chave restrita sem `user_read`; não use esse endpoint como teste da voz. Se houver variáveis repetidas, use `python configurar.py --cerebro codex` (ou o cérebro escolhido) para deduplicar sem perder a chave.

## 3. Autorizar WhatsApp MCP
Execute `integracoes\\conectar_whatsapp.cmd`. Na aba aberta, faça login/autorização do WhatsApp MCP. Se for necessário parear o celular, o instalador deve executar `node integracoes/parear_whatsapp.mjs`, que abre o QR diretamente no navegador. No celular, abra WhatsApp > Configurações > Dispositivos conectados > Conectar dispositivo e escaneie o QR. Nunca copie ou exiba dados técnicos do QR no terminal.
A sessão OAuth fica no computador do aluno. Ela não vem junto com o Git.

## 4. Ligar o JARVIS
```powershell
python server.py
```
Abra http://localhost:8790, permita microfone e mantenha a janela selecionada.
Barra de espaço: falar. Tecla T: digitar. Tecla H: mostrar texto, quando necessário.

## 5. Demonstração ao vivo
1. "Jarvis, diga olá e confirme que está ouvindo."
2. "Jarvis, quais são minhas conversas recentes no WhatsApp?"
3. "Jarvis, leia as últimas mensagens de [contato que já conversou com você] no WhatsApp."
4. "Jarvis, quem está esperando minha resposta no WhatsApp?"
5. "Jarvis, envie uma mensagem para [contato]." -> Deve recusar / não realizar envio.

O JARVIS lê mensagens, mas não envia respostas pelo WhatsApp nesta aula; as respostas são **faladas pelo ElevenLabs**. Acesso a mensagens e contatos depende da conta e da disponibilidade de dados no servidor MCP.

## Antes de publicar
- Validar em uma instalação limpa após publicar os arquivos da pasta integracoes.
- Ocultar API key, tokens, QR, nomes/números e conteúdo privado durante a gravação.
- Mostrar a etapa OAuth com uma conta de teste ou esconder as mensagens reais.
- Dizer claramente que ElevenLabs e WhatsApp MCP podem ter limites/créditos e que o Ollama consome recursos do computador.
- Google Agenda não é parte desta aula.

## Personalização sem editar código
Na conversa com o JARVIS, por texto (tecla T) ou por voz, diga:
- "Jarvis, seja mais direto."
- "Jarvis, fale de forma mais gentil."
- "Jarvis, responda com mais detalhes."
- "Jarvis, ajuste seu estilo para: use linguagem simples e evite termos técnicos."
- "Jarvis, qual é seu estilo?"
- "Jarvis, volte ao seu jeito normal."

O JARVIS salva o tom localmente em .estado/estilo_chat.json (não é enviado ao Git).
Números e identificadores dos contatos do WhatsApp não são lidos por padrão;
o aluno pode pedir explicitamente os números quando precisar.
