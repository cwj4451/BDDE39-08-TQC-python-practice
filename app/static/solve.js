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
function renderStatement(text) {
  const container = document.querySelector("#statement");
  container.replaceChildren();
  const parts = text.split(/(?=^\s*[123]\.\s*(?:題目說明|設計說明|輸入輸出)[：:])/m);
  for (const part of parts) {
    const trimmed = part.trim();
    if (!trimmed) continue;
    const match = trimmed.match(/^[123]\.\s*(題目說明|設計說明|輸入輸出)[：:]\s*/);
    if (!match) {
      addText(container, "p", trimmed);
      continue;
    }
    const section = document.createElement("section");
    section.className = "statement-section";
    addText(section, "h3", match[1]);
    addText(section, "p", trimmed.slice(match[0].length));
    container.append(section);
  }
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
    renderStatement(problem.statement);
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
  stdin.value = problem?.sample_input || "";
  stdin.focus();
});
document.querySelector("#clear-input").addEventListener("click", () => {
  stdin.value = "";
  stdin.focus();
});
const statusLabels = {
  "OK": "執行成功",
  "Accepted": "通過",
  "Failed": "不符合",
  "Wrong Answer": "輸出不符",
  "Syntax Error": "語法錯誤",
  "Runtime Error": "執行錯誤",
  "Time Limit Exceeded": "執行逾時",
  "Output Limit Exceeded": "輸出超過限制"
};
function showResult(action, body) {
  result.replaceChildren();
  const heading = document.createElement("h3");
  heading.className = "result-heading";
  heading.textContent = statusLabels[body.status] || body.status;
  result.append(heading);
  if (action === "run") {
    if (body.stdout) {
      addText(result, "p", "程式輸出");
      addText(result, "pre", body.stdout);
    } else {
      addText(result, "p", "沒有標準輸出。");
    }
    if (body.stderr) {
      addText(result, "p", "Python 錯誤訊息");
      addText(result, "pre", body.stderr);
    }
    return;
  }
  const banner = document.createElement("div");
  const passed = body.status === "Accepted";
  banner.className = "result-banner " + (passed ? "is-pass" : "is-fail");
  addText(banner, "h3", passed ? "✓ 批改通過" : "✕ 批改失敗");
  if (!passed) {
    const reasons = [...new Set(body.cases.filter(c => c.status !== "Accepted")
      .map(c => statusLabels[c.status] || c.status))];
    addText(banner, "p", reasons.join("、") || "程式結果不符合要求");
  } else {
    addText(banner, "p", "程式符合目前的測試要求。");
  }
  result.replaceChildren(banner);
}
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
    showResult(action, body);
  } catch (e) { result.textContent = e.message; }
  finally { buttons.forEach(b => { b.disabled = false; }); }
}
buttons[0].addEventListener("click", () => execute("run"));
buttons[1].addEventListener("click", () => execute("judge"));
load();
