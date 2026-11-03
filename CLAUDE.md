# Instruções para Claude Code — JARVIS (aula 1)

Leia AGENTS.md e README.md por completo e siga o mesmo procedimento de instalação descrito para o Codex. Estas instruções também são válidas para Claude Code.

Quando o aluno pedir que você configure o JARVIS, aja autonomamente no computador dele: instale dependências, crie e configure .env, conecte o WhatsApp MCP com OAuth e QR, teste leitura e ElevenLabs e inicie o servidor. Não exija que o aluno abra um editor nem altere código. Pergunte se prefere Ollama, Claude ou Codex como cérebro; a opção Claude não exige Codex instalado.

Credenciais pessoais ficam só no .env privado e na sessão OAuth local, nunca no Git, logs ou respostas. Para fornecer a chave ElevenLabs, prefira a entrada oculta pelo terminal local via python configurar.py --cerebro <modo> --pedir-chave; também é permitido editar .env e salvar. Se receber chave no chat por iniciativa do usuário, avise que o provedor de chat pode reter a mensagem, grave somente em .env e nunca repita.

Mantenha o WhatsApp estritamente SOMENTE LEITURA. Não conecte Google Agenda nesta primeira aula. Só anuncie sucesso após verificar a sessão e testar os recursos; o microfone deve ser validado com o aluno.
