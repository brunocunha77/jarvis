# JARVIS — Assistente pessoal com IA, voz ElevenLabs e WhatsApp

Construa seu próprio assistente JARVIS no computador, converse por voz, personalize a personalidade pelo chat e consulte mensagens do WhatsApp. **A primeira aula cobre apenas ElevenLabs e WhatsApp MCP em modo somente leitura.** Google Agenda fica para uma próxima aula.

**Você NÃO precisa saber programar, abrir VS Code ou editar arquivos de código.** Codex ou Claude Code podem instalar e configurar o projeto por você, diretamente pelo chat, depois de clonar este repositório. O arquivo .env será criado automaticamente; a chave pode ser preenchida de forma segura com um prompt local ou diretamente no .env.

## Resultado da primeira aula

- Interface da esfera animada no navegador, microfone com barra de espaço e texto com tecla T.
- Cérebro à escolha: Ollama local, Codex ou Claude.
- Transcrição e voz com ElevenLabs.
- WhatsApp MCP conectado via autorização OAuth + QR no celular; lê conversas e histórico sem enviar mensagens.
- Ajustes de personalidade pelo próprio chat: "Jarvis, seja mais direto", "fale de forma mais gentil", "volte ao normal". Preferências persistentes.
- Contatos com número em vez de nome são descritos como "contato sem nome cadastrado"; telefones só são ditos quando solicitados.

## Instalação assistida com Codex OU Claude (recomendada)

**Passo 1:** instale o aplicativo Codex OU Claude Code que preferir; instale Git se necessário. O agente ajudará com Python, Node e as outras dependências. Faça login no agente selecionado.

**Passo 2:** abra o chat do Codex ou Claude Code com acesso ao seu computador e envie:

> Quero instalar meu JARVIS conforme este repositório: https://github.com/brunocunha77/jarvis . Clone especificamente a tag `aula-1-v1.0.0` (não a branch `main`), leia README.md, AGENTS.md e CLAUDE.md e configure tudo automaticamente para a primeira aula. Não quero abrir editor de código. Preciso de ElevenLabs para transcrição e voz e WhatsApp MCP somente leitura. Pergunte qual cérebro quero usar, configure o .env, instale as dependências, autorize e teste o WhatsApp e abra o JARVIS no navegador. Não mostre segredos ou mensagens privadas.

O Codex ou Claude executará os comandos em seu lugar e pedirá sua participação somente para autorizar ElevenLabs e WhatsApp. **Não é necessário instalar Codex e Claude ao mesmo tempo.**

**Passo 3:** o agente perguntará a preferência de cérebro, a chave da ElevenLabs e solicitará que você autorize o WhatsApp no navegador e, se necessário, escaneie o QR no celular.

**Como fornecer a chave ElevenLabs sem programar:** o agente pode abrir um prompt local oculto usando o comando python configurar.py --cerebro ollama --pedir-chave (ou codex/claude); você apenas cola a chave. Alternativamente, abra .env com o Bloco de Notas, preencha a linha ELEVENLABS_API_KEY= e salve. Se optar por enviar a chave no chat do Codex/Claude, o agente poderá gravá-la no .env, mas **mensagens de chat podem ficar armazenadas pelo provedor**; prefira a entrada oculta. Nunca envie chaves em comentários do GitHub, vídeos, prints ou chats públicos.

## Instalação manual opcional — Windows

Este caminho é apenas para quem quiser; os comandos abaixo podem ser executados pelo Codex ou Claude automaticamente:

1. Instale Git, Python 3.9+, Node.js 20+, npm e um cérebro (Ollama, Codex ou Claude).
2. No PowerShell:

    git clone https://github.com/brunocunha77/jarvis.git
    cd jarvis
    npm ci --prefix integracoes
    python configurar.py --cerebro ollama --pedir-chave

3. Com Ollama, rode: ollama pull qwen3:4b. Para usar Codex ou Claude como cérebro, troque o argumento --cerebro na configuração e verifique se o CLI escolhido está instalado e logado. Em PCs modestos, Ollama pode responder mais lentamente.
4. Copie persona.example.md para persona.md se faltar.
5. No Windows, abra integracoes/conectar_whatsapp.cmd. Autorize OAuth no navegador. Se o WhatsApp não estiver vinculado, execute node integracoes/parear_whatsapp.mjs. O QR abre automaticamente no navegador, em uma página simples; basta escanear com o WhatsApp no celular. Não é necessário copiar textos, URLs ou pressionar Enter no terminal.
6. Valide a conexão: node integracoes/whatsapp_readonly.mjs call get_session_status. Deve mostrar connected, loggedIn e ready como true.
7. Inicie: python server.py. Abra http://localhost:8790.

