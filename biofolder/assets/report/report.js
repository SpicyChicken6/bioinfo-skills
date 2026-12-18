// Use the rendered captions, including Quarto's own numbering and subfigure labels.
(() => {
  function buildIndex() {
    const index = document.getElementById("evidence-index");
    if (!index) return;
    const links = [];
    for (const item of document.querySelectorAll('main [id^="fig-"], main [id^="tbl-"]')) {
      const caption = item.querySelector(":scope > figure > figcaption, :scope > figcaption, caption");
      if (!caption || caption.id === item.id) continue;
      const link = document.createElement("a");
      link.href = "#" + item.id;
      const img = item.querySelector("img");
      if (img) {
        const preview = document.createElement("img");
        preview.alt = "";
        preview.loading = "lazy";
        preview.width = 104;
        preview.height = 64;
        preview.src = img.src;
        link.append(preview);
      }
      const text = document.createElement("span");
      text.textContent = caption.textContent.trim();
      link.append(text);
      links.push(link);
    }
    if (links.length) index.replaceChildren(...links);
  }

  // Draw only the connectors in SVG. Labels and links retain native text sizing,
  // keyboard navigation and the document's own reading order.
  function connect(map, points, draw) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("aria-hidden", "true");
    svg.classList.add("diagram-lines");
    map.append(svg);
    const observer = new ResizeObserver(() => {
      const box = map.getBoundingClientRect();
      if (!box.width || !box.height) return;
      const rect = el => {
        const r = el.getBoundingClientRect();
        return {x: r.left - box.left, y: r.top - box.top, w: r.width, h: r.height};
      };
      const paths = draw(rect, box).map(d => {
        const path = document.createElementNS(svg.namespaceURI, "path");
        path.setAttribute("d", d);
        return path;
      });
      svg.replaceChildren(...paths);
    });
    for (const el of [map, ...points]) observer.observe(el);
  }

  function curve(x, y, endX, endY) {
    const mid = (x + endX) / 2;
    return `M${x},${y} C${mid},${y} ${mid},${endY} ${endX},${endY}`;
  }

  // A short Markdown outline is also a usable fallback without scripts.
  function mindMap(map) {
    const root = map.querySelector(":scope > p");
    const branches = [...map.querySelectorAll(":scope > ul > li")];
    if (!root || branches.length < 2) return;
    map.classList.add("branching");
    map.querySelectorAll("ul").forEach(list => list.setAttribute("role", "list"));
    connect(map, [root, ...branches], rect => {
      const r = rect(root);
      const stacked = getComputedStyle(map).display !== "grid";
      return branches.map(branch => {
        const b = rect(branch);
        if (stacked) {
          const y = b.y + parseFloat(getComputedStyle(branch).lineHeight) / 2;
          return `M8,${r.y + r.h + 4} V${y - 12} q0,12 12,12 H${b.x - 7}`;
        }
        const y = b.y + b.h / 2;
        const left = b.x < r.x;
        const x = left ? b.x + b.w + 8 : b.x - 8;
        return curve(left ? r.x : r.x + r.w, r.y + r.h / 2, x, y);
      });
    });
  }

  // Read actual edges, names and statuses from the authoritative task table.
  function drawStages() {
    const workflow = document.getElementById("workflow");
    if (!workflow) return;
    const rows = [...workflow.querySelectorAll("tbody tr[data-stage]")];
    if (!rows.some(row => row.dataset.stage === "2")) return;
    const map = document.createElement("div");
    map.className = "stage-map";
    map.setAttribute("role", "group");
    map.setAttribute("aria-label", "Task links in dependency order. The table below lists all prerequisites.");
    const levels = new Map();
    const tasks = new Map();
    for (const row of rows) {
      const level = Number(row.dataset.stage);
      if (!levels.has(level)) {
        const stage = document.createElement("div");
        stage.className = "flow-stage";
        levels.set(level, stage);
        map.append(stage);
      }
      const node = document.createElement("a");
      node.href = "#" + row.id;
      const status = document.createElement("span");
      status.className = "section-status " + row.cells[1].className;
      status.textContent = row.cells[1].textContent;
      node.append(row.cells[0].firstChild.textContent + " ", status);
      levels.get(level).append(node);
      tasks.set(row.id, {node, level, inputs: [], outputs: []});
    }
    const edges = [];
    for (const row of rows) {
      const to = tasks.get(row.id);
      for (const link of row.cells[2].querySelectorAll('a[href^="#task-"]')) {
        const from = tasks.get(link.hash.slice(1));
        const edge = {from, to, via: []};
        // Reserve a gap in intervening stages so longer arrows miss their labels.
        for (let i = from.level + 1; i < to.level; i++) {
          const gap = document.createElement("span");
          levels.get(i).append(gap);
          edge.via.push(gap);
        }
        from.outputs.push(edge);
        to.inputs.push(edge);
        edges.push(edge);
      }
    }
    const details = document.createElement("details");
    const summary = document.createElement("summary");
    summary.textContent = "Task flowchart";
    const frame = document.createElement("div");
    frame.className = "flow-frame";
    frame.append(map);
    details.open = rows.length <= 12;
    details.append(summary, frame);
    workflow.before(details);
    const points = [...map.querySelectorAll(".flow-stage > *")];
    new ResizeObserver(() => {
      const em = parseFloat(getComputedStyle(frame).fontSize);
      map.classList.toggle("vertical", frame.clientWidth < (12 * levels.size - 2) * em);
    }).observe(frame);
    connect(map, points, rect => {
      // Work in the direction of travel and swap coordinates for narrow screens.
      const vertical = map.classList.contains("vertical");
      const bounds = new Map();
      for (const node of points) {
        const {x, y, w, h} = rect(node);
        bounds.set(node, vertical ? {x: y, y: x, w: h, h: w} : {x, y, w, h});
      }
      const xy = (x, y) => vertical ? `${y},${x}` : `${x},${y}`;
      const port = (r, list, edge) => r.y + r.h * (list.indexOf(edge) + 1) / (list.length + 1);
      return edges.map(edge => {
        const {from, to, via} = edge;
        const start = bounds.get(from.node);
        let x = start.x + start.w;
        let y = port(start, from.outputs, edge);
        let d = "M" + xy(x, y);
        for (const next of [...via, to.node]) {
          const r = bounds.get(next);
          const last = next === to.node;
          const u = last ? r.x - 2 : r.x;
          const v = last ? port(r, to.inputs, edge) : r.y + r.h / 2;
          const mid = (x + u) / 2;
          d += ` C${xy(mid,y)} ${xy(mid,v)} ${xy(u,v)}`;
          x = u;
          y = v;
          if (!last) {
            x += r.w;
            d += " L" + xy(x, y);
          }
        }
        return d + ` M${xy(x-6,y-4)} L${xy(x,y)} L${xy(x-6,y+4)}`;
      });
    });
  }

  // Reuse the same statuses in the contents and the document. Dates are editorial.
  function labelSections(toc) {
    const links = new Map(Array.from(toc.querySelectorAll('a[href^="#"]'),
      link => [link.hash.slice(1), link]));
    for (const section of document.querySelectorAll("main section[id]")) {
      const heading = section.querySelector(":scope > :is(h1,h2,h3,h4,h5,h6)");
      const {tasks, evidence, updated, source, note} = section.dataset;
      if (!heading || !(tasks || evidence || updated || source || note)) continue;
      const link = links.get(section.id);
      const meta = document.createElement("p");
      meta.className = "section-meta";
      const labels = document.createElement("span");
      function badge(type, label, title) {
        const span = document.createElement("span");
        span.className = "section-status " + type;
        span.textContent = label;
        span.title = title;
        link?.append(" ", span.cloneNode(true));
        if (labels.childElementCount) labels.append(" ");
        labels.append(span);
      }
      if (tasks === "none") badge("todo", "no task yet", "No corresponding workflow task");
      else if (tasks) {
        const groups = new Map();
        for (const id of tasks.split(",")) {
          const state = document.getElementById("task-" + id.trim())?.cells?.[1];
          if (!state) {
            badge("blocked", "unknown task", id);
            continue;
          }
          const key = state.textContent.toLowerCase();
          if (!groups.has(key)) groups.set(key, {ids: [], type: state.className});
          groups.get(key).ids.push(id);
        }
        for (const [state, {ids, type}] of groups) {
          const label = groups.size === 1 ? state : ids.length + " " + state;
          badge(type, label, ids.join(", ") + " (" + state + ")");
        }
      }
      if (evidence) badge(evidence, evidence, "Evidence assessment");
      if (labels.childElementCount) meta.append(labels);
      if (updated) {
        const time = document.createElement("time");
        time.dateTime = updated;
        time.textContent = "Updated " + updated;
        if (meta.childElementCount) meta.append(" ");
        meta.append(time);
      }
      for (const text of [source, note]) {
        if (!text) continue;
        const item = document.createElement("span");
        item.textContent = text;
        if (meta.childElementCount) meta.append(" ");
        meta.append(item);
      }
      heading.after(meta);
    }
  }

  function reveal() {
    const target = document.getElementById(location.hash.slice(1));
    if (!target) return;
    let details = target.closest("details");
    if (!details) return;
    while (details) {
      details.open = true;
      details = details.parentElement.closest("details");
    }
    target.scrollIntoView();
  }

  document.addEventListener("DOMContentLoaded", () => {
    const skip = document.createElement("a");
    skip.textContent = "Skip to report";
    skip.href = "#quarto-document-content";
    skip.className = "skip-report";
    document.body.prepend(skip);
    buildIndex();
    drawStages();
    document.querySelectorAll("main .mind-map").forEach(mindMap);
    const toc = document.getElementById("TOC");
    if (toc) {
      labelSections(toc);
      const compact = document.createElement("details");
      compact.id = "mobile-contents";
      const summary = document.createElement("summary");
      summary.textContent = "Contents";
      const list = toc.querySelector("ul").cloneNode(true);
      list.querySelectorAll("[id]").forEach(el => el.removeAttribute("id"));
      list.addEventListener("click", event => {
        if (event.target.closest("a")) compact.open = false;
      });
      compact.append(summary, list);
      document.querySelector("main header").after(compact);
      new ResizeObserver(() => { compact.hidden = toc.getClientRects().length > 0; }).observe(toc);
    }
    reveal();
    window.addEventListener("hashchange", reveal);
  });
})();
