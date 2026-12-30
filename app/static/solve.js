const workspace = document.querySelector("#workspace");
const id = workspace.dataset.id;
const code = document.querySelector("#code");
const stdin = document.querySelector("#stdin");
const result = document.querySelector("#result");
const buttons = [document.querySelector("#run"), document.querySelector("#judge")];
let problem;
function syncLines() {
  const count = Math.max(16, code.value.split("\n").length);
  document.querySelector("#line-numbers").textContent = Array.from({length: count}, (_, i) => i + 1).join("\n");
  document.querySelector("#line-numbers").scrollTop = code.scrollTop;
}
function tab(name) {
  document.querySelectorAll(".tab").forEach(t => t.classList.toggle("active", t.dataset.tab === name));
  document.querySelector("#input-pane").hidden = name !== "input";
  document.querySelector("#result-pane").hidden = name !== "result";
}
document.querySelectorAll(".tab").forEach(t => t.addEventListener("click", () => tab(t.dataset.tab)));
code.addEventListener("input", syncLines);
code.addEventListener("scroll", syncLines);
code.addEventListener("keydown", e => {
  if (e.key === "Tab") {
    e.preventDefault();
    code.setRangeText("    ", code.selectionStart, code.selectionEnd, "end");
    code.dispatchEvent(new Event("input", { bubbles: true }));
    syncLines();
  }
});
function addText(parent, tag, value) {
  const el = document.createElement(tag);
  el.textContent = value;
  parent.append(el);
  return el;
}
async function load() {
  const status = document.querySelector("#load-status");
  try {
    const response = await fetch("/api/problems/" + encodeURIComponent(id));
    if (!response.ok) throw new Error("無法載入題目");
    problem = await response.json();
    document.querySelector("#problem-title").textContent = problem.title;
    document.querySelector("#problem-number").textContent = "PROBLEM " + problem.number;
    document.querySelector("#problem-category").textContent = problem.category_name;
    document.querySelector("#crumb-category").textContent = problem.category_name;
    document.querySelector("#crumb-number").textContent = problem.number;
    document.querySelector("#statement").textContent = problem.statement;
    const samples = document.querySelector("#samples");
    if (problem.examples) {
      const block = document.createElement("section");
      block.className = "sample-block";
      addText(block, "h3", "原題範例");
      addText(block, "pre", problem.examples);
      samples.append(block);
    }
    code.value = problem.starter;
    try { code.value = sessionStorage.getItem("tqc-draft-" + id) ?? problem.starter; } catch (_) {}
    code.addEventListener("input", () => {
      try { sessionStorage.setItem("tqc-draft-" + id, code.value); } catch (_) {}
    });
    syncLines();
    document.querySelector("#work-grid").hidden = false;
    status.textContent = "";
  } catch (e) {
    status.textContent = e.message;
    document.querySelector("#problem-title").textContent = "載入失敗";
  }
}
document.querySelector("#sample").addEventListener("click", () => {
  stdin.value = problem.sample_input;
});
async function execute(action) {
  buttons.forEach(b => { b.disabled = true; });
  tab("result");
  result.textContent = "處理中…";
  try {
    const response = await fetch("/api/problems/" + encodeURIComponent(id) + "/" + action, {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({code: code.value, stdin: stdin.value})
    });
    const body = await response.json();
    if (!response.ok) throw new Error(body.error || "請求失敗");
    result.textContent = action === "run"
      ? body.status + "\n\n輸出\n" + body.stdout + (body.stderr ? "\n錯誤訊息\n" + body.stderr : "")
      : body.status + "\n" + body.cases.map((c, i) => "測試 " + (i + 1) + " · " + c.status).join("\n");
  } catch (e) { result.textContent = e.message; }
  finally { buttons.forEach(b => { b.disabled = false; }); }
}
buttons[0].addEventListener("click", () => execute("run"));
buttons[1].addEventListener("click", () => execute("judge"));
load();
