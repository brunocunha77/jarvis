// Mantém uma conexão MCP aberta para evitar OAuth/handshake em cada pergunta.
// Somente chamadas de leitura, com lista de permissão aplicada antes da rede.
import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import { fileURLToPath } from "url";
import path from "path";
import readline from "readline";

const here=path.dirname(fileURLToPath(import.meta.url));
const allowed=new Set(["get_session_status","get_recent_chats","get_unanswered_chats",
  "read_chat_history","search_messages","search_contacts"]);
const transport=new StdioClientTransport({command:process.execPath,
  args:[path.join(here,"node_modules","mcp-remote","dist","proxy.js"),"https://server.wa-mcp.com/mcp"]});
const client=new Client({name:"jarvis-whatsapp-persistent-readonly",version:"0.2.0"});
let state="connecting";
let problem="";
const ready=client.connect(transport).then(()=>{state="ready";}).catch(e=>{
  state="error";problem=String(e.message||e).slice(0,250);
});
const rl=readline.createInterface({input:process.stdin,crlfDelay:Infinity});
for await (const line of rl) {
  let req;
  try {req=JSON.parse(line);}catch{console.log(JSON.stringify({ok:false,error:"Invalid JSON"}));continue;}
  if (!allowed.has(req.name)) {console.log(JSON.stringify({ok:false,error:"Ferramenta bloqueada: somente leitura"}));continue;}
  await ready;
  if (state!=="ready") {console.log(JSON.stringify({ok:false,error:problem||"MCP indisponível"}));continue;}
  try {
    const result=await client.callTool({name:req.name,arguments:req.args||{}});
    console.log(JSON.stringify({ok:!result.isError,result}));
  } catch(e) {console.log(JSON.stringify({ok:false,error:String(e.message||e).slice(0,250)}));}
}
await client.close().catch(()=>{});
