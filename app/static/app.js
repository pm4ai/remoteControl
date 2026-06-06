const commandInput = document.querySelector("#command");
const submitButton = document.querySelector("#submit");
const chatLog = document.querySelector("#chatLog");
const taskId = document.querySelector("#taskId");
const taskViews = new Map();

const stageText = {
  accepted: "任务已接收",
  launching: "正在打开应用",
  searching: "正在搜索内容",
  playing: "正在播放",
  verifying: "正在确认结果",
  succeeded: "任务完成",
  failed: "执行失败",
};

document.querySelectorAll("[data-command]").forEach((button) => {
  button.addEventListener("click", () => {
    commandInput.value = button.dataset.command;
    resizeComposer();
    commandInput.focus();
  });
});

submitButton.addEventListener("click", submitTask);
commandInput.addEventListener("input", resizeComposer);
commandInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    submitTask();
  }
});

loadHealth();

async function loadHealth() {
  const openclawStatus = document.querySelector("#openclawStatus");
  const qqliveStatus = document.querySelector("#qqliveStatus");
  const meetingStatus = document.querySelector("#meetingStatus");
  try {
    const response = await fetch("/api/health");
    const health = await response.json();
    setStatus(openclawStatus, health.openclaw.available, health.openclaw.message || "unknown");
    setStatus(qqliveStatus, health.qqlive.available, health.qqlive.path || "未找到");
    setStatus(meetingStatus, health.tencent_meeting.available, health.tencent_meeting.path || "未找到");
  } catch (error) {
    setStatus(openclawStatus, false, "检查失败");
    setStatus(qqliveStatus, false, "检查失败");
    setStatus(meetingStatus, false, "检查失败");
  }
}

function setStatus(element, ok, text) {
  const item = element.closest(".health-item");
  item.classList.toggle("unavailable", !ok);
  element.className = ok ? "good" : "bad";
  element.textContent = ok ? "已连接" : "不可用";
  element.title = text;
}

async function submitTask() {
  const command = commandInput.value.trim();
  if (!command) {
    addAssistantNotice("输入为空", "请输入一条指令。");
    return;
  }

  addUserMessage(command);
  commandInput.value = "";
  resizeComposer();
  submitButton.disabled = true;
  taskId.textContent = "提交中";

  try {
    const response = await fetch("/api/tasks", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ command }),
    });
    const body = await response.json();
    if (!response.ok) {
      addAssistantNotice("无法执行", body.detail || "指令不支持。", "error");
      taskId.textContent = "未开始";
      return;
    }
    taskId.textContent = body.id;
    const taskView = addTaskReply(command);
    taskViews.set(body.id, taskView);
    updateTaskReply(taskView, "accepted", "任务已接收，等待本机执行。");
    connectTask(body.id, taskView);
  } catch (error) {
    addAssistantNotice("提交失败", String(error), "error");
  } finally {
    submitButton.disabled = false;
  }
}

function connectTask(id, taskView) {
  const scheme = location.protocol === "https:" ? "wss" : "ws";
  const socket = new WebSocket(`${scheme}://${location.host}/ws/tasks/${id}`);
  socket.addEventListener("message", (event) => {
    const payload = JSON.parse(event.data);
    if (payload.events) {
      showResult(payload, taskView);
      return;
    }
    updateTaskReply(taskView, payload.stage, payload.message);
  });
  socket.addEventListener("close", () => {
    fetch(`/api/tasks/${id}`)
      .then((response) => response.json())
      .then((task) => showResult(task, taskView))
      .catch(() => {});
  });
}

function addUserMessage(message) {
  const item = document.createElement("article");
  item.className = "message user-message";

  const bubble = document.createElement("div");
  bubble.className = "user-bubble";
  bubble.textContent = message;

  const avatar = document.createElement("div");
  avatar.className = "avatar user-avatar";
  avatar.setAttribute("aria-hidden", "true");

  item.append(bubble, avatar);
  chatLog.append(item);
  scrollChatToBottom();
}

function addTaskReply(command) {
  const item = buildAssistantShell();
  const card = document.createElement("div");
  card.className = "assistant-card task-reply-card";

  const icon = document.createElement("div");
  icon.className = "task-icon generic-icon";
  icon.setAttribute("aria-hidden", "true");

  const copy = document.createElement("div");
  copy.className = "assistant-copy task-reply-copy";
  const title = document.createElement("strong");
  title.textContent = "正在执行";
  const detail = document.createElement("p");
  detail.textContent = command;

  const steps = document.createElement("ol");
  steps.className = "task-steps";

  const state = document.createElement("div");
  state.className = "event-state spinner";
  state.setAttribute("aria-hidden", "true");

  copy.append(title, detail, steps);
  card.append(icon, copy, state);
  item.querySelector(".message-stack").append(card);
  chatLog.append(item);
  scrollChatToBottom();

  return { card, icon, title, detail, steps, state, lastStage: null, completed: false };
}

