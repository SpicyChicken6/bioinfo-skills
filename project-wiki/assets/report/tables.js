// Each embedded table remains readable offline, including when scripting is off.
(() => {
  const number = /^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?$/;
  const value = cell => cell.dataset.value ?? cell.textContent;

  function button(label, action) {
    const element = document.createElement("button");
    element.type = "button";
    element.textContent = label;
    element.addEventListener("click", action);
    return element;
  }

  function download(rows) {
    const quote = cell => {
      const raw = value(cell);
      // Guard spreadsheet formula prefixes, preserving actual signed numbers.
      const text = /^\s*[=+@-]/.test(raw) && !number.test(raw) ? "'" + raw : raw;
      return '"' + text.replaceAll('"', '""') + '"';
    };
    const csv = rows.map(row => Array.from(row.cells, quote).join(",")).join("\r\n");
    const file = new Blob([csv], {type: "text/csv;charset=utf-8"});
    const link = document.createElement("a");
    link.href = URL.createObjectURL(file);
    link.download = "results.csv";
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }

  function enhance(container) {
    const table = container.querySelector("table");
    if (!table?.tHead?.rows.length || !table.tBodies[0]?.rows.length) return;
    const body = table.tBodies[0];
    const rows = Array.from(body.rows);
    const heading = table.tHead.rows[0];
    const caption = container.closest("figure")?.querySelector("figcaption");
    const label = caption?.textContent.trim() || table.closest(".wiki-table-scroll")?.getAttribute("aria-label");
    if (label) table.setAttribute("aria-label", label);
    const pageSize = 10;
    let page = 0;
    let matches = rows;
    const tools = document.createElement("div");
    tools.className = "wiki-table-tools";
    const search = document.createElement("input");
    search.type = "search";
    search.name = "filter";
    search.autocomplete = "off";
    const topic = container.dataset.search;
    search.placeholder = topic ? `Search ${topic}…` : "Search rows…";
    search.setAttribute("aria-label", topic ? `Search ${topic}` : "Filter table rows");
    search.addEventListener("input", () => {
      page = 0;
      refresh();
    });
    tools.append(search);
    const save = button("Download CSV", () => download([heading, ...matches]));
    save.title = "Download filtered rows across all pages at original precision";
    if (container.dataset.download === "true") tools.append(save);
    container.prepend(tools);

    const pager = document.createElement("div");
    pager.className = "wiki-table-pages";
    const count = document.createElement("span");
    count.setAttribute("role", "status");
    const previous = button("Previous", () => { page--; refresh(); });
    const next = button("Next", () => { page++; refresh(); });
    pager.append(count);
    if (rows.length > pageSize) pager.append(previous, next);
    container.append(pager);

    function refresh() {
      const query = search.value.trim().toLowerCase();
      matches = rows.filter(row => !query || Array.from(row.cells).some(cell =>
        cell.textContent.toLowerCase().includes(query)));
      const start = page * pageSize;
      const visible = new Set(matches.slice(start, start + pageSize));
      for (const row of rows) row.hidden = !visible.has(row);
      count.textContent = matches.length
        ? `${start + 1}–${start + visible.size} of ${matches.length}`
        : "No matching rows. Try another search.";
      previous.disabled = !page;
      next.disabled = start + pageSize >= matches.length;
      save.disabled = !matches.length;
    }

    for (const th of heading.cells) {
      if (rows.some(row => row.cells[th.cellIndex].classList.contains("numeric"))) {
        th.classList.add("numeric");
      }
      th.replaceChildren(button(th.textContent, () => {
        const direction = th.getAttribute("aria-sort") === "ascending" ? -1 : 1;
        for (const cell of heading.cells) cell.removeAttribute("aria-sort");
        th.setAttribute("aria-sort", direction === 1 ? "ascending" : "descending");
        rows.sort((a, b) => {
          const x = a.cells[th.cellIndex];
          const y = b.cells[th.cellIndex];
          if (x.dataset.rank !== undefined || y.dataset.rank !== undefined) {
            if (x.dataset.rank === undefined) return 1;
            if (y.dataset.rank === undefined) return -1;
            return direction * (x.dataset.rank - y.dataset.rank);
          }
          const missing = cell => /^(na|nan|n\/a|null)?$/i.test(value(cell).trim());
          return missing(x) - missing(y) || direction * value(x).localeCompare(
            value(y), undefined, {numeric: true, sensitivity: "base"});
        });
        body.append(...rows);
        page = 0;
        refresh();
      }));
    }
    refresh();
  }

  const start = () => document.querySelectorAll(".wiki-table").forEach(enhance);
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
