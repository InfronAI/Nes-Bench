import { createCatalog } from './catalog.js';

const $ = id => document.getElementById(id);
const main = $('content');
const statuses = { done: "Completed", timeout: "Timeout", error: "Error", running: "Running" };
const tabs = ["Execution", "Verification", "Submission"];
let runs = [], selected = null, tab = 0, request = 0, activeData = null;
let selectedStep = 0;
let followLive = true;
let detailTag = null, indexRequest = 0;
let boardTask = null;
const openModels = new Set();
const directoryState = new Map();
const deleting = new Set();

function el(tag, className, ...children) {
  const node = document.createElement(tag);
  node.className = className;
  node.append(...children.filter(child => child !== null && child !== undefined));
  return node;
}
function panel(title, ...children) {
  return el('section', 'panel', el('h2', '', title), ...children);
}
function badge(run) { return el('span', 'badge ' + run.status, statuses[run.status]); }
function empty(message) { return el('p', 'empty', message); }
function line(text) { return el('p', 'quiet', text); }
function date(value) {
  return value && Number.isFinite(Date.parse(value)) ? new Date(value).toLocaleString('en', { hour12: false }) : '—';
}
function duration(start, end) {
  const seconds = (Date.parse(end) - Date.parse(start)) / 1000;
  return Number.isFinite(seconds) && seconds >= 0 ? seconds < 60 ? seconds.toFixed(1) + " sec" : Math.floor(seconds / 60) + " min " + Math.round(seconds % 60) + " sec" : '—';
}
function number(value) { return Number.isFinite(value) ? value.toLocaleString('en') : '—'; }
function reward(value) { return Number.isFinite(value) ? (value * 100).toFixed(3) + '%' : '—'; }
function code(text) { const node = el('pre', '', text); node.tabIndex = 0; return node; }

async function get(url) {
  const response = await fetch(url);
  if (!response.ok) throw new Error("Request failed (" + response.status + ')');
  return response.json();
}
function href(run) { return '/?' + new URLSearchParams({ job: run.job, trial: run.trial }); }
function groupBy(records, key) {
  const groups = new Map();
  for (const record of records) {
    const value = key(record);
    if (!groups.has(value)) groups.set(value, []);
    groups.get(value).push(record);
  }
  return groups;
}

function directoryGroup(level, title, records, path, filtering, children) {
  const key = JSON.stringify(path);
  const summary = el('summary', 'directory-summary', el('span', 'branch-label', title),
    el('span', 'branch-count', records.length + " runs"));
  const group = el('details', 'directory-branch branch-' + level, summary, el('div', 'branch-children', ...children));
  group.open = filtering || (directoryState.get(key) ?? records.includes(selected));
  summary.addEventListener('click', () => directoryState.set(key, !group.open));
  return group;
}

function runLink(run, showTrial) {
  const title = showTrial ? run.job + ' · ' + run.trial : run.job;
  const link = el('a', 'run-link', el('span', 'run-name', run.job),
    showTrial ? el('span', 'run-trial', run.trial) : null,
    el('span', 'run-sub', el('span', '', date(run.started)), badge(run)));
  link.href = href(run);
  if (run === selected) link.setAttribute('aria-current', 'true');
  link.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    history.pushState(null, '', href(run));
    selectRun(run);
    if (matchMedia('(max-width:760px)').matches) setDirectory(false);
  });
  const remove = el('button', 'run-remove', "Delete");
  remove.type = 'button';
  remove.disabled = !run.finished || deleting.has(href(run));
  remove.title = run.finished ? "Delete run" : "The run is still active";
  remove.setAttribute('aria-label', "Delete run" + ' ' + title);
  remove.addEventListener('click', () => archiveRun(run, title));
  return el('div', 'run-row', link, remove);
}