function updateTaskReply(view, stage, message) {
  if (!view || view.completed) return;
  const normalizedStage = stage || "accepted";
  view.lastStage = normalizedStage;
  view.icon.className = `task-icon ${iconClassForStage(normalizedStage)}`;
  view.title.textContent = stageText[normalizedStage] || normalizedStage;

  if (message) {
    view.detail.textContent = message;
    const step = document.createElement("li");
    step.textContent = message;
    view.steps.append(step);
  }

  view.state.className = stateClassForStage(normalizedStage);
  view.state.textContent = "";
  if (view.state.classList.contains("checkmark")) view.state.textContent = "✓";
  if (view.state.classList.contains("error-mark")) view.state.textContent = "!";

  scrollChatToBottom();
}

function addAssistantNotice(titleText, detailText, tone = "info") {
  const item = buildAssistantShell();
  const card = document.createElement("div");
  card.className = "assistant-card";

  const icon = document.createElement("div");
  icon.className = "task-icon generic-icon";
  icon.setAttribute("aria-hidden", "true");

  const copy = document.createElement("div");
  copy.className = "assistant-copy";
  const title = document.createElement("strong");
  title.textContent = titleText;
  const detail = document.createElement("p");
  detail.textContent = detailText;
  copy.append(title, detail);

  const state = document.createElement("div");
  state.className = tone === "error" ? "error-mark" : "checkmark";
  state.textContent = tone === "error" ? "!" : "✓";

  card.append(icon, copy, state);
  item.querySelector(".message-stack").append(card);
  chatLog.append(item);
  scrollChatToBottom();
}

function showResult(task, taskView) {
  if (!task || !task.status) return;
  if (task.status === "succeeded") {
    completeTaskReply(taskView, task);
    return;
  }
  if (task.status === "failed") {
    failTaskReply(taskView, task.error || "任务未能完成。");
  }
}

function completeTaskReply(view, task) {
  if (!view || view.completed) return;
  view.completed = true;
  view.icon.className = `task-icon ${isVideoTask(task) ? "play-icon" : "generic-icon"}`;
  view.title.textContent = resultTitle(task);
  view.detail.textContent = resultDetail(task);
  view.state.className = "event-state checkmark";
  view.state.textContent = "✓";

  const result = document.createElement("div");
  result.className = "inline-result";

  const meta = document.createElement("div");
  meta.className = "result-meta";
  meta.textContent = isVideoTask(task) ? "已为你全屏播放" : "任务已在 Mac 上执行";
  const action = document.createElement("span");
  action.className = "open-app-button";
  action.textContent = isVideoTask(task) ? "在腾讯视频中打开" : "查看执行结果";

  result.append(meta, action);
  view.steps.append(result);
  scrollChatToBottom();
}

function failTaskReply(view, error) {
  if (!view || view.completed) {
    addAssistantNotice("执行失败", error, "error");
    return;
  }
  view.completed = true;
  view.icon.className = "task-icon generic-icon";
  view.title.textContent = "执行失败";
  view.detail.textContent = error;
  view.state.className = "event-state error-mark";
  view.state.textContent = "!";
  scrollChatToBottom();
}

function buildAssistantShell() {
  const item = document.createElement("article");
  item.className = "message assistant-message";

  const avatar = document.createElement("div");
  avatar.className = "avatar bot-avatar";
  avatar.setAttribute("aria-hidden", "true");
  const face = document.createElement("span");
  avatar.append(face);

  const stack = document.createElement("div");
  stack.className = "message-stack";
  const sender = document.createElement("div");
  sender.className = "sender";
  sender.textContent = "Mac 助手";
  stack.append(sender);

  item.append(avatar, stack);
  return item;
}

function iconClassForStage(stage) {
  if (stage === "launching") return "play-icon";
  if (stage === "searching") return "search-icon";
  if (stage === "playing") return "fullscreen-icon";
  if (stage === "accepted" || stage === "verifying") return "generic-icon";
  if (stage === "failed") return "generic-icon";
  return "meeting-icon";
}

function stateClassForStage(stage) {
  if (stage === "failed") return "event-state error-mark";
  if (stage === "searching" || stage === "succeeded") return "event-state checkmark";
  return "event-state spinner";
}

function resultTitle(task) {
  if (isVideoTask(task)) return "已开始播放";
  if (isMeetingCreateTask(task)) return "会议已创建";
  if (isMeetingJoinTask(task)) return "已加入会议";
  return "任务完成";
}

function resultDetail(task) {
  if (task.intent && task.intent.movie_query) return `${task.intent.movie_query} · 全屏播放`;
  if (task.result && task.result.message) return task.result.message;
  if (task.raw_command) return task.raw_command;
  return "执行完成。";
}

function isVideoTask(task) {
  return (
    (task.intent && task.intent.type === "video_search_play") ||
    task.selected_skill === "qqlive-play-movie"
  );
}

function isMeetingCreateTask(task) {
  return (
    (task.intent && task.intent.type === "meeting_create") ||
    task.selected_skill === "tencent-meeting-create"
  );
}

function isMeetingJoinTask(task) {
  return (
    (task.intent && task.intent.type === "meeting_join") ||
    task.selected_skill === "tencent-meeting-join"
  );
}

function scrollChatToBottom() {
  const scroller = document.querySelector(".chat-area");
  requestAnimationFrame(() => {
    scroller.scrollTop = scroller.scrollHeight;
  });
}

function resizeComposer() {
  commandInput.style.height = "auto";
  commandInput.style.height = `${Math.min(commandInput.scrollHeight, 84)}px`;
}
