// Assistente de pareamento WhatsApp: mostra o QR no navegador, nunca no terminal.
// O token temporário contido no link não é registrado em stdout ou em arquivo.
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import { spawn } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const dir = path.dirname(fileURLToPath(import.meta.url));
const remoteProxy = path.join(dir, "node_modules", "mcp-remote", "dist", "proxy.js");
const transport = new StdioClientTransport({
  command: process.execPath,
  args: [remoteProxy, "https://server.wa-mcp.com/mcp"],
  stderr: "ignore"
});
const client = new Client({name:"jarvis-whatsapp-pairing", version:"0.2.0"});

function textoDaResposta(resultado) {
  return (resultado.content || []).filter(c => c.type === "text")
    .map(c => c.text || "").join("\n");
}
function urlQr(texto) {
  const m = texto.match(/https:\/\/server\.wa-mcp\.com\/qr\/[^\s<>"'\])}]+/i);
  return m ? m[0] : null;
}
function abrirNoNavegador(url) {
  if (process.platform === "win32") {
    const p = spawn("rundll32.exe", ["url.dll,FileProtocolHandler", url],
      {detached:true, stdio:"ignore", windowsHide:true});
    p.unref();
  } else if (process.platform === "darwin") {
    const p=spawn("open", [url], {detached:true, stdio:"ignore"}); p.unref();
  } else {
    const p=spawn("xdg-open", [url], {detached:true, stdio:"ignore"}); p.unref();
  }
}
try {
  await client.connect(transport);
  const resultado = await client.callTool({name:"get_pairing_qr", arguments:{}});
  if (resultado.isError) throw new Error("Servidor não forneceu um QR válido.");
  const url = urlQr(textoDaResposta(resultado));
  if (!url) throw new Error("Não foi possível localizar o QR. Verifique o servidor MCP.");
  abrirNoNavegador(url);
  console.log("Uma página de conexão do WhatsApp foi aberta no navegador.");
  console.log("No celular: WhatsApp > Dispositivos conectados > Conectar dispositivo.");
  console.log("Escaneie o QR mostrado no navegador. O QR se atualiza automaticamente.");
  console.log("Depois, volte ao Codex ou Claude e diga: Já conectei meu WhatsApp.");
} catch(e) {
  console.error("Não consegui abrir o QR automaticamente: "+String(e.message||e).slice(0,150));
  process.exitCode=1;
} finally {
  await client.close().catch(()=>{});
}