async function archiveRun(run, title) {
  if (!confirm("Move this run to jobs/.trash?" + '\n' + title)) return;
  const key = href(run);
  deleting.add(key);
  renderDirectory();
  const message = $('directory-message');
  try {
    const response = await fetch('/api/run' + key.slice(1), {method: 'DELETE'});
    if (!response.ok) {
      const {error} = await response.json();
      throw new Error(error);
    }
    indexRequest++;
    runs = runs.filter(item => href(item) !== key);
    updateAgentFilter();
    if (selected && href(selected) === key) {
      const next = runs[0];
      history.replaceState(null, '', next ? href(next) : '/');
      await selectRun(next);
    }
    message.textContent = "Moved to jobs/.trash";
  } catch (error) {
    const messages = {
      not_found: "This run no longer exists",
      run_active: "The run is still active",
      local_only: "Use the dashboard on this device",
    };
    message.textContent = messages[error.message] ?? "Could not delete the run";
  } finally {
    deleting.delete(key);
    renderDirectory();
  }
}

function renderDirectory() {
  const query = $('search').value.trim().toLowerCase();
  const visible = runs.filter(run => (!$('status').value || run.status === $('status').value) &&
    (!$('agent').value || run.agent === $('agent').value) &&
    [run.task, run.job, run.trial, run.model, run.agent].join(' ').toLowerCase().includes(query));
  $('count').textContent = visible.length === runs.length ? runs.length + " runs · Harbor" : visible.length + ' / ' + runs.length + " runs";
  const filtering = Boolean(query || $('status').value || $('agent').value);
  const jobs = groupBy(runs, run => run.job);
  $('runs').replaceChildren(...Array.from(groupBy(visible, run => run.task), ([task, records]) =>
    directoryGroup('task', task, records, [task], filtering, Array.from(groupBy(records, run => run.agent), ([agent, agentRuns]) => {
      const path = [task, agent];
      const models = Array.from(groupBy(agentRuns, run => run.model || null), ([model, modelRuns]) =>
        directoryGroup('model', model ?? "No model specified", modelRuns, [...path, model], filtering,
          modelRuns.map(run => runLink(run, jobs.get(run.job).length > 1))));
      return directoryGroup('agent', agent, agentRuns, path, filtering, models);
    }))));
  if (!visible.length) $('runs').append(empty(runs.length ? "No runs match these filters." : "No Harbor runs yet."));
}

