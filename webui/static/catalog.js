const sections = [
  ['overview', "Overview"], ['environment', "Environment"],
  ['verification', "Verification and scoring"], ['instruction', "Instructions"],
];

function node(tag, className, ...children) {
  const element = document.createElement(tag);
  element.className = className;
  element.append(...children);
  return element;
}

function link(label, params, className = '') {
  const element = node('a', className, label);
  const hash = new URLSearchParams(params).toString();
  element.href = '/tasks' + (hash ? '#' + hash : '');
  return element;
}

// Read only the catalog fields we display. The original TOML stays available in details.
function describe(task) {
  const settings = new Map();
  let section = '';
  for (const row of task.config.split(/\r?\n/)) {
    const header = row.match(/^\s*\[([\w.-]+)\]\s*(?:#.*)?$/);
    if (header) section = header[1];
    else {
      const field = row.match(/^\s*([\w-]+)\s*=\s*(.*)$/);
      if (field) settings.set(section + '.' + field[1], field[2].trim());
      else if (row.trim().startsWith('[')) section = '';
    }
  }
  const string = key => {
    const value = settings.get(key);
    if (value?.startsWith('"')) {
      const part = value.match(/^"(?:[^"\\]|\\.)*"/)?.[0];
      try { return JSON.parse(part); } catch { return null; }
    }
    return value?.match(/^'([^']*)'/)?.[1] ?? null;
  };
  const number = key => {
    const value = Number(settings.get(key)?.replace(/\s*#.*$/, '').replaceAll('_', ''));
    return Number.isFinite(value) ? value : null;
  };
  const name = string('task.name') ?? task.id;
  return {
    ...task, name, project: task.project,
    title: task.instruction.match(/^#\s+(.+)$/m)?.[1] ?? name,
    description: string('task.description'),
    category: string('metadata.category'), difficulty: string('metadata.difficulty'),
    version: string('task.version'), schema: string('.schema_version'),
    budget: number('agent.timeout_sec'), verifierBudget: number('verifier.timeout_sec'),
    verifier: string('verifier.environment_mode'), network: string('verifier.environment.network_mode'),
    cpu: number('environment.cpus'), memory: number('environment.memory_mb'),
    storage: number('environment.storage_mb'), buildTimeout: number('environment.build_timeout_sec'),
    artifacts: settings.get('.artifacts'),
  };
}

function time(seconds) {
  if (seconds === null) return '—';
  return seconds >= 60 && seconds % 60 === 0 ? seconds / 60 + " min" : seconds + " sec";
}

function facts(entries) {
  const list = node('dl', 'catalog-facts');
  for (const [label, value] of entries) {
    if (value !== null && value !== undefined) list.append(node('div', '', node('dt', '', label), node('dd', '', String(value))));
  }
  return list;
}

function prose(text) {
  const fragment = document.createDocumentFragment();
  const inline = value => value.split(/(`[^`]+`)/g).map(part => part.startsWith('`') && part.endsWith('`')
    ? node('code', '', part.slice(1, -1)) : part);
  const source = text.replace(/^# .+(?:\r?\n|$)/, '').trim();
  const chunks = source.split(/(^```[^\n]*\n[\s\S]*?^```[ \t]*$)/gm);
  for (const chunk of chunks) {
    if (chunk.startsWith('```')) {
      fragment.append(node('pre', '', chunk.split(/\r?\n/).slice(1, -1).join('\n')));
      continue;
    }
    for (const block of chunk.trim().split(/\r?\n\s*\r?\n/)) {
      if (!block) continue;
      const lines = block.split(/\r?\n/);
      if (lines.length > 2 && lines.every(line => line.startsWith('|')) && /^\|[ :|-]+\|$/.test(lines[1])) {
        const cells = (line, tag) => node('tr', '', ...line.slice(1, -1).split('|').map(value => node(tag, '', ...inline(value.trim()))));
        const table = node('table', '', node('thead', '', cells(lines[0], 'th')),
          node('tbody', '', ...lines.slice(2).map(line => cells(line, 'td'))));
        fragment.append(node('div', 'table-wrap', table));
      } else if (lines.every(line => /^\d+\. /.test(line)) || lines.every(line => /^- /.test(line))) {
        fragment.append(node(/^\d+\. /.test(lines[0]) ? 'ol' : 'ul', '', ...lines.map(line => node('li', '', ...inline(line.replace(/^(?:\d+\.|-) /, ''))))));
      } else if (/^#{2,6} /.test(block) && lines.length === 1) {
        fragment.append(node('h3', '', ...inline(block.replace(/^#+ /, ''))));
      } else fragment.append(node('p', '', ...inline(lines.join(' '))));
    }
  }
  return fragment;
}

export function createCatalog(main, sidebar, refresh) {
  let tasks = [], snapshot = null, query = '', category = '';
  const projectStates = new Map();
  let previousView = null;

  function section(id, ...content) {
    const title = sections.find(([key]) => key === id)[1];
    const heading = node('h2', '', title);
    heading.id = 'catalog-heading-' + id;
    const result = node('section', 'panel catalog-section', heading, node('div', 'panel-body', ...content));
    result.id = 'catalog-' + id;
    result.setAttribute('aria-labelledby', heading.id);
    return result;
  }

  function render(navigating = false) {
    const params = new URLSearchParams(location.hash.slice(1));
    const task = tasks.find(item => item.id === params.get('task'));
    const project = params.get('project');
    const sectionId = params.get('section') ?? 'overview';
    const groups = new Map();
    for (const item of tasks) {
      if (!groups.has(item.project)) groups.set(item.project, []);
      groups.get(item.project).push(item);
    }
    const view = JSON.stringify([task?.id, project]);
    if (navigating && view === previousView && task) {
      sidebar.querySelectorAll('.catalog-sections a').forEach(anchor => {
        if (new URLSearchParams(anchor.hash.slice(1)).get('section') === sectionId) anchor.setAttribute('aria-current', 'location');
        else anchor.removeAttribute('aria-current');
      });
      if (params.has('section')) document.getElementById('catalog-' + sectionId)?.scrollIntoView();
      else window.scrollTo(0, 0);
      return;
    }
    const changedView = view !== previousView;
    previousView = view;
    sidebar.hidden = false;
    sidebar.classList.add('catalog-sidebar');
    sidebar.setAttribute('aria-label', "Task directory");
    const button = node('button', '', "Refresh");
    button.addEventListener('click', refresh);
    const all = link("All tasks", {}, 'catalog-all');
    all.append(node('span', 'branch-count', String(tasks.length)));
    if (!task && !project) all.setAttribute('aria-current', 'page');
    const directory = node('nav', 'catalog-directory', all);
    directory.setAttribute('aria-label', "Browse tasks by game");
    for (const [name, members] of groups) {
      const summary = node('summary', 'directory-summary', node('span', 'branch-label', name), node('span', 'branch-count', String(members.length)));
      const projectLink = link("Game task catalog", { project: name }, 'catalog-project-link');
      if (!task && project === name) projectLink.setAttribute('aria-current', 'page');
      const children = node('div', 'catalog-branches', projectLink);
      for (const item of members) {
        const entry = link(item.title, { task: item.id }, 'catalog-task-link');
        entry.append(node('span', 'crumb', item.id));
        if (item === task) entry.setAttribute('aria-current', 'page');
        children.append(entry);
      }
      const branch = node('details', 'directory-branch catalog-branch', summary, children);
      branch.open = projectStates.get(name) ?? true;
      summary.addEventListener('click', () => projectStates.set(name, !branch.open));
      directory.append(branch);
    }
    sidebar.replaceChildren(node('div', 'sidebar-head', node('div', 'section-bar', node('h2', '', "Task directory"), button)), directory);

    if (task) {
      const anchors = node('nav', 'catalog-sections', node('h3', '', "On this page"));
      anchors.setAttribute('aria-label', "On this page");
      for (const [id, label] of sections) {
        const anchor = link(label, { task: task.id, section: id });
        if (id === sectionId) anchor.setAttribute('aria-current', 'location');
        anchors.append(anchor);
      }
      sidebar.append(anchors);
      const resources = facts([
        ["Agent budget", time(task.budget)], ["Build timeout", time(task.buildTimeout)],
        ['CPU', task.cpu === null ? null : task.cpu + " cores"],
        ["Memory", task.memory === null ? null : task.memory + ' MB'],
        ["Storage", task.storage === null ? null : task.storage + ' MB'],
      ]);
      const grading = facts([
        ["Verifier environment", { separate: "Separate container", shared: "Shared with agent" }[task.verifier] ?? task.verifier],
        ["Verifier timeout", time(task.verifierBudget)], ["Verifier network", task.network],
        ["Artifacts", task.artifacts],
      ]);
      const raw = node('details', 'catalog-config', node('summary', '', "View task.toml"), node('pre', '', task.config));
      raw.open = Boolean(main.querySelector('.catalog-config[open]')) && !changedView;
      main.replaceChildren(link("← Back to tasks", {}, 'catalog-back'),
        node('header', 'catalog-heading', node('h1', '', task.title), node('p', 'crumb', task.name)),
        node('div', 'catalog-content',
          section('overview', ...(task.description ? [node('p', '', task.description)] : []),
            facts([["Task directory", 'tasks/' + task.id], ["Category", task.category], ["Difficulty", task.difficulty], ["Task version", task.version], ["Harbor schema", task.schema]])),
          section('environment', resources),
          section('verification', grading),
          section('instruction', node('div', 'catalog-prose', prose(task.instruction)), raw)));
      if (navigating && params.has('section')) document.getElementById('catalog-' + sectionId)?.scrollIntoView();
      else if (changedView) window.scrollTo(0, 0);
      return;
    }

    const list = project ? groups.get(project) ?? [] : tasks;
    const search = node('input', '');
    search.type = 'search';
    search.id = 'catalog-search';
    search.placeholder = "Task name, ID, or keyword";
    search.value = query;
    const select = node('select', '');
    select.id = 'catalog-category';
    for (const value of ['', ...new Set(tasks.map(item => item.category).filter(Boolean))]) {
      const option = node('option', '', value || "All categories");
      option.value = value;
      select.append(option);
    }
    select.value = category;
    const count = node('p', 'quiet catalog-count');
    count.setAttribute('role', 'status');
    const clear = node('button', '', "Clear filters");
    clear.type = 'button';
    const body = node('tbody', '');
    const columns = ["Task / ID", "Game", "Category", "Difficulty", "Time budget"];
    const table = node('table', 'catalog-table', node('thead', '', node('tr', '', ...columns.map(label => {
      const th = node('th', '', label);
      th.scope = 'col';
      return th;
    }))), body);
    const filter = () => {
      query = search.value;
      category = select.value;
      const text = query.toLowerCase().trim();
      const matches = list.filter(item => (!category || item.category === category) &&
        [item.title, item.name, item.description, item.config].join(' ').toLowerCase().includes(text));
      count.textContent = text || category ? matches.length + ' / ' + list.length + " tasks" : '';
      count.hidden = !count.textContent;
      clear.hidden = count.hidden;
      const rows = matches.map(item => node('tr', '',
        node('td', '', link(item.title, { task: item.id }, 'catalog-title-link'), node('div', 'crumb', item.name)),
        ...[item.project, item.category ?? '—', item.difficulty ?? '—', time(item.budget)].map(value => node('td', '', value))));
      if (!rows.length) {
        const cell = node('td', 'quiet', list.length ? "No tasks match these filters." : "No tasks yet.");
        cell.colSpan = columns.length;
        rows.push(node('tr', '', cell));
      }
      body.replaceChildren(...rows);
    };
    search.addEventListener('input', filter);
    select.addEventListener('change', filter);
    clear.addEventListener('click', () => {
      search.value = select.value = '';
      filter();
      search.focus();
    });
    const controls = node('div', 'catalog-filters',
      node('label', '', "Search tasks", search), node('label', '', "Category", select), clear);
    main.replaceChildren(node('header', 'catalog-heading', node('h1', '', project ?? "Harbor task catalog"),
      node('p', 'quiet', project ? "Total " + list.length + " tasks" : "Total " + tasks.length + " tasks across " + groups.size + " games.")),
    node('section', 'panel catalog-results', controls, count, node('div', 'table-wrap', table)));
    filter();
    if (navigating && changedView) window.scrollTo(0, 0);
  }

  addEventListener('hashchange', () => render(true));
  return data => {
    const next = JSON.stringify(data);
    if (next === snapshot) return;
    snapshot = next;
    tasks = data.map(describe);
    render(Boolean(location.hash) && previousView === null);
  };
}
