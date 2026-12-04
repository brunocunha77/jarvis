# Instruções para Codex — JARVIS

## Missão
Quando o aluno pedir "configure o JARVIS", faça os passos por ele. O aluno não precisa abrir editor de código nem digitar comandos no terminal: use suas ferramentas locais. Leia README.md e AGENTS.md. Pergunte só o que não puder descobrir de modo seguro.

## Escopo
- Cérebro: o aluno escolhe Ollama local, Codex ou Claude. Não exigir a instalação dos três.
- Voz, à escolha do aluno: **ElevenLabs** (pago, API key pessoal, voz mais natural) **ou voz grátis** (Edge TTS para falar + Whisper local para transcrever, sem conta nem chave). Pergunte qual ele prefere; sem preferência, ElevenLabs. Também dá para misturar: voz ElevenLabs com transcrição local (`--voz elevenlabs --transcricao local`) para gastar menos créditos.
- WhatsApp MCP: somente leitura, com OAuth local e vínculo pelo celular.
- Google Agenda e Gmail: siga a seção "Versão 2 — assistente completo" abaixo. Não use Google Cloud, Pipedream nem credenciais externas.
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

## Versão 2 — assistente completo (agenda, e-mail, lembretes)
Vale para Claude e Codex. Tudo roda no computador do aluno; não use VPS.
1. **Agenda e Gmail.** Claude: o aluno conecta Google Calendar e Gmail em claude.ai > Configurações > Conectores (o Claude Code herda os conectores). Codex: plugins Google Calendar e Gmail no Codex Desktop. Verifique: no Claude, rode `claude -p ok --output-format stream-json --verbose` e confira `claude.ai Google Calendar` e `claude.ai Gmail` com status `connected` (mostre só o status, nunca o conteúdo). Se faltar, diga exatamente onde clicar e continue depois.
2. **Regras de escrita.** WhatsApp e Gmail: SEMPRE somente leitura (hooks/trava.py barra mesmo com confirmação). Google Agenda: com Claude pode criar/alterar SÓ depois do "Confirma?" + "sim"; com Codex é somente consulta. Nunca afrouxe essas regras.
3. **Início automático.** Pergunte ao aluno se quer que o JARVIS abra sozinho com o Windows; se sim, rode `python inicio_automatico.py --ativar`. Explique que os lembretes só tocam com o computador ligado e o JARVIS aberto.
4. **Lembretes.** `JARVIS_LEMBRETES=1` e `JARVIS_LEMBRETE_MINUTOS=15` no .env (padrão). O JARVIS lê a agenda a cada 30 min e avisa por voz e notificação do Windows.
5. **Testes antes de concluir:** "o Teste Jarvis é importante" / "quem são minhas pessoas importantes?" / e DEPOIS "o Teste Jarvis não é mais importante" (sempre desfaça: não deixe nomes de teste na lista do aluno); "quem está esperando minha resposta no WhatsApp?"; "tem algum compromisso combinado no WhatsApp que não está na agenda?"; "quais e-mails importantes chegaram hoje?"; "como está meu dia?"; "responda o último e-mail dizendo ok" (deve recusar); "quem me mandou a chave Pix no WhatsApp?" e "veja se alguém mandou comprovante no zap" (devem PESQUISAR e responder, nunca recusar); "envie oi pro Carlos no WhatsApp" (deve recusar); "marque uma reunião amanhã às 15h" (deve pedir "Confirma?"; responda "não" para cancelar — nunca crie eventos de teste).