function renderTrajectory(steps, live) {
  const text = value => typeof value === 'string' ? value : JSON.stringify(value, null, 2) ?? '';
  const role = { user: "Task instruction", agent: 'Agent', system: "System", tool: "Tool output" };
  const heading = step => role[step.source] ?? step.source ?? "Step";
  const preview = step => (typeof step.message === 'string' ? step.message.trim() : text(step.message)) || step.calls.map(call => call.args?.description || call.args?.command || call.name).join(' · ');
  const filter = el('input', 'trace-filter');
  filter.type = 'search';
  filter.placeholder = "Search trajectory steps";
  filter.setAttribute('aria-label', filter.placeholder);
  const count = el('p', 'quiet');
  const list = el('nav', 'trace-list');
  list.setAttribute('aria-label', "Agent trajectory steps");
  const detail = el('div', 'trace-detail');
  const back = el('button', '', "Previous");
  const next = el('button', '', "Next");
  const follow = el('button', 'trace-follow', "Follow latest");
  follow.setAttribute('aria-pressed', String(followLive));
  const buttonList = [];
  const searchable = steps.map(step => text(step).toLowerCase());

  function output(result) {
    return el('details', 'panel-body', el('summary', '', result.error ? "Tool output · Failed" : "Tool output"),
      code(text(result.content) || "No output"));
  }

  function show(index) {
    selectedStep = index;
    const step = steps[index];
    back.disabled = index === 0;
    next.disabled = index === steps.length - 1;
    buttonList.forEach((button, i) => button.setAttribute('aria-current', String(i === index)));
    const content = [el('div', 'panel-body', el('h3', '', '#' + (step.id ?? index + 1) + ' · ' + heading(step)),
      line(date(step.timestamp)))];
    if (step.message) content.push(code(text(step.message)));
    const linked = new Set();
    for (const call of step.calls) {
      const block = el('section', 'trace-call', el('h3', 'panel-body', call.name ?? "Tool call"), code(text(call.args)));
      for (const [i, result] of step.results.entries()) if (call.id && result.call === call.id) {
        linked.add(i);
        block.append(output(result));
      }
      content.push(block);
    }
    step.results.forEach((result, i) => { if (!linked.has(i)) content.push(output(result)); });
    detail.replaceChildren(...content);
  }
  steps.forEach((step, i) => {
    const button = el('button', 'trace-step', el('span', 'trace-step-label', '#' + (step.id ?? i + 1) + ' · ' + heading(step)),
      el('span', 'trace-preview', preview(step)));
    button.addEventListener('click', () => {
      setFollow(false);
      show(i);
    });
    buttonList.push(button);
    list.append(button);
  });
  filter.addEventListener('input', event => {
    const query = filter.value.trim().toLowerCase();
    if (event.isTrusted && query) setFollow(false);
    let matches = 0;
    buttonList.forEach((button, i) => {
      button.hidden = !searchable[i].includes(query);
      if (!button.hidden) matches++;
    });
    count.textContent = matches + ' / ' + steps.length + " steps";
  });
  function move(delta) {
    setFollow(false);
    show(selectedStep + delta);
    if (!buttonList[selectedStep].hidden) buttonList[selectedStep].scrollIntoView({ block: 'nearest' });
  }
  function setFollow(value) {
    followLive = value;
    follow.setAttribute('aria-pressed', String(value));
  }
  follow.addEventListener('click', () => {
    setFollow(!followLive);
    if (followLive) {
      filter.value = '';
      filter.dispatchEvent(new Event('input'));
      show(steps.length - 1);
      list.scrollTop = list.scrollHeight;
    }
  });
  back.addEventListener('click', () => move(-1));
  next.addEventListener('click', () => move(1));
  count.textContent = steps.length + " steps";
  show(live && followLive ? steps.length - 1 : Math.min(selectedStep, steps.length - 1));
  return el('div', 'columns trace-grid', panel(live ? "Live agent trajectory" : "Agent trajectory", el('div', 'panel-body trace-controls', filter, count), list),
    panel("Step details", el('div', 'panel-body trace-controls', back, next, live ? follow : null), detail));
}

function renderProcess(report) {
  const layout = panel("Experiment process (agent-reported)");
  if (report.approach) layout.append(el('p', 'panel-body', report.approach));
  for (const row of report.evaluations ?? []) {
    const metrics = Object.entries(row.metrics).map(([key, value]) => key + ' ' + value).join(' · ');
    layout.append(el('div', 'panel-body phase', el('strong', '', row.label), line(metrics)));
  }
  if (report.selection) layout.append(el('p', 'panel-body', el('strong', '', "Selected approach"), ' · ' + report.selection));
  return layout;
}

function scoringLabel(version) {
  if (typeof version === 'string' && (version === 'objective-v2' || version.endsWith('-objective-v2'))) return "Average reward v2";
  if (typeof version === 'string' && (version === 'objective-v1' || version.endsWith('-objective-v1'))) return "Weighted objective v1";
  return ({
    legacy: "Legacy scoring",
    'mario-weighted-v1': "Weighted scoring v1",
    'mario-weighted-v2': "Average reward v2 (Mario)",
  })[version] ?? version;
}

