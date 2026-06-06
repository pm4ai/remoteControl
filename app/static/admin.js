const rows = document.querySelector("#historyRows");
const filter = document.querySelector("#statusFilter");

filter.addEventListener("change", loadHistory);
loadHistory();

async function loadHistory() {
  const query = filter.value ? `?status=${encodeURIComponent(filter.value)}` : "";
  const response = await fetch(`/api/history${query}`);
  const commands = await response.json();
  rows.replaceChildren(...commands.map(renderRow));
}

function renderRow(command) {
  const row = document.createElement("tr");
  row.append(
    cell(formatTime(command.created_at)),
    cell(command.raw_command),
    cell(command.status),
    cell(command.selected_skill || "-"),
    cell(formatDuration(command)),
    cell(command.error || "")
  );
  return row;
}

function cell(text) {
  const td = document.createElement("td");
  td.textContent = text;
  return td;
}

function formatTime(value) {
  return value ? new Date(value * 1000).toLocaleString() : "-";
}

function formatDuration(command) {
  if (!command.started_at || !command.finished_at) return "-";
  return `${Math.round((command.finished_at - command.started_at) * 1000)}ms`;
}
