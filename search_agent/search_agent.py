import json
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

LLM_URL = "http://10.100.102.5:8888/v1/chat/completions"
PORT = 8000
SYSTEM_PROMPT = (
    "You are a helpful assistant."
    #  "You can create files with create_file and read them with read_file. "
    # "Use these tools when the user asks to save, write or read a file."
)

FILES_DIR = Path("files")

# def create_file(path, content):
#     file = FILES_DIR / path
#     file.parent.mkdir(parents=True, exist_ok=True)
#     file.write_text(content, encoding="utf-8")
#     return f"File created: {file}"
#
#
# def read_file(path):
#     file = FILES_DIR / path
#     if not file.exists():
#         return f"File not found: {file}"
#     return file.read_text(encoding="utf-8")

# TOOLS_BY_NAME = {"create_file": create_file, "read_file": read_file}
# TOOLS = [
#     {
#         "type": "function",
#         "function": {
#             "name": "create_file",
#             "description": "Create or overwrite a text file in the files directory",
#             "parameters": {
#                 "type": "object",
#                 "properties": {
#                     "path": {"type": "string"},
#                     "content": {"type": "string"},
#                 },
#                 "required": ["path", "content"],
#             },
#         },
#     },
#     {
#         "type": "function",
#         "function": {
#             "name": "read_file",
#             "description": "Read a text file from the files directory",
#             "parameters": {
#                 "type": "object",
#                 "properties": {"path": {"type": "string"}},
#                 "required": ["path"],
#             },
#         },
#     },
# ]
TOOLS = []
TOOLS_BY_NAME = {}

def ask_model(messages):
    body = json.dumps({"messages": messages, "tools": TOOLS}).encode()
    req = urllib.request.Request(LLM_URL, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.load(r)["choices"][0]["message"]


def run(messages):
    calls = []
    while True:
        msg = ask_model(messages)
        messages.append(msg)
        if not msg.get("tool_calls"):
            return msg["content"], calls
        for call in msg["tool_calls"]:
            name = call["function"]["name"]
            args = json.loads(call["function"]["arguments"] or "{}")
            print(f"[{name}] {args}")
            calls.append(f"{name}: {args.get('path', '')}")
            result = TOOLS_BY_NAME[name](**args)
            messages.append(
                {"role": "tool", "tool_call_id": call["id"], "content": result}
            )


PAGE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>File Agent</title>
<style>
* { box-sizing: border-box; }
body { margin: 0; height: 100vh; display: flex; flex-direction: column; font-family: system-ui, sans-serif; background: #212121; color: #ececec; }
#messages { flex: 1; overflow-y: auto; padding: 24px 0; }
.row { max-width: 768px; margin: 0 auto 20px; padding: 0 16px; display: flex; }
.row.user { justify-content: flex-end; }
.row.tool { font-size: 13px; color: #8ab4f8; }
.bubble { white-space: pre-wrap; line-height: 1.6; }
.user .bubble { background: #303030; padding: 10px 16px; border-radius: 18px; max-width: 70%; }
#composer { width: 100%; max-width: 768px; margin: 0 auto 24px; padding: 0 16px; display: flex; gap: 8px; }
#input { flex: 1; resize: none; background: #303030; color: #ececec; border: none; border-radius: 24px; padding: 14px 18px; }
#input { font: inherit; outline: none; }
#composer button { width: 44px; height: 44px; border-radius: 50%; border: none; background: #ececec; font-size: 18px; cursor: pointer; }
</style>
</head>
<body>
<div id="messages"></div>
<form id="composer">
  <textarea id="input" rows="1" placeholder="Message"></textarea>
  <button type="submit">↑</button>
</form>
<script>
function show(role, text) {
  const row = document.createElement("div");
  row.className = "row " + role;
  const bubble = document.createElement("div");
  bubble.className = "bubble";
  bubble.textContent = text;
  row.append(bubble);
  document.getElementById("messages").append(row);
  row.scrollIntoView();
  return bubble;
}

async function send(text) {
  show("user", text);
  const bubble = show("assistant", "…");
  try {
    const res = await fetch("/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
    const data = await res.json();
    bubble.parentElement.remove();
    for (const c of data.calls) show("tool", "🛠 " + c);
    show("assistant", data.reply);
  } catch (e) {
    bubble.textContent = "Error: " + e.message;
  }
}

const input = document.getElementById("input");
document.getElementById("composer").onsubmit = (e) => {
  e.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  send(text);
};
input.onkeydown = (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    document.getElementById("composer").requestSubmit();
  }
};
</script>
</body>
</html>
"""

messages = []

class Handler(BaseHTTPRequestHandler):
    def send(self, body, content_type):
        self.send_response(200)
        self.send_header("Content-Type", content_type + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        messages.clear()
        messages.append({"role": "system", "content": SYSTEM_PROMPT})
        self.send(PAGE, "text/html")

    def do_POST(self):
        text = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["text"]
        messages.append({"role": "user", "content": text})
        try:
            reply, calls = run(messages)
        except Exception as e:
            reply, calls = f"Error: {e}", []
        self.send(
            json.dumps({"reply": reply, "calls": calls}, ensure_ascii=False),
            "application/json",
        )


if __name__ == "__main__":
    print(f"http://localhost:{PORT}")
    HTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
