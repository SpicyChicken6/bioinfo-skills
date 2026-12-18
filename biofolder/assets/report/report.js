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

  // Keep the complete, accessible task table below the compact stage diagram.
  function drawStages() {
    const workflow = document.getElementById("workflow");
    if (!workflow) return;
    const tasks = Array.from(workflow.querySelectorAll("tbody tr[data-stage]"));
    if (!tasks.some(row => row.dataset.stage === "2")) return;
    const map = document.createElement("div");
    map.className = "stage-map";
    map.setAttribute("role", "group");
    map.setAttribute("aria-label", "Workflow stages in dependency order");
    const levels = new Map();
    for (const row of tasks) {
      const stage = row.dataset.stage;
      if (!levels.has(stage)) {
        const group = document.createElement("div");
        const heading = document.createElement("strong");
        heading.textContent = "Stage " + stage;
        group.append(heading);
        levels.set(stage, group);
        map.append(group);
      }
      const task = document.createElement("a");
      task.href = "#" + row.id;
      task.textContent = row.id.slice(5);
      levels.get(stage).append(task);
    }
    const details = document.createElement("details");
    const summary = document.createElement("summary");
    summary.textContent = "Dependency stages";
    details.open = tasks.length <= 12;
    details.append(summary, map);
    workflow.before(details);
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
