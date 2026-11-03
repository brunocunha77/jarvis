@echo off
cd /d "%~dp0"
echo Autorize o JARVIS na janela do navegador que sera aberta.
echo A conta conectada ao ChatGPT nao e automaticamente compartilhada com o JARVIS.
echo Nenhuma mensagem sera enviada.
node whatsapp_readonly.mjs list
echo.
echo Finalizada a verificacao. Pressione uma tecla para fechar.
pause >nul