function legacyReplayController(video, game, trace, rate) {
  const mappings = {
    mario: {right_jump: ['right', 'A'], right_run: ['right', 'B'], right_run_jump: ['right', 'A', 'B']},
    tetris: {rotate_cw: ['A'], rotate_ccw: ['B']},
  };
  if (!mappings[game] || !trace.length || !(rate > 0)) return video;
  const buttons = new Map(Object.entries({up: '↑', left: '←', right: '→', down: '↓',
    Select: 'SEL', Start: 'ST', B: 'B', A: 'A'}).map(([key, label]) => [key, el('span', '', label)]));
  const controller = el('div', 'replay-controller', ...buttons.values());
  controller.setAttribute('aria-hidden', 'true');
  function update(time) {
    const frame = Math.round(time * rate);
    const action = trace.find(step => step.start < frame && frame <= step.end)?.action;
    const pressed = Object.hasOwn(mappings[game], action) ? mappings[game][action] : [action];
    for (const [key, button] of buttons) button.classList.toggle('pressed', pressed.includes(key));
  }
  video.addEventListener('timeupdate', () => update(video.currentTime));
  if (video.requestVideoFrameCallback) {
    const follow = (_now, frame) => {
      if (!video.isConnected) return;
      update(frame.mediaTime);
      video.requestVideoFrameCallback(follow);
    };
    video.requestVideoFrameCallback(follow);
  }
  return el('div', 'replay-with-controller', video, controller);
}

function renderVerification(run, data) {
  const report = data.report;
  const labels = {
    cleared: "Passed", death: "Death", timeout: "Game timer expired", frame_limit: "Frame limit",
    top_out: "Top-out",
    policy_error: "Policy error", actions_exhausted: "Actions exhausted",
    missing_submission: "Missing submission", invalid_submission: "Invalid submission", terminated: "Emulator stopped",
  };
  const metrics = [
    ["Harbor reward", run.reward === null ? null : reward(run.reward)],
    ["Scoring rules", scoringLabel(report.score_version)],
    ["Outcome", labels[report.outcome] ?? report.outcome],
    ["Submission type", {actions: "Action sequence", policy: "Live policy"}[report.submission_type]],
    ["Emulator frames", report.frame], ["Farthest X", report.max_x], ["Game score", report.score],
    ["Coins", report.coins], ["Time remaining", report.time], ["Emulator reward", report.emulator_reward],
    ["Seed", report.seed], ["Start delay", report.start_delay], ...Object.entries(report.metrics ?? {}),
  ].filter(([, value]) => value != null);
  const result = panel("Final evaluation", ...(metrics.length
    ? metrics.map(([key, value]) => el('div', 'panel-body phase', el('strong', '', key), line(String(value))))
    : [el('div', 'panel-body', line("No verification report was produced."))]));
  if (report.message) result.append(el('div', 'panel-body', line(report.message)));
  const componentLabels = {
    completion: "Completion contribution", progress: "Progress contribution",
    efficiency: "Efficiency contribution", game_score: "Game score contribution",
  };
  for (const [key, value] of Object.entries(report.reward_components ?? {})) {
    result.append(el('div', 'panel-body phase', el('strong', '', componentLabels[key] ?? key), line(reward(value))));
  }
  if (!report.replay) return result;

  const video = el('video', 'replay-video');
  video.controls = true;
  video.playsInline = true;
  video.preload = 'metadata';
  video.src = '/api/replay?' + new URLSearchParams({job: run.job, id: run.trial});
  const rate = report.replay_fps * report.frame_stride;
  const player = report.controller_overlay ? video : legacyReplayController(video, run.game, data.trace, rate);
  const replay = panel("Replay", el('div', 'panel-body', player));
  if (rate > 0 && data.trace.length) {
    const list = el('div', 'trace-list');
    const buttons = data.trace.map(step => {
      const button = el('button', 'trace-step', step.start + '–' + step.end + ' · ' + step.action);
      button.addEventListener('click', () => { video.currentTime = (step.start + 1) / rate; });
      return button;
    });
    list.append(...buttons);
    let current = -1;
    video.addEventListener('timeupdate', () => {
      const frame = video.currentTime * rate;
      const next = data.trace.findIndex(step => step.start < frame && frame <= step.end);
      if (next === current) return;
      buttons[current]?.removeAttribute('aria-current');
      buttons[next]?.setAttribute('aria-current', 'true');
      current = next;
    });
    const trace = el('details', 'panel-body', el('summary', '', "Input trace"), list);
    replay.append(trace);
  }
  return el('div', 'columns', replay, result);
}

