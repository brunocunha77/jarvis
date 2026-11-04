# Instruções para Codex — JARVIS (aula 1)

## Missão
Quando o aluno pedir "configure o JARVIS", faça os passos por ele. O aluno não precisa abrir editor de código nem digitar comandos no terminal: use suas ferramentas locais. Leia README.md e AGENTS.md. Pergunte só o que não puder descobrir de modo seguro.

## Escopo da primeira aula
- Cérebro: o aluno escolhe Ollama local, Codex ou Claude. Não exigir a instalação dos três.
- ElevenLabs: voz e transcrição, usando API key pessoal.
- WhatsApp MCP: somente leitura, com OAuth local e vínculo pelo celular.
- Se o aluno estiver fazendo SOMENTE a Aula 1, nao configure Google Agenda nem outros conectores.
- Se ele pedir a Aula 2, leia AULA_02_GOOGLE_AGENDA_CODEX.md e configure exclusivamente o Google Calendar ja conectado ao Codex Desktop, somente leitura. Nao use Google Cloud, Pipedream nem configure credenciais externas para esta modalidade. Nao tente a Aula 2 em Claude/Ollama sem suporte comprovado.
- Nunca envie, apague ou altere mensagens WhatsApp, mesmo que o aluno peça nesta versão.

## Instalação automatizada no Windows
1. Confirme Git, Python 3.9+, Node 20+, npm e o cérebro escolhido. Instale dependências necessárias com consentimento. Se escolher Ollama, garanta que está instalado, rodando e com qwen3:4b disponível.
2. Execute: npm ci --prefix integracoes.
3. Execute: python configurar.py --cerebro ollama (ou codex, ou claude, conforme a escolha). Esse script prepara .env com a pasta absoluta do projeto e transcrição ElevenLabs. Preserve opções existentes.
4. Se persona.md não existir, copie persona.example.md para persona.md.
5. Para a chave ElevenLabs, prefira executar python configurar.py --cerebro <modo> --pedir-chave; a entrada é oculta localmente. Como alternativa, o aluno pode preencher ELEVENLABS_API_KEY= dentro do arquivo .env e salvar. Se ele voluntariamente enviar a chave dentro do chat privado do agente, grave-a APENAS em .env e não a repita na resposta; explique que enviar segredos a um provedor de chat pode gerar retenção. Nunca coloque chaves em comandos de linha, Git, logs ou commits.
5A. Valide ElevenLabs somente por TTS e STT: execute python validar_elevenlabs.py depois de salvar a chave. Esse teste faz duas chamadas pequenas e pode consumir créditos. Não use GET /v1/user como verificação obrigatória: chaves restritas sem permissão user_read podem receber HTTP 401 ali, embora TTS/STT funcionem perfeitamente. Se TTS 200 e STT 200, a chave está apta para a aula. Se algum dos dois falhar, diagnostique escopo (text_to_speech/speech_to_text), permissões de voz, créditos ou endpoint pela mensagem do serviço; NÃO solicite chaves novas repetidamente. Antes de testar, elimine duplicidades com python configurar.py --cerebro <modo>, preservando o último valor de ELEVENLABS_API_KEY no .env. Nunca mostre a chave nem imprima corpos completos de erros.
6. Autorize WhatsApp: execute integracoes/conectar_whatsapp.cmd no Windows ou node integracoes/whatsapp_readonly.mjs list. O aluno faz OAuth no navegador. Se o status disser que o telefone ainda não está vinculado, execute node integracoes/parear_whatsapp.mjs. O script abre uma página com o QR diretamente no navegador. Nunca mostre QR como base64, data URL ou link temporário no terminal; não peça ao aluno para copiar links ou pressionar Enter. Peça apenas para escanear o QR no celular em WhatsApp > Dispositivos conectados e depois verifique o status.
7. Verifique com node integracoes/whatsapp_readonly.mjs call get_session_status; exija connected=true, loggedIn=true e ready=true. O login do ChatGPT NÃO substitui o vínculo local do JARVIS.
8. Inicie python server.py e abra http://localhost:8790. Teste a consulta de conversas e de histórico com as ferramentas allowlist, sem citar conteúdos privados. Teste ElevenLabs e explique ao aluno como usar barra de espaço para falar e T para digitar.
9. Antes de concluir, execute verificações de compilação/instalação e explique claramente o que está validado e o que depende da prova de microfone pelo aluno.

## Personalização sem código
O usuário fala no próprio JARVIS "seja mais direto", "seja mais gentil", "volte ao jeito normal". Salva em .estado/estilo_chat.json. Por padrão nunca lê telefones de contatos, exceto se pedido.

## Restrições
- Apenas ferramentas do WhatsApp na allowlist de leitura. NÃO habilite send_message nem ferramentas de escrita.
- Arquivos .env, persona.md, .estado/ e sessões OAuth são privados, excluídos do Git.
- Nunca exiba tokens, URLs OAuth, telefones nem mensagens reais em vídeo, logs ou respostas.
- A ponte WhatsApp é comum a Ollama, Codex e Claude. Não substitua por acessos arbitrários à conta.
- O aluno não precisa editar código: o agente deve fazer as alterações e testes.
