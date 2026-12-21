(() => {
  const root = document.documentElement;
  const theme = document.querySelector("#theme");
  theme.parentElement.hidden = false;
  theme.addEventListener("change", () => {
    root.dataset.theme = theme.value;
  });

  const controls = document.querySelector("#finding-controls");
  if (!controls) return;
  const list = document.querySelector("#finding-list");
  const count = document.querySelector("#result-count");
  const empty = document.querySelector("#no-matches");
  const pages = document.querySelector("#finding-pages");
  const previous = document.querySelector("#previous-page");
  const next = document.querySelector("#next-page");
  const pageNumber = document.querySelector("#page-number");
  const pageSize = 50;
  let page = 0;
  const entries = Array.from(list.children, (element, index) => ({
    element,
    index,
    text: element.textContent.toLowerCase(),
    ...element.dataset,
  }));
  const {search, sort} = controls.elements;
  const filters = ["category", "severity", "baseline", "scope"].filter(name => controls.elements[name]);
  const order = {error: 0, warning: 1};
  const comparisons = {
    severity: (a, b) => order[a.severity] - order[b.severity],
    file: (a, b) => a.path.localeCompare(b.path) || Number(a.line) - Number(b.line),
    rule: (a, b) => a.rule.localeCompare(b.rule),
  };

  function update() {
    const query = search.value.trim().toLowerCase();
    const matches = entries.filter(entry => entry.text.includes(query)
      && filters.every(name => !controls.elements[name].value || entry[name] === controls.elements[name].value));
    const compare = comparisons[sort.value];
    if (compare) matches.sort((a, b) => compare(a, b) || a.index - b.index);
    const start = page * pageSize;
    const visible = matches.slice(start, start + pageSize);
    const fragment = document.createDocumentFragment();
    let lastRule;
    for (const {element, rule} of visible) {
      if (sort.value === "rule" && rule !== lastRule) {
        const heading = document.createElement("h3");
        heading.textContent = rule;
        fragment.append(heading);
        lastRule = rule;
      }
      fragment.append(element);
    }
    list.replaceChildren(fragment);
    count.textContent = matches.length > pageSize
      ? `Showing ${start + 1}–${start + visible.length} of ${matches.length} matching findings (${entries.length} total)`
      : `${matches.length} of ${entries.length} findings shown`;
    empty.hidden = matches.length !== 0;
    pages.hidden = matches.length <= pageSize;
    previous.disabled = page === 0;
    next.disabled = start + pageSize >= matches.length;
    pageNumber.textContent = `Page ${page + 1} of ${Math.ceil(matches.length / pageSize)}`;
  }

  function resetPage() {
    page = 0;
    update();
  }

  search.addEventListener("input", resetPage);
  controls.addEventListener("change", resetPage);
  controls.addEventListener("submit", event => event.preventDefault());
  controls.addEventListener("reset", () => requestAnimationFrame(resetPage));
  previous.addEventListener("click", () => {
    page--;
    update();
    if (previous.disabled) next.focus();
  });
  next.addEventListener("click", () => {
    page++;
    update();
    if (next.disabled) previous.focus();
  });
  controls.hidden = false;
  update();
})();
