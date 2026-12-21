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
  const entries = Array.from(list.children, (element, index) => ({
    element,
    index,
    text: element.textContent.toLowerCase(),
    ...element.dataset,
  }));
  const search = controls.elements.search;
  const category = controls.elements.category;
  const severity = controls.elements.severity;
  const baseline = controls.elements.baseline;
  const sort = controls.elements.sort;
  const order = {error: 0, warning: 1};

  function updateFilters() {
    const query = search.value.trim().toLowerCase();
    let visible = 0;
    for (const entry of entries) {
      const match = (!query || entry.text.includes(query))
        && (!category.value || entry.category === category.value)
        && (!severity.value || entry.severity === severity.value)
        && (!baseline || !baseline.value || entry.baseline === baseline.value);
      entry.element.hidden = !match;
      visible += Number(match);
    }
    count.textContent = `${visible} of ${entries.length} findings shown`;
    empty.hidden = visible !== 0;
  }

  function updateSort() {
    const sorted = entries.slice();
    if (sort.value === "severity") {
      sorted.sort((a, b) => order[a.severity] - order[b.severity] || a.index - b.index);
    } else if (sort.value === "file") {
      sorted.sort((a, b) => a.path.localeCompare(b.path) || Number(a.line) - Number(b.line)
        || a.index - b.index);
    }
    const fragment = document.createDocumentFragment();
    for (const {element} of sorted) {
      fragment.append(element);
    }
    list.append(fragment);
  }

  search.addEventListener("input", updateFilters);
  for (const filter of [category, severity, baseline].filter(Boolean)) {
    filter.addEventListener("change", updateFilters);
  }
  sort.addEventListener("change", updateSort);
  controls.addEventListener("submit", (event) => event.preventDefault());
  controls.addEventListener("reset", () => {
    requestAnimationFrame(() => {
      updateSort();
      updateFilters();
    });
  });
  controls.hidden = false;
  updateFilters();
})();
