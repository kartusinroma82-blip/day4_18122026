const API = "/api/tasks";
const form = document.querySelector("#task-form");
const list = document.querySelector("#task-list");
const message = document.querySelector("#message");
async function request(url, options = {}) {
 const response = await fetch(url, options);
 if (!response.ok) {
 const error = await response.json();
 throw new Error(error.detail || "Ошибка запроса");
 }
 if (response.status === 204) return null;
 return response.json();
}
function renderTasks(tasks) {
 list.innerHTML = "";
 if (tasks.length === 0) {
 list.textContent = "Пока задач нет. Добавь первую!";
 return;
 }
 for (const task of tasks) {
 const card = document.createElement("article");
 card.className = "task-card" + (task.completed ? " done" : "");
 const title = document.createElement("h3");
 title.textContent = task.title;
 const desc = document.createElement("p");
 desc.textContent = task.description || "Без описания";
 const meta = document.createElement("p");
 meta.textContent = `Приоритет: ${task.priority} · ID: ${task.id}`;
 const actions = document.createElement("div");
 actions.className = "actions";
 const toggle = document.createElement("button");
 toggle.textContent = task.completed ? "Вернуть в работу" : "Выполнено";
 toggle.addEventListener("click", async () => {
 try {
 await request(`${API}/${task.id}`, {
 method: "PUT",
 headers: {"Content-Type": "application/json"},
 body: JSON.stringify({
 title: task.title, description: task.description,
 priority: task.priority, completed: !task.completed
 })
 });
 await loadTasks();
 } catch (error) { message.textContent = error.message; }
 });
 const remove = document.createElement("button");
 remove.className = "delete";
 remove.textContent = "Удалить";
 remove.addEventListener("click", async () => {
 try {
 await request(`${API}/${task.id}`, {method: "DELETE"});
 await loadTasks();
 } catch (error) { message.textContent = error.message; }
 });
 actions.append(toggle, remove);
 card.append(title, desc, meta, actions);
 list.append(card);
 }
}
async function loadTasks() {
 try {
 const tasks = await request(API);
 renderTasks(tasks);
 message.textContent = `Загружено задач: ${tasks.length}`;
 } catch (error) { message.textContent = error.message; }
}
form.addEventListener("submit", async (event) => {
 event.preventDefault();
 const data = {
 title: document.querySelector("#title").value.trim(),
 description: document.querySelector("#description").value.trim(),
 priority: document.querySelector("#priority").value
 };
 try {
    await request(API, {
 method: "POST",
 headers: {"Content-Type": "application/json"},
 body: JSON.stringify(data)
 });
 form.reset();
 await loadTasks();
 message.textContent = "Задача добавлена";
 } catch (error) { message.textContent = error.message; }
});
document.querySelector("#refresh").addEventListener("click", loadTasks);
loadTasks();