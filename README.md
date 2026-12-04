# JARVIS — Assistente pessoal com IA, voz, WhatsApp, Agenda e Gmail

Seu próprio JARVIS no computador: você fala, ele responde em voz alta. Ele lê o WhatsApp, consulta e marca compromissos no Google Agenda, separa os e-mails importantes do Gmail e te lembra dos compromissos antes da hora.

**Você NÃO precisa saber programar.** O Claude Code ou o Codex instalam tudo por você. Você só cola sua chave da ElevenLabs (ou escolhe a voz grátis) e clica em "Conectar" quando ele abrir a página certa.

## O que ele faz (versão 2)

- **Voz:** segure **espaço** para falar; **T** para digitar; **H** mostra o histórico. Voz e transcrição pela ElevenLabs ou, de graça, pela voz Edge + Whisper no seu computador (veja "Voz grátis").
- **Celular (opcional):** use pela tela do celular, com voz, de qualquer lugar (veja "Usar no celular").
- **WhatsApp (somente leitura):** conversas recentes, quem está esperando sua resposta, histórico de um contato. Nunca envia, apaga nem marca como lida.
- **Compromissos esquecidos:** "Tem algum compromisso combinado no WhatsApp que não está na agenda?" — ele acha datas e horários combinados nas conversas e propõe criar o evento.
- **Google Agenda:** compromissos, reuniões e horários livres. Com o Claude ele também **marca e altera**, sempre perguntando "Confirma?" antes. Com o Codex é só consulta.
- **Gmail (somente leitura):** "Quais e-mails importantes chegaram hoje?" — separa pessoas, clientes, cobranças e prazos das promoções.
- **Pessoas importantes:** "O Carlos é importante." Elas aparecem primeiro no WhatsApp e nos e-mails.
- **Resumo do dia:** "Como está meu dia?" — agenda, e-mails e WhatsApp numa resposta só.
- **Lembretes:** avisa por voz e notificação do Windows 15 minutos antes de cada compromisso (com o computador ligado e o JARVIS aberto). Pode abrir sozinho quando o Windows liga.
- **Personalidade:** "seja mais direto", "fale de forma mais gentil", "volte ao normal". Fica salvo.
- **Privacidade:** números de telefone não são falados, a não ser que você peça.

## Instalação (recomendada)

**Antes:** tenha o **Claude Code com conta Claude Pro ou Max** (a conta grátis não funciona) **ou** o **Codex com ChatGPT pago**, instalado e logado (só um deles) e uma conta na **ElevenLabs** com créditos **ou** use a **voz grátis** (sem assinatura).

**Cole no chat do Claude Code ou do Codex:**

> Instale meu JARVIS do repositório https://github.com/brunocunha77/jarvis . Leia README.md, AGENTS.md e CLAUDE.md e siga a seção "Instalação guiada" do AGENTS.md. Primeiro confira se minha conta do Claude Code (Pro ou Max) ou do Codex está logada e é paga; se não for, me explique antes de continuar. Eu não sei programar: faça tudo por mim, instale o que faltar, e só me peça para colar minha chave ElevenLabs ou clicar em "Conectar" quando for necessário, abrindo a página certa para mim. Conecte WhatsApp (somente leitura), Google Agenda e Gmail. Não mostre chaves, códigos nem mensagens privadas. No final, abra o JARVIS no navegador e me diga como usar.

O agente vai, nesta ordem:
1. Instalar Python, Node e as dependências que faltarem.
2. Perguntar qual voz você quer. Com ElevenLabs, abrir uma janela para você colar a **chave** (fica oculta; não cole a chave no chat). Com a voz grátis, só instalar e testar.
3. Abrir o **QR Code do WhatsApp** no navegador: escaneie em WhatsApp > Dispositivos conectados.
4. Abrir a página para conectar o **Google Agenda** e o **Gmail** (Conectores do claude.ai, ou Plugins do Codex). Você clica em Conectar e ele continua sozinho.
5. Perguntar se o JARVIS deve abrir junto com o Windows.
6. Testar tudo e abrir o JARVIS no navegador.

**Não é necessário instalar Claude e Codex ao mesmo tempo.** Com o app Codex Desktop, o JARVIS acha o Codex sozinho.

**Sistemas:** Windows (testado) e Mac (em fase de testes).

## Voz grátis (opcional, sem ElevenLabs)

Para quem não quer assinar a ElevenLabs, ou tem um computador mais forte:

- **Fala:** vozes da Microsoft Edge em português (Antonio, Francisca e Thalita). Grátis e sem conta, mas precisa de internet.
- **Transcrição:** Whisper rodando no seu próprio computador. Grátis, funciona sem internet, e o tamanho do modelo é escolhido pela força do PC: `base` (PC simples), `small` (16 GB de memória e 8 núcleos) ou `large-v3-turbo` (placa de vídeo NVIDIA).

Basta pedir ao agente: *"Quero usar a voz grátis no meu JARVIS."* Ele roda:

    python configurar.py --cerebro claude --voz gratis
    python -m pip install -r requisitos-voz-gratis.txt
    python validar_voz_gratis.py

Na primeira vez ele baixa o modelo do Whisper (150 MB a 1,6 GB). Para voltar à ElevenLabs: `python configurar.py --cerebro claude --voz elevenlabs`. Também dá para misturar (voz ElevenLabs e transcrição no PC, gastando menos créditos): `--voz elevenlabs --transcricao local`. A voz ElevenLabs continua mais natural; a grátis é a alternativa sem custo.

## Usar no celular (opcional)

O JARVIS continua rodando no seu computador; o celular vira só a tela, com voz, de qualquer lugar (Wi-Fi ou 4G). Usamos o **Tailscale** (grátis para uso pessoal), que cria uma rede privada só entre os seus aparelhos — ninguém mais acessa.

1. Instale o app **Tailscale** no celular (App Store ou Play Store) e entre com uma conta (Google, Microsoft ou Apple).
2. No chat do Claude Code ou Codex, peça: *"Configure o acesso do meu JARVIS pelo celular com Tailscale, seguindo a seção 'Celular' do AGENTS.md."* Ele instala no computador e abre o login — entre com a **mesma conta** do celular.
3. Ele te passa um endereço `https://...ts.net`. Abra no celular e toque em **Compartilhar → Adicionar à Tela de Início** para virar um ícone.

No celular, a tela tem três botões: **⌨** digitar, **🎙** falar e o modo do microfone — **"1 toque"** (toca, fala e ele para sozinho quando você termina) ou **"segurar"** (pressiona enquanto fala). Na primeira vez, permita o microfone.

Para funcionar, o computador precisa estar ligado com o JARVIS aberto e o Tailscale ativo no celular.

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
- Diga: "Tem algum compromisso combinado no WhatsApp que não está na agenda?"
- Diga: "Quais são meus compromissos de hoje?" ou "Marque uma reunião amanhã às 15h com o Carlos." (ele pergunta "Confirma?")
- Diga: "Quais e-mails importantes chegaram hoje?"
- Diga: "Como está meu dia?"
- Diga: "O Carlos é importante." / "Quem são minhas pessoas importantes?"

O JARVIS somente **consulta** o WhatsApp: não envia, não marca como lidas e não exclui mensagens. Ele pode responder **em voz alta para você**, não responder ao remetente no WhatsApp. O uso por voz depende da disponibilidade da ElevenLabs (ou do serviço de voz da Microsoft, na voz grátis).

## Privacidade e segurança

- **Nunca publique o arquivo .env nem copie tokens para GitHub.** .env, persona.md, .estado/, cache do OAuth e node_modules/ são ignorados pelo Git.
- Cada aluno usa sua própria conta WhatsApp e chave ElevenLabs. Não distribuímos sessões, números ou chaves do instrutor.
- A sessão OAuth fica no dispositivo local; se for solicitada uma autorização de terceiros, confira o domínio e as permissões.
- Os dados de conversas não entram no Git. Evite filmar a tela com números, QR ou mensagens privadas visíveis.
- O serviço HTTP do JARVIS só atende em 127.0.0.1, não é exposto diretamente na internet.
- Testado no Windows com Claude e Codex (Mac em fase de testes). A configuração assistida depende das permissões e do CLI de cada instalação; confirme os testes na máquina do aluno antes de considerar concluída.

## Para o agente de instalação

**Codex:** leia AGENTS.md. **Claude Code:** leia CLAUDE.md e AGENTS.md. Os arquivos determinam os passos e as restrições; quando houver dúvidas sobre ambiente, diagnostique com suas ferramentas antes de perguntar.

## Versões

- **`main` (versão 2):** tudo acima — WhatsApp, Google Agenda, Gmail, lembretes e instalação guiada, com Claude ou Codex.
- **`aula-2-v1.1.0`:** Aula 2, Google Agenda só pelo Codex (veja `AULA_02_GOOGLE_AGENDA_CODEX.md`).
- **`aula-1-v1.0.0`:** Aula 1, só voz e WhatsApp.