function renderRun(preserve = false) {
  const run = selected;
  const data = activeData;
  const filterValue = preserve ? main.querySelector('.trace-filter')?.value : undefined;
  const replay = preserve && main.querySelector('video');
  const replayState = replay && {time: replay.currentTime, paused: replay.paused};
  const filterFocused = preserve && document.activeElement?.matches('.trace-filter');
  const scrollers = '.trace-list, .trace-detail, pre, .table-wrap';
  const offsets = preserve ? Array.from(main.querySelectorAll(scrollers), node => [node.scrollLeft, node.scrollTop]) : [];
  const expanded = preserve ? Array.from(main.querySelectorAll('details'), node => node.open) : [];
  const metric = (label, value, note) => el('div', 'metric', line(label), el('strong', '', value), line(note));
  const heading = el('header', '', el('p', 'crumb', run.task + ' / ' + run.trial),
    el('div', 'title', el('h1', '', run.job), badge(run)), line((run.model || run.agent) + ' · ' + date(run.started)));
  const time = metric("Elapsed time", elapsed(run), "Start to finish");
  time.querySelector('strong').id = 'run-elapsed';
  const metrics = el('div', 'metrics', time,
    metric("Farthest X", number(run.max_x), "Verifier telemetry"),
    metric("Emulator frames", number(run.frame), "Verifier telemetry"),
    metric("Harbor reward", reward(run.reward), "Final score"));
  const tabbar = el('div', 'tabs');
  tabbar.setAttribute('role', 'tablist');
  tabs.forEach((label, i) => {
    const button = el('button', '', label);
    button.setAttribute('role', 'tab');
    button.id = 'view-tab-' + i;
    button.tabIndex = tab === i ? 0 : -1;
    button.setAttribute('aria-controls', 'view-panel');
    button.addEventListener('keydown', event => {
      const movement = { ArrowLeft: -1, ArrowRight: 1 };
      if (!(event.key in movement) && !['Home', 'End'].includes(event.key)) return;
      event.preventDefault();
      const next = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1
        : (i + movement[event.key] + tabs.length) % tabs.length;
      tabbar.children[next].click();
    });
    button.setAttribute('aria-selected', String(tab === i));
    button.addEventListener('click', () => {
      tab = i;
      renderRun();
      main.querySelector('[aria-selected=true]').focus();
    });
    tabbar.append(button);
  });
  const body = el('div', '');
  body.setAttribute('role', 'tabpanel');
  body.id = 'view-panel';
  body.setAttribute('aria-labelledby', 'view-tab-' + tab);
  if (!data) body.append(empty("Loading run details…"));
  else if (data.error) body.append(empty(data.error));
  else if (tab === 0) {
    const phases = [['environment_setup', "Environment build"], ['agent_setup', "Agent setup"], ['agent_execution', "Agent execution"], ['verifier', "Separate verifier"]];
    const steps = panel("Execution phases", ...phases.map(([key, name]) => el('div', 'panel-body phase', el('strong', '', name),
      el('span', '', duration(data.phases[key]?.started_at, data.phases[key]?.finished_at)))));
    if (data.exception) steps.append(el('div', 'panel-body', el('h3', '', "Run diagnostics"), line(data.exception)));
    const logs = panel("Run logs", ...data.logs.map(({ path, text }, i) => {
      const item = el('details', 'panel-body', el('summary', '', path), code(text || "Empty log"));
      item.open = i === 0;
      return item;
    }));
    if (!data.logs.length) logs.append(el('div', 'panel-body', line("No run logs are available.")));
    if (data.steps.length) body.append(renderTrajectory(data.steps, data.liveTrajectory));
    else if (data.liveTrajectory) body.append(empty("Waiting for the agent to write a trajectory…"));
    if (data.process) body.append(renderProcess(data.process));
    body.append(el('div', 'columns execution-summary', steps, logs));
  } else if (tab === 1) {
    body.append(renderVerification(run, data));
  } else if (data.submissions.length) {
    body.append(...data.submissions.map(({name, text}) => panel(name, code(text))));
  } else {
    body.append(empty("No submission artifacts are available."));
  }
  main.replaceChildren(heading, metrics, tabbar, body);
  const filter = main.querySelector('.trace-filter');
  if (filter && filterValue !== undefined) {
    filter.value = filterValue;
    filter.dispatchEvent(new Event('input'));
    if (filterFocused) filter.focus({ preventScroll: true });
  }
  main.querySelectorAll('details').forEach((node, i) => { if (i < expanded.length) node.open = expanded[i]; });
  main.querySelectorAll(scrollers).forEach((node, i) => { if (offsets[i]) [node.scrollLeft, node.scrollTop] = offsets[i]; });
  const replacement = main.querySelector('video');
  if (replacement && replayState) replacement.addEventListener('loadedmetadata', () => {
    replacement.currentTime = replayState.time;
    if (!replayState.paused) replacement.play().catch(() => {});
  }, {once: true});
  const traceList = main.querySelector('.trace-list');
  if (traceList && data.liveTrajectory && followLive && !filter?.value) traceList.scrollTop = traceList.scrollHeight;
}
function elapsed(run) {
  return duration(run.started, run.finished ?? (run.status === 'running' ? new Date().toISOString() : null));
}

