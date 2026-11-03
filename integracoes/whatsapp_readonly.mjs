import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StdioClientTransport } from "@modelcontextprotocol/sdk/client/stdio.js";
import { fileURLToPath } from "url";
import path from "path";

const here = path.dirname(fileURLToPath(import.meta.url));
const endpoint = "https://server.wa-mcp.com/mcp";
const allowed = new Set([
  "get_session_status", "get_recent_chats", "get_unanswered_chats",
  "read_chat_history", "search_messages", "search_contacts"
]);
const action = process.argv[2] || "list";
const requested = process.argv[3] || "";
let args = {};
try { args = JSON.parse(process.argv[4] || "{}"); } catch {
  console.log(JSON.stringify({ok:false,error:"Argumentos inválidos"})); process.exit(2);
}
if (action === "call" && !allowed.has(requested)) {
  console.log(JSON.stringify({ok:false,error:"Ferramenta bloqueada: somente leitura"})); process.exit(2);
}
if (!["list","call"].includes(action)) {
  console.log(JSON.stringify({ok:false,error:"Ação não permitida"})); process.exit(2);
}
const transport = new StdioClientTransport({
  command: process.execPath,
  args: [path.join(here,"node_modules","mcp-remote","dist","proxy.js"),endpoint]
});
const client = new Client({name:"jarvis-whatsapp-readonly",version:"0.1.0"});
try {
  await client.connect(transport);
  if (action === "list") {
    const result = await client.listTools();
    const tools = result.tools.filter(t => allowed.has(t.name))
      .map(t => ({name:t.name,description:t.description,inputSchema:t.inputSchema}));
    console.log(JSON.stringify({ok:true,tools}));
  } else {
    const result = await client.callTool({name:requested,arguments:args});
    console.log(JSON.stringify({ok:!result.isError,result}));
  }
} catch (e) {
  console.log(JSON.stringify({ok:false,error:String(e.message || e).slice(0,400)}));
  process.exitCode=1;
} finally {
  await client.close().catch(()=>{});
}
