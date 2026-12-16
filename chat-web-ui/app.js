let config = {};
const history = [];
const loaded = [];

async function buildMessages(text) {
  return [
    { role: "system", content: config.system_prompt },
    { role: "user", content: text },
  ];
}

// async function buildMessages(text) {
//   return [
//     { role: "system", content: config.system_prompt },
//     ...history,
//     { role: "user", content: text },
//   ];
// }

// async function buildMessages(text) {
//   const skill = await fetch("RULE.md", { cache: "no-store" }).then((r) =>
//     r.text(),
//   );
//   const rule = await fetch("qwerty.txt", { cache: "no-store" }).then((r) =>
//     r.text(),
//   );
//   return [
//     {
//       role: "system",
//       content:
//         config.system_prompt +
//         "\n\n Today is " +
//         new Date().toDateString() +
//         rule +
//         skill +
//         loaded.join("\n\n"),
//     },
//     ...history,
//     { role: "user", content: text },
//   ];
// }

async function askModel(messages) {
  const res = await fetch(
    `http://${config.host}:${config.port}/v1/chat/completions`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ messages }),
    },
  );
  const data = await res.json();
  return data.choices[0].message.content;
}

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
  if (text.startsWith("/load ")) {
    const file = text.slice(6).trim();
    const res = await fetch(file, { cache: "no-store" });
    show("user", text);
    if (!res.ok) {
      show("assistant", "File not found: " + file);
      return;
    }
    loaded.push(await res.text());
    show("assistant", "Loaded: " + file);
    return;
  }
  show("user", text);
  const bubble = show("assistant", "…");

  const messages = await buildMessages(text);
  console.log("request messages:", messages);

  try {
    const reply = await askModel(messages);
    bubble.textContent = reply;
    history.push({ role: "user", content: text });
    history.push({ role: "assistant", content: reply });
  } catch (e) {
    bubble.textContent = "Error: " + e.message;
  }
}

async function init() {
  config = await fetch("config.json", { cache: "no-store" }).then((r) =>
    r.json(),
  );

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
}

init();