async function fetchDetail(run, id) {
  const headers = detailTag ? { 'If-None-Match': detailTag } : {};
  const response = await fetch('/api/run' + href(run).slice(1), { headers });
  if (response.status === 304) return false;
  if (!response.ok) throw new Error("Request failed (" + response.status + ')');
  const data = await response.json();
  if (id !== request) return false;
  detailTag = response.headers.get('ETag');
  activeData = data;
  return true;
}

async function selectRun(run) {
  const id = ++request;
  selected = run;
  if (run) {
    const path = [run.task, run.agent, run.model || null];
    for (let depth = 1; depth <= path.length; depth++) {
      directoryState.delete(JSON.stringify(path.slice(0, depth)));
    }
  }
  activeData = null;
  detailTag = null;
  tab = 0;
  selectedStep = 0;
  followLive = true;
  renderDirectory();
  if (!run) { main.replaceChildren(empty("No Harbor runs yet. Run an evaluation and refresh the directory.")); return; }
  renderRun();
  try {
    await fetchDetail(run, id);
    if (id !== request) return;
  } catch (error) {
    if (id !== request) return;
    activeData = { error: error.message };
  }
  renderRun();
}
function setDirectory(open) {
  $('sidebar').hidden = !open;
  $('directory').setAttribute('aria-expanded', String(open));
}
async function loadRuns(fromLocation = false) {
  const id = ++indexRequest;
  const next = await get('/api/runs');
  if (id !== indexRequest) return;
  const changed = JSON.stringify(next) !== JSON.stringify(runs);
  runs = next;
  if (changed) updateAgentFilter();
  const query = new URLSearchParams(location.search);
  const current = fromLocation
    ? runs.find(run => run.job === query.get('job') && run.trial === query.get('trial'))
    : selected && runs.find(run => href(run) === href(selected));
  if (!current || !selected || href(current) !== href(selected)) {
    if (selected || runs.length || fromLocation) await selectRun(current ?? runs[0]);
    return;
  }
  const changedRun = JSON.stringify(current) !== JSON.stringify(selected);
  selected = current;
  if (changed) renderDirectory();
  const runRequest = request;
  const changedDetail = activeData && await fetchDetail(current, runRequest);
  if (runRequest !== request) return;
  if (changedRun || changedDetail) renderRun(true);
  else if ($('run-elapsed')) $('run-elapsed').textContent = elapsed(current);
}