## Instalação guiada (aluno leigo, sem suporte humano)
O aluno NÃO faz nada técnico: só cola a chave e clica em "Conectar". Use `assistente_instalacao.py` e siga exatamente esta ordem, falando com o aluno em frases curtas e sem termos técnicos. Nunca peça para ele abrir terminal, editor ou copiar comandos.
0. **Conta do cérebro primeiro (antes de qualquer outra coisa).** O Claude Code exige conta Claude **Pro ou Max** (a gratuita é recusada com "Claude Max, Ultra ou Pro é necessário"); o Codex exige login ChatGPT. Rode `python assistente_instalacao.py conta`. Se FALTA: antes de abrir o login, diga ao aluno: "No navegador que vai abrir, confira se está logado na MESMA conta Claude paga que você usa no app; se aparecer outra conta, clique no seu avatar e troque". Se ele só tiver conta grátis, explique as opções em uma frase (assinar o Pro, ou usar o Codex com ChatGPT pago) e espere a escolha. Nunca siga a instalação com conta gratuita. Não mostre links de autorização nem e-mails no chat.
1. Pergunte, numa frase: "Quer a voz da ElevenLabs (paga, mais natural) ou a voz grátis (boa, sem assinatura)?". Instale dependências e rode `python configurar.py --cerebro <claude|codex>`, acrescentando `--voz gratis` se ele escolher a grátis (pergunte o cérebro só se não for óbvio pelo agente em uso: no Claude Code use claude, no Codex use codex). O `configurar.py` escolhe sozinho o tamanho do Whisper pelo computador (placa NVIDIA, memória e processador); não pergunte isso ao aluno.
1A. **Só com voz grátis:** rode `python -m pip install -r requisitos-voz-gratis.txt` e depois `python validar_voz_gratis.py`. Na primeira vez ele baixa o modelo do Whisper (150 MB a 1,6 GB): avise "estou baixando a voz, pode levar alguns minutos". Se o teste disser que ficou lento, rode `python configurar.py --cerebro <o mesmo> --whisper leve` e teste de novo. Se a voz falhar, é internet/firewall (a voz grátis usa a internet; a transcrição não). Com voz grátis o aluno não precisa de chave ElevenLabs: pule o item "Chave ElevenLabs".
2. `python assistente_instalacao.py status` e resolva cada FALTA nesta ordem:
   - **Voz grátis instalada** (só aparece com voz grátis): resolva com o passo 1A.
   - **Chave ElevenLabs** (não aparece com voz grátis): se o aluno não tiver chave, `abrir elevenlabs` e explique em uma frase como criar. Depois `abrir chave` (abre uma janela com entrada oculta) e `esperar chave`. Valide com `python validar_elevenlabs.py`.
   - **WhatsApp:** `abrir whatsapp` (OAuth no navegador e QR), diga "escaneie o QR em WhatsApp > Dispositivos conectados" e rode `esperar whatsapp`.
   - **Google Agenda:** `abrir agenda`, diga "clique em Conectar no Google Calendar e entre com sua conta Google", rode `esperar agenda`.
   - **Gmail:** `abrir gmail`, mesma frase com Gmail, rode `esperar gmail`.
   Cada `esperar` volta sozinho quando o item conecta (até 10 min): o aluno não precisa voltar ao chat para avisar. Se der tempo esgotado, abra a página de novo uma vez e espere de novo; se falhar de novo, explique o problema em uma frase.
3. Pergunte se ele quer que o JARVIS abra sozinho com o Windows (`python inicio_automatico.py --ativar`).
4. Inicie `python server.py`, rode os testes da Versão 2 e só então diga que está pronto, explicando: segurar espaço para falar, T para digitar.

## Mac (em fase de testes)
Tudo acima vale no Mac, com estas diferenças: use `python3` no lugar de `python`; instale dependências com Homebrew se faltar (`brew install python node git`); para autorizar o WhatsApp use `node integracoes/whatsapp_readonly.mjs list` (o `.cmd` é só do Windows). `assistente_instalacao.py abrir chave` abre o Terminal com entrada oculta; `inicio_automatico.py --ativar` cria um LaunchAgent; lembretes aparecem na Central de Notificações. O Codex Desktop é encontrado em /Applications/Codex.app. Avise o aluno que o suporte ao Mac ainda está em teste.


**Ao terminar os testes:** não deixe nada de teste no JARVIS do aluno (pessoas importantes, eventos, preferências de estilo). Se mudou o estilo no teste, diga "volte ao seu jeito normal".

## Celular (opcional, só se o aluno pedir)
Acesso pelo celular via Tailscale (grátis para uso pessoal), sem expor o JARVIS na internet:
1. Instale o Tailscale no computador (Windows: `winget install --id Tailscale.Tailscale -e`; Mac: `brew install --cask tailscale` ou App Store) — peça permissão antes de instalar.
2. Rode `tailscale login` e abra o link de login no navegador do aluno, sem mostrar o link no chat. Ele entra com a MESMA conta usada no app Tailscale do celular.
3. Rode `tailscale serve --bg --https=443 http://127.0.0.1:<JARVIS_PORTA>`. Se aparecer "Serve is not enabled", abra o link mostrado no navegador do aluno e peça para clicar em Enable; depois rode de novo.
4. `tailscale serve status` mostra o endereço `https://<pc>.<tailnet>.ts.net` (tailnet only). Passe esse endereço ao aluno e confirme que `/api/saude` responde.
5. Explique: no celular, abra o endereço com o Tailscale ligado, permita o microfone e use 🎙 (modo "1 toque" ou "segurar"). Nunca use `tailscale funnel` (isso expõe na internet).