**Atenção:** sua conta ElevenLabs precisa ter créditos e permissão de uso da voz. O provedor WhatsApp MCP pode ter limites ou exigir nova autorização. O JARVIS se conecta ao WhatsApp com uma sessão local própria: uma conexão anterior no ChatGPT não o autentica automaticamente.

## Validação do ElevenLabs (sem falso erro 401)

O Codex ou Claude deve executar `python validar_elevenlabs.py` depois de salvar a chave no `.env`. O teste faz uma pequena geração TTS e uma transcrição STT (pode consumir créditos), sem exibir a chave nem o conteúdo privado. **O endpoint `/v1/user` não deve ser usado para determinar se a chave do JARVIS funciona**: chaves restritas podem retornar `401` nele por falta do escopo `user_read`, mesmo que TTS e STT estejam autorizados. Se os dois testes retornarem HTTP 200, continue a instalação normalmente.

Se o `.env` contiver a mesma variável duas vezes, execute `python configurar.py --cerebro codex` (ou `claude`/`ollama`), que remove duplicidades preservando a chave salva. Nunca solicite outra chave apenas por erro em `/v1/user`.

## Como conversar com o JARVIS

- Segure **espaço** para falar. Solte para transcrever. A primeira vez, permita o microfone no navegador.
- Pressione **T** para digitar.
- Pressione **H** para mostrar ou esconder o histórico visível.
- Diga: "Quais são minhas conversas recentes no WhatsApp?"
- Diga: "Leia as mensagens de [nome do contato] no WhatsApp."
- Diga: "Quem está esperando minha resposta no WhatsApp?"
- Diga: "Jarvis, seja mais direto." ou "Jarvis, fale de forma mais gentil."
- Para reverter a personalidade: "Jarvis, volte ao seu jeito normal."

O JARVIS somente **consulta** o WhatsApp: não envia, não marca como lidas e não exclui mensagens. Ele pode responder **em voz alta para você**, não responder ao remetente no WhatsApp. O uso por voz depende de disponibilidade da API ElevenLabs.

## Privacidade e segurança

- **Nunca publique o arquivo .env nem copie tokens para GitHub.** .env, persona.md, .estado/, cache do OAuth e node_modules/ são ignorados pelo Git.
- Cada aluno usa sua própria conta WhatsApp e chave ElevenLabs. Não distribuímos sessões, números ou chaves do instrutor.
- A sessão OAuth fica no dispositivo local; se for solicitada uma autorização de terceiros, confira o domínio e as permissões.
- Os dados de conversas não entram no Git. Evite filmar a tela com números, QR ou mensagens privadas visíveis.
- O serviço HTTP do JARVIS só atende em 127.0.0.1, não é exposto diretamente na internet.
- Esta aula foi testada no Windows com Ollama e conexão de leitura do WhatsApp. A configuração assistida com Codex e Claude depende das permissões e CLI de cada instalação; confirme os testes na máquina do aluno antes de considerar concluída.

## Para o agente de instalação

**Codex:** leia AGENTS.md. **Claude Code:** leia CLAUDE.md e AGENTS.md. Os arquivos determinam os passos e as restrições; quando houver dúvidas sobre ambiente, diagnostique com suas ferramentas antes de perguntar.

## Aula 2 opcional: Google Agenda pelo Codex

**Aula 2 disponível na tag `aula-2-v1.1.0`.** Requer o cérebro Codex e o plugin Google Calendar autorizado no Codex Desktop do aluno. Permite consultar compromissos, reuniões e horários livres, sem criar ou alterar eventos. Não utiliza Pipedream nem Google Cloud. Para atualizar uma instalação existente sem perder WhatsApp e ElevenLabs, siga **`AULA_02_GOOGLE_AGENDA_CODEX.md`**, que contém o prompt pronto para o Codex. A Aula 1 continua independente na tag `aula-1-v1.0.0`.

## Próximas aulas

Outras integrações MCP e automações poderão ser adicionadas em versões futuras. **Aula 1 permanece independente da Aula 2.**