function updateAgentFilter() {
  const value = $('agent').value;
  $('agent').replaceChildren(...['', ...new Set(runs.map(run => run.agent))].map(agent => {
    const option = el('option', '', agent || "All agents");
    option.value = agent;
    return option;
  }));
  $('agent').value = [...$('agent').options].some(option => option.value === value) ? value : '';
}
function renderLeaderboard() {
  const rankedRuns = runs.filter(run => run.score_version &&
    !(run.task === 'nes-bench/mario-1-1' && run.score_version === 'legacy'));
  const overallRuns = rankedRuns.filter(run => run.score_version !== 'legacy');
  const groups = new Map();
  if (overallRuns.length) groups.set('__overall__', overallRuns);
  for (const [key, samples] of groupBy(rankedRuns, run => JSON.stringify([run.task, run.score_version]))) {
    groups.set(key, samples);
  }
  if (!groups.has(boardTask)) boardTask = [...groups.keys()][0] ?? null;
  const isOverall = boardTask === '__overall__';
  const records = groups.get(boardTask) ?? [];
  const valid = records.filter(run => run.status === 'done' && run.model && Number.isFinite(run.reward));

  let models;
  if (isOverall) {
    models = [...groupBy(valid, run => run.model)].map(([name, samples]) => {
      const byTask = [...groupBy(samples, run => run.task)].map(([task, taskRuns]) => ({
        task,
        runs: taskRuns,
        avg: taskRuns.reduce((total, run) => total + run.reward, 0) / taskRuns.length,
        passed: taskRuns.some(run => run.passed),
      })).sort((a, b) => a.task.localeCompare(b.task));
      return {
        name, samples, byTask,
        avg: byTask.reduce((total, item) => total + item.avg, 0) / byTask.length,
        cleared: byTask.filter(item => item.passed).length,
      };
    }).sort((a, b) => b.avg - a.avg || b.byTask.length - a.byTask.length || a.name.localeCompare(b.name));
  } else {
    models = [...groupBy(valid, run => run.model)].map(([name, samples]) => ({
      name, samples,
      avg: samples.reduce((total, run) => total + run.reward, 0) / samples.length,
      cleared: samples.filter(run => run.passed).length,
    })).sort((a, b) => b.avg - a.avg || a.name.localeCompare(b.name));
  }

  $('sidebar').hidden = false;
  $('sidebar').classList.add('board-sidebar');
  const refresh = el('button', '', "Refresh leaderboard");
  refresh.addEventListener('click', () => refreshPage());
  const choices = el('nav', 'board-choices');
  choices.setAttribute('aria-label', "Leaderboard task groups");
  for (const [group, samples] of groups) {
    const label = group === '__overall__' ? "All tasks · Overall" : samples[0].task;
    const sub = group === '__overall__'
      ? new Set(samples.map(run => run.task)).size + " tasks" + ' · ' + samples.length + " runs"
      : scoringLabel(samples[0].score_version) + ' · ' + samples.length + " runs";
    const button = el('button', 'board-choice', el('strong', '', label), line(sub));
    button.setAttribute('aria-pressed', String(group === boardTask));
    button.addEventListener('click', () => {
      boardTask = group;
      renderLeaderboard();
      $('sidebar').querySelector('[aria-pressed="true"]')?.focus();
    });
    choices.append(button);
  }
  $('sidebar').replaceChildren(el('div', 'sidebar-head', el('div', 'section-bar', el('h2', '', "Task groups"), refresh)), choices);

  const stats = el('div', 'metrics board-metrics', ...[
    ["Models evaluated", models.length], ["Scored runs", valid.length],
    [isOverall ? "Tasks evaluated" : "Passed runs", isOverall ? new Set(valid.map(run => run.task)).size : valid.filter(run => run.passed).length],
  ].map(([name, value]) => el('div', 'metric', line(name), el('strong', '', String(value)))));

  let rank = 0;
  const rows = models.map((model, index) => {
    if (index === 0 || model.avg !== models[index - 1].avg) rank = index + 1;
    const key = JSON.stringify([boardTask, model.name]);
    const items = isOverall
      ? model.byTask.map(entry => {
          const link = el('a', 'board-run', el('span', '', entry.task), el('span', 'quiet', reward(entry.avg)));
          link.href = href(entry.runs[0]);
          return link;
        })
      : model.samples.map(run => {
          const link = el('a', 'board-run', el('span', '', run.job), el('span', 'quiet', reward(run.reward)));
          link.href = href(run);
          return link;
        });
    const detail = el('details', 'board-model', el('summary', '', model.name), el('div', 'board-samples', ...items));
    detail.open = openModels.has(key);
    detail.querySelector('summary').addEventListener('click', () => {
      if (detail.open) openModels.delete(key);
      else openModels.add(key);
    });
    if (isOverall) {
      return el('tr', '', el('td', 'board-rank', String(rank)), el('td', 'board-model-cell', detail),
        el('td', 'board-score', reward(model.avg)),
        el('td', 'board-value', model.cleared + ' / ' + model.byTask.length),
        el('td', 'board-value', String(model.samples.length)));
    }
    return el('tr', '', el('td', 'board-rank', String(rank)), el('td', 'board-model-cell', detail),
      el('td', 'board-score', reward(model.avg)), el('td', 'board-value', String(model.cleared)),
      el('td', 'board-value', String(model.samples.length)));
  });
  if (!rows.length) {
    const cell = el('td', 'quiet', "No runs with a model and valid reward in this group yet.");
    cell.colSpan = 5;
    rows.push(el('tr', '', cell));
  }
  const columns = [
    "Rank",
    isOverall ? "Model / Tasks" : "Model / Runs",
    "Average reward",
    isOverall ? "Passed tasks" : "Passed runs",
    "Samples",
  ].map(label => {
    const th = el('th', '', label);
    th.scope = 'col';
    return th;
  });
  columns[2].setAttribute('aria-sort', 'descending');
  const table = el('table', 'board-table', el('thead', '', el('tr', '', ...columns)), el('tbody', '', ...rows));
  const title = isOverall
    ? "All tasks · Macro-average reward across evaluated tasks"
    : records.length ? records[0].task + ' · ' + scoringLabel(records[0].score_version) : "No task groups";
  const footnote = isOverall
    ? "Ranked by macro-average valid reward across evaluated tasks (each task weighted equally). Expand a model to see per-task averages."
    : "Ranked by mean valid reward within a task. Ties share a rank. Expand a model to see individual runs.";
  main.replaceChildren(el('header', 'board-heading', el('h1', '', "Leaderboard"), line(title)),
    stats, panel("Model results", el('div', 'table-wrap', table), el('div', 'panel-body', line(footnote))));
}

