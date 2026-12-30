const sidebarToggle = document.querySelector("#sidebar-toggle");
const layout = document.querySelector(".layout");
function setSidebarCollapsed(collapsed) {
  layout.classList.toggle("sidebar-collapsed", collapsed);
  sidebarToggle.setAttribute("aria-expanded", String(!collapsed));
  sidebarToggle.textContent = collapsed ? "›" : "‹";
  const label = collapsed ? "展開題目清單" : "收起題目清單";
  sidebarToggle.setAttribute("aria-label", label);
  sidebarToggle.title = label;
  try { localStorage.setItem("tqc-sidebar-collapsed", String(collapsed)); } catch (_) {}
}
try {
  if (localStorage.getItem("tqc-sidebar-collapsed") === "true") setSidebarCollapsed(true);
} catch (_) {}
sidebarToggle.addEventListener("click", () => {
  setSidebarCollapsed(!layout.classList.contains("sidebar-collapsed"));
});

const workspaceId = document.querySelector("#workspace")?.dataset.id || "";
const selectedCategory = new URLSearchParams(location.search).get("category");
const groups = [...document.querySelectorAll(".category-group")];
groups.forEach(group => {
  if (group.dataset.category === selectedCategory || group.dataset.category === workspaceId.split("-")[0]) {
    group.open = true;
    group.querySelector("summary").classList.add("active");
  }
});

window.problemIndex = fetch("/api/problems").then(response => {
  if (!response.ok) throw new Error("題庫載入失敗");
  return response.json();
});

window.problemIndex.then(problems => {
  for (const group of groups) {
    const list = group.querySelector(".category-problems");
    list.replaceChildren();
    const members = problems.filter(p => String(p.category) === group.dataset.category);
    for (const problem of members) {
      const link = document.createElement("a");
      link.className = "problem-link";
      link.href = "/problems/" + encodeURIComponent(problem.id);
      const number = document.createElement("span");
      number.className = "problem-link-number";
      number.textContent = problem.number;
      const title = document.createElement("span");
      title.textContent = problem.title;
      link.append(number, title);
      if (problem.id === workspaceId) {
        link.classList.add("current");
        link.setAttribute("aria-current", "page");
      }
      list.append(link);
    }
    if (!members.length) list.textContent = "此類別暫無題目";
  }

  const index = problems.findIndex(p => p.id === workspaceId);
  if (index >= 0) {
    for (const direction of ["prev", "next"]) {
      const neighbor = problems[index + (direction === "prev" ? -1 : 1)];
      document.querySelectorAll('[data-adjacent="' + direction + '"]').forEach(link => {
        if (!neighbor) return;
        link.href = "/problems/" + encodeURIComponent(neighbor.id);
        link.removeAttribute("aria-disabled");
        link.title = neighbor.number + " " + neighbor.title;
        link.setAttribute("aria-label", (direction === "prev" ? "上一題 " : "下一題 ") + link.title);
      });
    }
    const sidebar = document.querySelector(".sidebar");
    const current = sidebar.querySelector(".problem-link.current");
    if (current) {
      const bounds = sidebar.getBoundingClientRect();
      const item = current.getBoundingClientRect();
      if (item.bottom > bounds.bottom || item.top < bounds.top) {
        sidebar.scrollTop += item.top - bounds.top - sidebar.clientHeight / 2;
      }
    }
  }
}).catch(() => {
  groups.forEach(group => { group.querySelector(".category-problems").textContent = "題庫載入失敗，請重新整理。"; });
});
