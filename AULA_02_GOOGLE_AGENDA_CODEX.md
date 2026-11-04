# Aula 2 — Google Agenda no JARVIS, via plugin do Codex

Nesta aula, o aluno **atualiza** o JARVIS da Aula 1. Não é necessário reinstalar, reconectar WhatsApp ou gerar outra chave ElevenLabs.

## Requisitos

- Ter o JARVIS da Aula 1 instalado e funcionando no Windows.
- Ter o aplicativo Codex Desktop instalado e autenticado.
- No **Codex Desktop**, conectar o plugin **Google Calendar** à conta Google do próprio aluno e permitir a leitura da agenda.
- Usar `JARVIS_CEREBRO=codex` na Aula 2. A integração via plugin nativo não funciona com Ollama ou Claude nesta versão.

## Prompt para o aluno copiar no Codex

> Quero atualizar meu JARVIS da Aula 1 para a **Aula 2 — Google Agenda** usando o repositório oficial https://github.com/brunocunha77/jarvis e a versão `aula-2-v1.1.0`. Trabalhe na pasta do JARVIS que já tenho instalado. Se não encontrar o projeto, pergunte onde ele está em vez de reinstalar sem necessidade. Leia README.md, AGENTS.md e AULA_02_GOOGLE_AGENDA_CODEX.md. Faça backup local dos arquivos que precisar alterar e atualize somente o código versionado, preservando rigorosamente meu `.env`, a chave ElevenLabs, `persona.md`, `.estado/`, tokens OAuth, preferências, sessões do WhatsApp e outros arquivos pessoais. Não execute `git reset --hard`, `git clean -fd` nem sobrescreva arquivos privados. Verifique se o plugin Google Calendar está instalado e autorizado no aplicativo Codex Desktop para minha conta. Configure `JARVIS_CEREBRO=codex` sem duplicar variáveis. Não configure Pipedream ou projeto Google Cloud. Inicie o JARVIS e teste as consultas, sem mostrar dados privados: (1) compromissos de hoje, (2) reuniões de amanhã, (3) horários livres na sexta-feira entre 8h e 18h. **Google Agenda somente leitura:** não crie, altere, aceite, responda nem exclua eventos. Confirme também que ElevenLabs e WhatsApp da Aula 1 continuam funcionando e abra a interface local no navegador. Explique somente o que exigir minha autorização.

## Três perguntas de teste

1. "Jarvis, quais são meus compromissos de hoje?"
2. "Jarvis, tenho alguma reunião amanhã?"
3. "Jarvis, quais horários estão livres na sexta-feira, das 8h às 18h?"

Para iniciar a conversa pela interface, segure **Espaço**, fale e solte; ou pressione **T** para digitar. O aluno deve autorizar o microfone no navegador quando solicitado.

## Segurança e privacidade

- O JARVIS descobre a conexão via `app/installed` e invoca o plugin Google Calendar do próprio Codex usando a referência oficial da aplicação. Nenhuma credencial OAuth é copiada para o repositório.
- Cinco ferramentas de escrita ficam desabilitadas **no subprocesso Codex iniciado pelo JARVIS**: `create_event`, `update_event`, `delete_event`, `respond_event`, `set_event_label_silently`.
- O JARVIS também bloqueia comandos explícitos de alteração da agenda antes de chegar ao Codex.
- Consultas da agenda não registram textos de eventos no log local; respostas recentes de perguntas idênticas podem permanecer em memória RAM por até 60 segundos.
- O acesso à agenda e a disponibilidade do plugin dependem da conta, permissões e versão do Codex do aluno. Não presuma acesso quando o plugin não aparecer.

## Versões

- Aula 1: `aula-1-v1.0.0` — segue estável, sem Google Agenda.
- Aula 2: `aula-2-v1.1.0` — adiciona Google Agenda via Codex, rota rápida e otimizações da voz.
- A primeira aula deve usar sua tag específica; a segunda aula deve atualizar para sua tag específica. Evite depender de futuras mudanças na branch `main`.