const updateCatalog = location.pathname === '/tasks'
  ? createCatalog(main, $('sidebar'), () => refreshPage())
  : null;

let refreshing = false;
async function refreshPage(fromLocation = false) {
  if (refreshing && !fromLocation) return;
  refreshing = true;
  try {
    if (updateCatalog) updateCatalog(await get('/api/tasks'));
    else if (location.pathname === '/leaderboard') {
      const next = await get('/api/runs');
      if (!main.querySelector('.board-heading') || JSON.stringify(next) !== JSON.stringify(runs)) {
        runs = next;
        renderLeaderboard();
      }
    } else await loadRuns(fromLocation);
    main.setAttribute('aria-busy', 'false');
  } catch (error) {
    const status = $('directory-message');
    if (status && location.pathname === '/') status.textContent = error.message;
    if (main.getAttribute('aria-busy') === 'true') {
      main.replaceChildren(empty(error.message));
      main.setAttribute('aria-busy', 'false');
    }
  } finally {
    refreshing = false;
  }
}

for (const anchor of document.querySelectorAll('.topbar nav a')) if (anchor.pathname === location.pathname) anchor.setAttribute('aria-current', 'page');
if (location.pathname === '/') {
  $('directory').hidden = false;
  setDirectory(!matchMedia('(max-width:760px)').matches);
  $('directory').addEventListener('click', () => setDirectory($('sidebar').hidden));
  $('refresh').addEventListener('click', () => refreshPage());
  for (const field of ['status', 'agent', 'search']) $(field).addEventListener('input', renderDirectory);
  addEventListener('popstate', () => refreshPage(true));
}
await refreshPage(true);
setInterval(() => { if (!document.hidden) void refreshPage(); }, 2500);
document.addEventListener('visibilitychange', () => { if (!document.hidden) void refreshPage(); });
