// Sortable tables (click a column head) and the text filter of the
// compared values. Cells with data-v sort by that number.
(function () {
  "use strict";

  function key(cell) {
    if (!cell) return "";
    const v = cell.dataset.v;
    if (v !== undefined && v !== "") return parseFloat(v);
    return cell.textContent.trim();
  }

  function compare(a, b) {
    const aEmpty = a === "" || a === "-", bEmpty = b === "" || b === "-";
    if (aEmpty || bEmpty) return aEmpty - bEmpty;
    if (typeof a === "number" && typeof b === "number") return a - b;
    return String(a).localeCompare(String(b), undefined, { numeric: true, sensitivity: "base" });
  }

  function dataRows(table) {
    return Array.from(table.tBodies[0].rows);
  }

  function sortBy(table, index, direction) {
    const heads = table.tHead.rows[0].cells;
    const sign = direction === "descending" ? -1 : 1;
    const rows = dataRows(table).map((r, i) => [r, i]);
    rows.sort((x, y) => {
      const a = key(x[0].cells[index]), b = key(y[0].cells[index]);
      const aEmpty = a === "" || a === "-", bEmpty = b === "" || b === "-";
      if (aEmpty || bEmpty) return (aEmpty - bEmpty) || x[1] - y[1];
      return sign * compare(a, b) || x[1] - y[1];
    });
    rows.forEach(([r]) => table.tBodies[0].appendChild(r));
    Array.from(heads).forEach((h, i) => {
      if (i === index) h.setAttribute("aria-sort", direction);
      else h.removeAttribute("aria-sort");
    });
  }

  function initSort(table) {
    const heads = table.tHead.rows[0].cells;
    Array.from(heads).forEach((th, i) => {
      if (!th.textContent.trim()) return;
      th.tabIndex = 0;
      th.classList.add("bm-sort");
      const go = () => {
        const current = th.getAttribute("aria-sort");
        const numeric = dataRows(table).some((r) => r.cells[i] && r.cells[i].dataset.v);
        const first = numeric ? "descending" : "ascending";
        const next = current ? (current === "ascending" ? "descending" : "ascending") : first;
        sortBy(table, i, next);
      };
      th.addEventListener("click", go);
      th.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          go();
        }
      });
    });
  }

  function initToolbar(bar) {
    const rows = dataRows(document.getElementById(bar.dataset.target));
    const search = bar.querySelector("input[type=search]");
    const shown = bar.querySelector(".bm-shown");

    function apply() {
      const words = search.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      let visible = 0;
      rows.forEach((r) => {
        const text = r.textContent.toLowerCase();
        r.hidden = !words.every((w) => text.includes(w));
        visible += !r.hidden;
      });
      shown.textContent = visible === rows.length ? `${rows.length} values` : `${visible} of ${rows.length} values`;
    }

    search.addEventListener("input", apply);
    apply();
  }

  document.addEventListener("DOMContentLoaded", () => {
    document.querySelectorAll("table.bm-sortable").forEach(initSort);
    document.querySelectorAll(".bm-toolbar").forEach(initToolbar);
  });
})();
