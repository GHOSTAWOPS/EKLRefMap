/* global fetch */

const $ = (id) => document.getElementById(id);

const KIND_LABEL = {
  r: "Reference",
  m: "Map",
  c: "Concept",
  t: "Task",
  misc: "Misc",
};

function parseHash() {
  const hash = (location.hash || "").replace(/^#/, "");
  const params = new URLSearchParams(hash);
  return {
    page: params.get("p") || "",
    q: params.get("q") || "",
  };
}

function setHash(next) {
  const params = new URLSearchParams();
  if (next.page) params.set("p", next.page);
  if (next.q) params.set("q", next.q);
  const s = params.toString();
  history.replaceState(null, "", s ? `#${s}` : "#");
}

function normalize(s) {
  return (s || "").toString().toLowerCase();
}

function groupByModule(pages) {
  const map = new Map();
  for (const page of pages) {
    if (!map.has(page.module)) map.set(page.module, []);
    map.get(page.module).push(page);
  }
  for (const [module, list] of map) {
    list.sort((a, b) => {
      const ka = `${a.kind}:${a.title}:${a.path}`.toLowerCase();
      const kb = `${b.kind}:${b.title}:${b.path}`.toLowerCase();
      return ka.localeCompare(kb);
    });
    map.set(module, list);
  }
  return [...map.entries()].sort((a, b) => a[0].localeCompare(b[0]));
}

function renderGroups({ navEl, pages, currentPage, onOpen }) {
  navEl.innerHTML = "";

  const grouped = groupByModule(pages);
  for (const [module, list] of grouped) {
    const details = document.createElement("details");
    details.className = "group";
    details.open = module !== "misc";

    const summary = document.createElement("summary");
    const left = document.createElement("div");
    left.className = "groupTitle";
    left.textContent = module;

    const right = document.createElement("div");
    right.className = "groupMeta";
    right.textContent = `${list.length} pages`;

    summary.append(left, right);
    details.append(summary);

    const items = document.createElement("div");
    items.className = "items";

    for (const page of list) {
      const btn = document.createElement("button");
      btn.className = "itemBtn";
      btn.type = "button";
      btn.dataset.path = page.path;
      btn.setAttribute("aria-current", page.path === currentPage ? "page" : "false");
      btn.addEventListener("click", () => onOpen(page.path));

      const title = document.createElement("div");
      title.className = "itemTitle";
      title.textContent = page.title;

      const sub = document.createElement("div");
      sub.className = "itemSub";
      const kind = document.createElement("span");
      kind.textContent = `(${KIND_LABEL[page.kind] || page.kind})`;
      const file = document.createElement("span");
      file.textContent = page.path;
      sub.append(kind, file);

      btn.append(title, sub);
      items.append(btn);
    }

    details.append(items);
    navEl.append(details);
  }
}

function filterPages(allPages, query) {
  const q = normalize(query).trim();
  if (!q) return allPages;
  return allPages.filter((p) => {
    const hay = normalize(`${p.title} ${p.path} ${p.module} ${p.kind} ${p.slug}`);
    return hay.includes(q);
  });
}

function pickDefaultPage(allPages) {
  const prefer = ["ekl-c-ov.html", "Sitemap.html"];
  for (const p of prefer) {
    if (allPages.some((x) => x.path === p)) return p;
  }
  return allPages[0]?.path || "";
}

async function loadManifest() {
  const res = await fetch("manifest.json", { cache: "no-store" });
  if (!res.ok) throw new Error(`manifest.json: ${res.status}`);
  return await res.json();
}

function setViewer(pagePath) {
  const viewer = $("viewer");
  viewer.src = pagePath;
  $("openNewTab").href = pagePath;
}

async function main() {
  const navEl = $("nav");
  const hintEl = $("hint");
  const qEl = $("q");
  const metaEl = $("meta");

  let allPages = [];
  try {
    allPages = await loadManifest();
    hintEl.style.display = "none";
  } catch (e) {
    metaEl.textContent = "加载 manifest.json 失败（通常是 file:// 打开导致的）。";
    throw e;
  }

  const hash = parseHash();
  qEl.value = hash.q || "";

  let currentPage = hash.page || localStorage.getItem("lastPage") || "";
  if (!currentPage || !allPages.some((p) => p.path === currentPage)) {
    currentPage = pickDefaultPage(allPages);
  }

  function refresh() {
    const query = qEl.value || "";
    const filtered = filterPages(allPages, query);
    metaEl.textContent = query
      ? `匹配 ${filtered.length} / ${allPages.length}`
      : `${allPages.length} pages`;

    if (query && filtered.length && !filtered.some((p) => p.path === currentPage)) {
      // keep current selection; viewer stays as-is
    }

    renderGroups({
      navEl,
      pages: filtered,
      currentPage,
      onOpen: (path) => {
        currentPage = path;
        setViewer(path);
        localStorage.setItem("lastPage", currentPage);
        setHash({ page: currentPage, q: qEl.value || "" });
        refresh();
      },
    });

    setHash({ page: currentPage, q: query });
  }

  qEl.addEventListener("input", () => refresh());

  setViewer(currentPage);
  refresh();
}

main().catch((e) => {
  // eslint-disable-next-line no-console
  console.error(e);
});

