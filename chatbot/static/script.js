// Chats are kept in this browser only, so they are still here after a refresh.
const box = document.getElementById("chat-box");
const input = document.getElementById("user-input");
const send = document.getElementById("send");
const panel = document.getElementById("history-panel");

let chats = read();
let current = null;

function read() {
    try {
        const saved = JSON.parse(localStorage.getItem("chats"));
        return Array.isArray(saved) ? saved : [];
    } catch {
        return [];
    }
}

function save() {
    try {
        localStorage.setItem("chats", JSON.stringify(chats));
    } catch {
        // Storage is full or blocked: the chat still works, it is just not kept
    }
    showHistory();
}

function bubble(sender, text) {
    const message = document.createElement("div");
    message.className = `message ${sender}`;
    message.textContent = text;
    box.append(message);
    box.scrollTop = box.scrollHeight;
    return message;
}

function open(chat) {
    current = chat;
    box.replaceChildren();
    if (chat) chat.messages.forEach(m => bubble(m.sender, m.text));
    showHistory();
    input.focus();
}

function showHistory() {
    document.getElementById("history").replaceChildren(...chats.map(chat => {
        const item = document.createElement("button");
        item.className = "history-item" + (chat === current ? " open" : "");
        item.textContent = chat.name;
        item.title = "Double-click to rename";
        item.onclick = () => { if (!send.disabled && chat !== current) open(chat); };
        item.ondblclick = () => {
            const name = prompt("New name for this chat:", chat.name);
            if (name && name.trim()) {
                chat.name = name.trim();
                save();
            }
        };
        return item;
    }));
}

async function ask(text) {
    const chat = current;
    try {
        const reply = await fetch("/chat", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ message: text, state: chat.state }),
            signal: AbortSignal.timeout(15000),
        });
        const data = await reply.json();
        if (reply.ok) chat.state = data.state;
        return data.response || data.error;
    } catch {
        return "Sorry, the server did not answer. Is it running?";
    }
}

document.getElementById("chat-form").onsubmit = async event => {
    event.preventDefault();
    const text = input.value.trim();
    if (!text || send.disabled) return;
    if (!current) {
        current = { name: text.slice(0, 30), messages: [], state: {} };
        chats.unshift(current);
    }
    send.disabled = true;
    input.value = "";
    current.messages.push({ sender: "user", text });
    save(); // so the question is kept even if the page closes before the answer
    bubble("user", text);
    const waiting = bubble("bot", "…");
    const answer = await ask(text);
    waiting.textContent = answer;
    box.scrollTop = box.scrollHeight;
    current.messages.push({ sender: "bot", text: answer });
    save();
    send.disabled = false;
    input.focus();
};

document.getElementById("new-chat").onclick = () => { if (!send.disabled) open(null); };
document.getElementById("toggle-history").onclick = event => {
    panel.hidden = !panel.hidden;
    event.target.setAttribute("aria-expanded", String(!panel.hidden));
};

showHistory();
input.focus();
