# JARVIS — conteúdo da área de membros (Hotmart)

Módulo único: **Instale seu JARVIS**. Cada seção abaixo é uma lição de texto (copie e cole).

---

## Lição 1 — Antes de começar (5 minutos)

Para o JARVIS funcionar, você precisa de **um** destes cérebros:

- **Claude Code** com conta **Claude Pro ou Max** (a conta grátis não funciona). Baixe em https://claude.com/download e faça login.
- **ou Codex** com **ChatGPT pago** (Plus ou superior). Baixe o app Codex (Microsoft Store no Windows, site da OpenAI no Mac) e faça login.

E também:

- Uma conta na **ElevenLabs** (https://elevenlabs.io) com créditos — é a voz do JARVIS. **Não quer assinar?** Na instalação, escolha a **voz grátis** (um pouco menos natural, sem custo).
- Seu **celular com WhatsApp** por perto (para escanear um QR Code).
- Computador **Windows** ou **Mac** ligado à internet (no Mac, o JARVIS ainda está em fase de testes).

✅ Marque tudo acima antes de ir para a próxima lição.

---

## Lição 2 — Instale com 1 prompt

1. Abra o **Claude Code** (ou o **Codex**). Atenção: não é o chat comum do site claude.ai.
2. Copie o texto abaixo, cole no chat e envie:

> Instale meu JARVIS do repositório https://github.com/brunocunha77/jarvis . Leia README.md, AGENTS.md e CLAUDE.md e siga a seção "Instalação guiada" do AGENTS.md. Primeiro confira se minha conta do Claude Code (Pro ou Max) ou do Codex está logada e é paga; se não for, me explique antes de continuar. Eu não sei programar: faça tudo por mim, instale o que faltar, e só me peça para colar minha chave ElevenLabs ou clicar em "Conectar" quando for necessário, abrindo a página certa para mim. Conecte WhatsApp (somente leitura), Google Agenda e Gmail. Não mostre chaves, códigos nem mensagens privadas. No final, abra o JARVIS no navegador e me diga como usar.

3. Se ele pedir permissão para executar algo no computador, clique em **Permitir**.

---

## Lição 3 — O que vai acontecer (você só clica)

Durante a instalação o JARVIS vai abrir sozinho, nesta ordem:

1. **Login do Claude/Codex** (se precisar): confira se o navegador está na **mesma conta paga** que você usa no app. Se aparecer outra conta, clique no seu avatar e troque.
2. **Chave da ElevenLabs:** abre uma janela (no Mac, abre o Terminal). Cole sua chave e aperte Enter (ela fica escondida — é normal não aparecer nada). Não cole a chave no chat.
3. **WhatsApp:** abre um QR Code no navegador. No celular: WhatsApp → Dispositivos conectados → Conectar dispositivo → escaneie.
4. **Google Agenda e Gmail:** abre a página de Conectores. Clique em **Conectar** e entre com sua conta Google. Ele continua sozinho.
5. Pergunta se o JARVIS deve **abrir junto com o Windows** — recomendamos "sim".

No final ele abre o JARVIS no navegador. Clique uma vez na página e permita o microfone.

---

## Lição 4 — Como usar

- **Segure ESPAÇO** para falar e solte para ele responder. **T** para digitar. **H** mostra o histórico.

Experimente:

- "Como está meu dia?"
- "Quem está esperando minha resposta no WhatsApp?"
- "Quem me mandou a chave Pix no WhatsApp?" / "Veja se alguém mandou comprovante no zap."
- "Tem algum compromisso combinado no WhatsApp que não está na agenda?"
- "Quais são meus compromissos de amanhã?" / "Marque uma reunião amanhã às 15h com o Carlos." (ele pergunta "Confirma?")
- "Quais e-mails importantes chegaram hoje?"
- "O Carlos é importante." / "Quem são minhas pessoas importantes?"
- "Seja mais direto." / "Fale de forma mais gentil." / "Volte ao normal."

Ele te avisa por voz e com notificação **15 minutos antes** de cada compromisso (com o computador ligado e o JARVIS aberto).

**Segurança:** o JARVIS **lê** o WhatsApp e o Gmail, mas **nunca envia, responde nem apaga** nada. Na agenda, só marca depois do seu "sim".

---

## Lição 5 — Atualizar e resolver problemas

**Atualizar para a versão mais nova** (cole no mesmo chat do Claude Code/Codex):

> Atualize meu JARVIS com a versão mais recente do repositório https://github.com/brunocunha77/jarvis (git pull na pasta do JARVIS, sem apagar meu .env nem a pasta .estado). Depois rode `python assistente_instalacao.py status`, conecte o que estiver faltando abrindo a página certa para mim, reinicie o servidor e rode os testes da seção "Versão 2" do AGENTS.md.

**Problemas comuns:**

- *"Claude Max, Ultra ou Pro é necessário"* → o navegador está numa conta grátis. Troque para a conta paga e peça no chat: "refaça o login do Claude Code".
- *Ele não fala* → clique uma vez na página do JARVIS (o navegador bloqueia som até o primeiro clique) e confira os créditos da ElevenLabs.
- *WhatsApp parou* → peça no chat: "reconecte o WhatsApp do JARVIS e abra o QR Code".
- *Contatos aparecem "sem nome"* → normal logo após conectar; os nomes aparecem conforme o WhatsApp sincroniza.
- *Fechei o JARVIS* → peça no chat: "abra o JARVIS", ou reinicie o computador se ativou o início automático.
- *Uso Mac* → se algo não funcionar, peça no chat: "siga a seção Mac do AGENTS.md e corrija". O Mac ainda está em fase de testes.

---

## Lição 6 — Use no celular (opcional)

O JARVIS continua rodando no seu computador. O celular vira a tela dele, **com voz**, em qualquer lugar (Wi-Fi ou 4G). Usamos o **Tailscale**, que é grátis para uso pessoal e cria uma rede privada só entre os seus aparelhos. Ninguém mais consegue abrir.

1. No celular, instale o app **Tailscale** (App Store ou Play Store) e entre com uma conta (Google, Microsoft ou Apple).
2. No chat do Claude Code ou do Codex, cole:

> Configure o acesso do meu JARVIS pelo celular com Tailscale, seguindo a seção "Celular" do AGENTS.md. Abra as páginas de login para mim e não mostre links nem códigos no chat.

3. Quando abrir a página de login no computador, entre com a **mesma conta** do celular. Se aparecer um botão **Enable**, clique nele.
4. Ele te passa um endereço `https://...ts.net`. Abra no celular (com o Tailscale ligado) e toque em **Compartilhar → Adicionar à Tela de Início** para virar um ícone.

**Como falar pelo celular:**

- **🎙** para falar, **⌨** para digitar.
- O botão da direita troca o modo: **"1 toque"** (toque, fale e ele para sozinho quando você terminar) ou **"segurar"** (pressione enquanto fala).
- Na primeira vez, toque em **Permitir** para o microfone.

**Para funcionar:** o computador precisa estar ligado com o JARVIS aberto, e o Tailscale ligado no celular.
