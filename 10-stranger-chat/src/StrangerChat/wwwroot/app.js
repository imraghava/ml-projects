// Stranger Chat in the browser: talks to the server's ChatHub over SignalR (WebSockets).
"use strict";

const $ = (id) => document.getElementById(id);
const connection = new signalR.HubConnectionBuilder()
  .withUrl("/chat")
  .withAutomaticReconnect()
  .build();

let chatting = false;
let typingTimer = null;
let lastTypingSent = 0;

// ---------- helpers ----------
function addBubble(kind, text) {
  const li = document.createElement("li");
  li.className = `msg ${kind}`;
  li.textContent = text;                      // textContent, never innerHTML: messages can't inject HTML
  return append(li);
}

function addSystem(text, note = false) {
  const li = document.createElement("li");
  li.className = note ? "system note" : "system";
  li.textContent = text;
  return append(li);
}

function addBlocked(text, reason, risk) {
  const li = document.createElement("li");
  li.className = "msg blocked";
  const original = document.createElement("span");
  original.className = "original";
  original.textContent = text;
  const why = document.createElement("span");
  why.className = "why";
  why.textContent = `🚫 Not sent: ${reason}`;
  li.append(original, why);
  if (risk > 0) {
    const score = document.createElement("span");
    score.className = "score";
    score.textContent = `Safety model: ${Math.round(risk * 100)}% likely harmful. Only you can see this.`;
    li.append(score);
  }
  return append(li);
}

function append(li) {
  const list = $("messages");
  list.append(li);
  list.scrollTop = list.scrollHeight;
  return li;
}

function setChatting(on) {
  chatting = on;
  $("text").disabled = !on;
  $("send").disabled = !on;
  $("report").disabled = !on;
  $("status").classList.toggle("live", on);
  if (on) $("text").focus();
}

function setOnline(n) {
  const label = n === 1 ? "1 person online" : `${n} people online`;
  $("online-welcome").textContent = label;
  $("online-chat").textContent = label;
}

// ---------- messages from the server ----------
connection.on("OnlineCount", setOnline);

connection.on("Waiting", () => {
  setChatting(false);
  $("status").textContent = "Looking for someone…";
  addSystem("Looking for someone to chat with…");
});

connection.on("Matched", () => {
  $("messages").replaceChildren();
  $("status").textContent = "Chatting with a stranger";
  addSystem("You're now chatting with a random stranger. Say hi! 👋");
  $("next").textContent = "Next stranger";
  setChatting(true);
});

connection.on("ReceiveMessage", (text) => {
  $("typing").hidden = true;
  addBubble("stranger", text);
});

connection.on("MessageSent", (text, hidden) => {
  addBubble("me", text);
  if (hidden) addSystem("🔒 Links, emails and phone numbers are hidden to keep you safe.", true);
});

connection.on("MessageBlocked", (text, reason, risk) => addBlocked(text, reason, risk));

connection.on("StrangerTyping", () => {
  $("typing").hidden = false;
  clearTimeout(typingTimer);
  typingTimer = setTimeout(() => ($("typing").hidden = true), 2500);
});

connection.on("StrangerLeft", () => {
  setChatting(false);
  $("typing").hidden = true;
  $("status").textContent = "The stranger left";
  addSystem("The stranger has left the chat.");
  $("next").textContent = "New chat";
});

connection.on("Notice", (text) => addSystem(text, true));

// ---------- what the user does ----------
$("adult").addEventListener("change", (e) => ($("start").disabled = !e.target.checked));

$("start").addEventListener("click", async () => {
  $("welcome").hidden = true;
  $("chat").hidden = false;
  await connection.invoke("FindStranger");
});

$("composer").addEventListener("submit", async (e) => {
  e.preventDefault();
  const text = $("text").value.trim();
  if (!text || !chatting) return;
  $("text").value = "";
  await connection.invoke("SendMessage", text);
});

$("text").addEventListener("input", () => {
  const now = Date.now();
  if (chatting && now - lastTypingSent > 1500) {
    lastTypingSent = now;
    connection.invoke("Typing").catch(() => {});
  }
});

$("next").addEventListener("click", async () => {
  $("messages").replaceChildren();
  $("typing").hidden = true;
  setChatting(false);
  await connection.invoke("FindStranger");
});

$("report").addEventListener("click", async () => {
  setChatting(false);
  $("status").textContent = "Chat ended";
  $("next").textContent = "New chat";
  await connection.invoke("Report");
});

// ---------- connection ----------
connection.onreconnecting(() => ($("status").textContent = "Reconnecting…"));
connection.onreconnected(() => {
  setChatting(false);
  $("status").textContent = "Reconnected";
  addSystem("Connection was lost, so that chat ended. Tap New chat to meet someone.");
  $("next").textContent = "New chat";
});

connection.start().catch((err) => {
  $("online-welcome").textContent = "Can't reach the server. Is it running?";
  console.error(err);
});
