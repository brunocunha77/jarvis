// Fluxo de pareamento manual. Não possui funções de envio de mensagens.
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import path from "path";
import { fileURLToPath } from "url";
const dir = path.dirname(fileURLToPath(import.meta.url));
const transport = new StdioClientTransport({
 command: process.execPath,
 args: [path.join(dir,"node_modules","mcp-remote","dist","proxy.js"),"https://server.wa-mcp.com/mcp"]
});
const client = new Client({name:"jarvis-whatsapp-pairing",version:"0.1.0"});
try {
 await client.connect(transport);
 const res = await client.callTool({name:"get_pairing_qr",arguments:{}});
 const text = (res.content || []).filter(x=>x.type==="text").map(x=>x.text).join("\n");
 // Não gravar tokens ou QR no disco.
 console.log(text || JSON.stringify({error:"Nenhuma instrução de pareamento retornada"}));
} catch(e) {
 console.error("Erro no pareamento:", String(e.message||e).slice(0,220));
} finally { await client.close().catch(()=>{}); }
