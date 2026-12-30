const category = document.querySelector("#category");
const search = document.querySelector("#search");
const grid = document.querySelector("#problems");
const params = new URLSearchParams(location.search);
category.value = params.get("category") || "";
let problems = [];
function render() {
  const query = search.value.trim().toLowerCase();
  const shown = problems.filter(p => (!category.value || String(p.category) === category.value) &&
    (p.number + " " + p.id + " " + p.title).toLowerCase().includes(query));
  document.querySelector("#count").textContent = shown.length + " 題";
  document.querySelector("#library-title").textContent = category.value
    ? category.options[category.selectedIndex].textContent : "全部題目";
  grid.replaceChildren();
  document.querySelector("#message").textContent = shown.length ? "" : "沒有符合條件的題目。";
  for (const p of shown) {
    const link = document.createElement("a");
    link.className = "problem-card";
    link.href = "/problems/" + encodeURIComponent(p.id);
    const meta = document.createElement("span");
    meta.className = "card-meta";
    meta.textContent = "PROBLEM " + p.number + " · " + p.category_name;
    const title = document.createElement("strong");
    title.textContent = p.title;
    const arrow = document.createElement("span");
    arrow.className = "card-arrow";
    arrow.textContent = "開啟題目 →";
    link.append(meta, title, arrow);
    grid.append(link);
  }
}
category.addEventListener("change", () => {
  const url = new URL(location.href);
  if (category.value) url.searchParams.set("category", category.value);
  else url.searchParams.delete("category");
  history.replaceState(null, "", url);
  render();
});
search.addEventListener("input", render);
window.problemIndex.then(data => { problems = data; render(); }).catch(e => {
  document.querySelector("#count").textContent = "載入失敗";
  document.querySelector("#message").textContent = e.message;
});
