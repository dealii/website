// Search box and expandable details of the publication list

(() => {
  const table = document.getElementById("qs_table");
  const field = document.getElementById("qs_field");
  const stat = document.getElementById("pub_stat");
  const years = [...table.querySelectorAll(".pub-year")];
  const entries = [...table.querySelectorAll(".pub-entry")].map((row) => {
    const details = [];
    for (let next = row.nextElementSibling; next?.matches(".pub-detail"); next = next.nextElementSibling)
      details.push(next);
    const text = [row, ...details].map((element) => element.textContent).join(" ").toLowerCase();
    return { row, details, text };
  });

  function filter() {
    const terms = field.value.toLowerCase().split(/\s+/);
    const visibleYears = new Set();
    let count = 0;
    for (const { row, details, text } of entries) {
      row.hidden = !terms.every((term) => text.includes(term));
      if (row.hidden) {
        for (const detail of details) detail.hidden = true;
      } else {
        visibleYears.add(row.dataset.year);
        count++;
      }
    }
    for (const row of years) row.hidden = !visibleYears.has(row.dataset.year);
    stat.textContent = count === entries.length
      ? `Showing all ${count} publications`
      : `Showing ${count} of ${entries.length} publications`;
  }

  let timer;
  field.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(filter, 120);
  });
  document.getElementById("pub_reset").addEventListener("click", () => {
    field.value = "";
    filter();
    field.focus();
  });
  table.addEventListener("click", (event) => {
    const id = event.target.dataset.toggle;
    if (!id) return;
    event.preventDefault();
    const detail = document.getElementById(id);
    detail.hidden = !detail.hidden;
  });
  filter();
})();
