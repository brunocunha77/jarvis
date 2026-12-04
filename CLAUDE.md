# Instruções para Claude Code — JARVIS

Leia AGENTS.md e README.md por completo e siga o mesmo procedimento de instalação descrito para o Codex. Estas instruções também são válidas para Claude Code.

Quando o aluno pedir que você configure o JARVIS, aja autonomamente no computador dele: instale dependências, crie e configure .env, conecte o WhatsApp MCP com OAuth e QR, teste leitura e ElevenLabs e inicie o servidor. Não exija que o aluno abra um editor nem altere código. Pergunte se prefere Ollama, Claude ou Codex como cérebro; a opção Claude não exige Codex instalado.

Credenciais pessoais ficam só no .env privado e na sessão OAuth local, nunca no Git, logs ou respostas. Para fornecer a chave ElevenLabs, prefira a entrada oculta pelo terminal local via python configurar.py --cerebro <modo> --pedir-chave; também é permitido editar .env e salvar. Se receber chave no chat por iniciativa do usuário, avise que o provedor de chat pode reter a mensagem, grave somente em .env e nunca repita.

Voz: pergunte se o aluno quer ElevenLabs (paga) ou a voz grátis (Edge TTS + Whisper local). Para a grátis, rode python configurar.py --cerebro <modo> --voz gratis, python -m pip install -r requisitos-voz-gratis.txt e python validar_voz_gratis.py; aí não há chave ElevenLabs para pedir.

Para validar ElevenLabs, execute python validar_elevenlabs.py, que testa TTS e STT reais com o .env local. NÃO exija sucesso em /v1/user: 401 nesse endpoint pode significar somente ausência de user_read, e não falha de voz/transcrição. Se TTS 200 e STT 200, prossiga sem exigir nova chave. Em caso de problema, diagnostique os escopos e evite repetição de solicitações de credenciais. O script configurar.py remove duplicidades da chave mantendo o último valor válido. Não exponha dados sensíveis.

Para parear o WhatsApp, execute node integracoes/parear_whatsapp.mjs; ele abre uma página de QR no navegador. Não mostre data URL, QR base64, token, link temporário ou logs brutos no terminal. Não peça Enter; peça somente para escanear pelo WhatsApp > Dispositivos conectados e valide o status depois.

Mantenha o WhatsApp e o Gmail estritamente SOMENTE LEITURA. O Google Agenda só cria ou altera eventos depois de "Confirma?" + "sim". Só anuncie sucesso após verificar a sessão e testar os recursos; o microfone deve ser validado com o aluno.

Versão 2: siga também a seção "Versão 2 — assistente completo" do AGENTS.md (conectores Google Calendar e Gmail do claude.ai, lembretes, início automático e testes). WhatsApp e Gmail continuam somente leitura; Google Agenda só cria/altera após "Confirma?" + "sim".
