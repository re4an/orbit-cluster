'use strict'
const $ = (q) => document.querySelector(q)
const paths = {
  overview: 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  nodes:
    'M4 3h16q1 0 1 1v5q0 1-1 1H4q-1 0-1-1V4q0-1 1-1z M4 14h16q1 0 1 1v5q0 1-1 1H4q-1 0-1-1v-5q0-1 1-1z M7 6.5h.1 M7 17.5h.1',
  jobs: 'M12 3l10 5-10 5L2 8z M2 12l10 5 10-5 M2 16l10 5 10-5',
  activity: 'M2 12h5l3-9 4 18 3-9h5',
  book: 'M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14',
  settings:
    'M7 3l1 2 2-1 1-2h3l1 2 2 1 2-1 2 3-1 2 1 2 1 1-1 4-2 .5-1 2 .5 1.5-3 2-1.5-1-3 .3-1.5 1-3-2 .5-2-2-2-2-.5-1-4 2-1 1-2-1-2z M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0',
  plus: 'M5 12h14 M12 5v14',
  minus: 'M5 12h14',
  close: 'M5 5l14 14 M5 19L19 5',
  add: 'M13 19H4q-1 0-1-1v-4q0-1 1-1h9 M6 16h.2 M4 3h15q1 0 1 1v5H4q-1 0-1-1V4q0-1 1-1z M6 6h.2 M19 13v8 M15 17h8',
  arrow: 'M4 12h16m-6-6 6 6-6 6',
  right: 'M9 6l6 6-6 6',
  laptop: 'M4 16V5q0-1 1-1h14q1 0 1 1v11M1 17h22l-2 3H3z',
  cpu: 'M5 5h14v14H5z M9 9h6v6H9z M9 2v3m6-3v3 M9 19v3m6-3v3 M2 9h3m-3 6h3 M19 9h3m-3 6h3',
  ram: 'M2 6h20v11H2zM5 17v2m4-2v2m6-2v2m4-2v2 M6 10v3m4-3v3m4-3v3m4-3v3',
  bolt: 'M13 2 4 14h7l-1 8 10-13h-8z',
  rotate: 'M20 9a8 8 0 1 0 0 6 M20 4v5h-5',
  expand: 'M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6',
  shrink: 'M9 3v6H3m12-6v6h6M9 21v-6H3m12 6v-6h6',
  search: 'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0 M15 15l6 6',
  render:
    'M4 4h16q1 0 1 1v14q0 1-1 1H4q-1 0-1-1V5q0-1 1-1z M3 9h18 M10 4 7 9m10-5-3 5 M11 12l4 2.5-4 2.5z',
  digits:
    'M9 4a3 3 0 0 0-5 3 4 4 0 0 0-1 6 4 4 0 0 0 2 5 4 4 0 0 0 7 1V5a3 3 0 0 0-3-1z M15 4a3 3 0 0 1 5 3 4 4 0 0 1 1 6 4 4 0 0 1-2 5 4 4 0 0 1-7 1V5a3 3 0 0 1 3-1z M4 7q4 0 4 3m-3 8q0-4 3-4m12-7q-4 0-4 3m3 8q0-4-3-4',
  pi: 'M3 8q1-3 4-3h14 M9 5q0 13-4 15 M16 5q-3 19 4 13',
  play: 'M6 3l14 9-14 9z',
  pause: 'M7 4v16M17 4v16',
  done: 'M3 12l6 6L21 5',
}
function ic(name, size = 18) {
  return (
    '<svg class="ico" width="' +
    size +
    '" height="' +
    size +
    '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' +
    paths[name] +
    '"/></svg>'
  )
}
document
  .querySelectorAll('[data-icon]')
  .forEach((e) => (e.innerHTML = ic(e.dataset.icon, e.closest('.zoom') ? 15 : 17)))
const esc = (v) =>
  String(v).replace(
    /[&<>"']/g,
    (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c],
  )
const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1)
const purple = '#a283ff',
  green = '#43deb0',
  blue = '#62a8ff',
  amber = '#ffb36d',
  grey = '#8791aa'
const kinds = {
  render: {
    color: purple,
    name: 'Fractal animation',
    unit: 'frames',
    desc: 'Render a looping Julia set animation at 320 × 180. Each worker computes one frame per task.',
  },
  digits: {
    color: green,
    name: 'Digit recognition',
    unit: 'batches',
    desc: 'Classify noisy 5 × 7 synthetic digits using the bundled neural network. Each batch has 128 images.',
  },
  pi: {
    color: amber,
    name: 'Monte Carlo π',
    unit: 'batches',
    desc: 'Estimate π from random points inside a unit square. Each batch samples 150,000 points.',
  },
}
const pages = ['overview', 'nodes', 'jobs', 'activity']
const recording = window.orbitRecording
let state,
  page,
  modal = null,
  timer,
  frame = 0,
  playing = true,
  interval = 1000,
  reading = false
const map = topology($('canvas'), (name) => openModal('node', name))
const dot = (c) => '<i class="dot" style="color:' + c + '"></i>'
const badge = (n) => ' <span class="badge">' + n + '</span>'
const status = (s) =>
  '<span class="status" style="--tint:' +
  ({
    computing: purple,
    running: purple,
    completed: green,
    idle: green,
    paused: amber,
    queued: blue,
    cancelled: grey,
  }[s] || grey) +
  '">' +
  dot('inherit') +
  cap(s) +
  '</span>'
const btn = (cmd, text, icon = '', primary = '', id = '') =>
  '<button class="' +
  primary +
  '" data-cmd="' +
  cmd +
  '" data-id="' +
  esc(id) +
  '">' +
  (icon ? ic(icon, 16) : '') +
  text +
  '</button>'
const track = (n, c) =>
  '<span class="track" style="--tint:' + c + '"><i style="width:' + n + '%"></i></span>'
const fmt = (n) => (n == null ? '—' : Math.round(n * 10) / 10 + '%')
const timestamp = (n) =>
  new Date(n * 1000).toLocaleTimeString([], {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  })
const elapsed = (n) =>
  n < 60 ? Math.floor(n) + 's' : Math.floor(n / 60) + 'm ' + Math.floor(n % 60) + 's'
const count = (n, word) => n + ' ' + word + (n === 1 ? '' : 's')
const nodeState = (n) => (n.online ? (n.job ? 'computing' : 'idle') : 'offline')
const findJob = (id) => state.jobs.find((j) => j.id === Number(id))
function notify(s) {
  const e = $('#toast')
  e.textContent = s
  e.hidden = false
  clearTimeout(timer)
  timer = setTimeout(() => (e.hidden = true), 3200)
}
function navigate() {
  page = location.hash.slice(1)
  if (!pages.includes(page)) page = 'overview'
  $('#nav').innerHTML = pages
    .map(
      (p) =>
        '<a href="#' +
        p +
        '" class="' +
        (page === p ? 'active' : '') +
        '">' +
        ic(p, 17) +
        cap(p) +
        '</a>',
    )
    .join('')
  $('h1').textContent = {
    overview: 'Cluster overview',
    nodes: 'Worker nodes',
    jobs: 'Jobs',
    activity: 'Activity log',
  }[page]
  document.title = 'Orbit · ' + $('h1').textContent
  $('#overview').hidden = page !== 'overview'
  $('.search').hidden = $('#filter').hidden = page === 'overview'
  $('#all').hidden = page !== 'overview'
  $('#search').value = ''
  $('#search').placeholder = 'Search ' + page
  const options = {
    overview: [],
    nodes: ['computing', 'idle', 'offline'],
    jobs: ['running', 'queued', 'paused', 'completed', 'cancelled'],
    activity: ['node', 'job', 'done', 'retry', 'system'],
  }
  $('#filter').innerHTML =
    '<option value="">All ' +
    (page === 'activity' ? 'events' : 'statuses') +
    '</option>' +
    options[page].map((v) => '<option value="' + v + '">' + cap(v) + '</option>').join('')
  if (state) render()
  window.scrollTo(0, 0)
}
window.onhashchange = navigate
function spark(key, color) {
  const data = state.history
    .slice(-40)
    .map((m) => m[key])
    .filter((v) => v != null)
  if (data.length < 2) return ''
  const min = Math.min(...data),
    max = Math.max(...data)
  const pad = Math.max((max - min) * 0.15, key === 'ram' ? 0.25 : 1)
  const lo = Math.max(0, min - pad),
    hi = max + pad
  const points = data.map((v, i) => [
    (i * 126) / (data.length - 1),
    34 - (31 * (v - lo)) / (hi - lo),
  ])
  let path = 'M' + points[0]
  for (let i = 1; i < points.length; i++) {
    const [x, y] = points[i],
      [x0, y0] = points[i - 1]
    path += ' C' + [(x + x0) / 2, y0, (x + x0) / 2, y, x, y]
  }
  return (
    '<svg class="spark" viewBox="0 0 126 38" preserveAspectRatio="none" aria-hidden="true"><defs><linearGradient id="g' +
    key +
    '" x1="0" x2="0" y1="0" y2="1"><stop stop-color="' +
    color +
    '" stop-opacity=".3"/><stop offset="1" stop-color="' +
    color +
    '" stop-opacity="0"/></linearGradient></defs><path d="' +
    path +
    ' L126,38 L0,38Z" fill="url(#g' +
    key +
    ')"/><path d="' +
    path +
    '" fill="none" stroke="' +
    color +
    '" stroke-width="1.8" vector-effect="non-scaling-stroke"/></svg>'
  )
}
function stats() {
  const latest = state.history.at(-1)
  const total = state.nodes.length,
    online = state.nodes.filter((n) => n.online).length,
    busy = state.nodes.filter((n) => n.job).length
  const metrics = [
    [
      'online',
      'Online nodes',
      'nodes',
      purple,
      online,
      '/ ' + total,
      'Connected processes / known workers',
    ],
    ['cpu', 'CPU usage', 'cpu', green, latest.cpu, '%', 'Mean system CPU across reporting workers'],
    [
      'ram',
      'Memory usage',
      'ram',
      blue,
      latest.ram,
      '%',
      'Mean system RAM across reporting workers',
    ],
    [
      'rate',
      'Throughput',
      'bolt',
      amber,
      latest.rate,
      'tasks/s',
      'Tasks committed over the last 5 seconds, divided by 5',
    ],
  ]
  $('.metrics').innerHTML = metrics
    .map(
      ([key, name, icon, color, value, unit, title]) =>
        '<div class="panel metric" style="--tint:' +
        color +
        '" title="' +
        title +
        '"><div class="label">' +
        ic(icon, 18) +
        name +
        '</div><div class="stat"><div><span class="big">' +
        (value ?? '—') +
        '</span><span class="unit">' +
        (value == null ? '' : unit) +
        '</span></div>' +
        spark(key, color) +
        '</div></div>',
    )
    .join('')
  $('#legend').innerHTML = [
    [purple, 'Computing', busy],
    [green, 'Idle', online - busy],
    [grey, 'Offline', total - online],
  ]
    .map(([color, name, n]) => '<span>' + dot(color) + name + ' <strong>' + n + '</strong></span>')
    .join('')
}
function jobCard(j, detail = false) {
  const k = kinds[j.kind],
    pct = (j.done / j.total) * 100
  const tag = detail ? 'div' : 'button'
  return (
    '<' +
    tag +
    ' class="job" style="--tint:' +
    k.color +
    '" ' +
    (detail ? '' : 'data-cmd="job" data-id="' + j.id + '"') +
    '><div class="row"><div class="jicon">' +
    ic(j.kind, 20) +
    '</div><div><span class="jobname">' +
    esc(j.name) +
    '</span><div class="sub">' +
    (j.busy ? count(j.busy, 'node') + ' · ' : '') +
    cap(j.state) +
    '</div></div><strong>' +
    Math.floor(pct) +
    '%</strong></div>' +
    track(pct, k.color) +
    '<div class="jobmeta"><span>' +
    j.done +
    ' / ' +
    j.total +
    ' ' +
    k.unit +
    '</span><span>' +
    elapsed((j.finished || state.now) - j.created) +
    '</span></div></' +
    tag +
    '>'
  )
}
function jobs() {
  let shown = state.jobs.filter((j) => !j.finished)
  $('#jobtitle').innerHTML = shown.length ? 'Active jobs' + badge(shown.length) : 'Recent jobs'
  if (!shown.length) shown = state.jobs
  $('#queue').innerHTML =
    shown
      .slice(0, 3)
      .map((j) => jobCard(j))
      .join('') ||
    '<div class="empty">' +
      ic('jobs', 30) +
      '<p>Submit a job to put your workers to use.</p>' +
      btn('new', 'New job', 'plus') +
      '</div>'
}
function updateTable() {
  if (!state) return
  const filter = $('#filter').value,
    term = $('#search').value.toLowerCase()
  const ok = (s, v) => (!filter || filter === s) && v.toLowerCase().includes(term)
  const meter = (n, col) =>
    n == null ? '—' : '<div class="row">' + track(n, col) + fmt(n) + '</div>'
  const jobLabel = (j) =>
    j
      ? '<div class="row" style="--tint:' +
        kinds[j.kind].color +
        '">' +
        ic(j.kind, 16) +
        '<span class="cut">' +
        esc(j.name) +
        '</span></div>'
      : '—'
  const right = ic('right', 15)
  let head,
    rows = [],
    title
  if (page === 'nodes' || page === 'overview') {
    const list = state.nodes.filter((n) =>
      ok(nodeState(n), n.name + ' ' + n.system + ' ' + (findJob(n.job)?.name || '')),
    )
    title = (page === 'nodes' ? 'All nodes' : 'Worker nodes') + badge(list.length)
    head = ['Node', 'Status', 'CPU', 'Memory', 'Current job', 'Tasks done', '']
    if (page === 'nodes') head.splice(4, 0, 'GPU')
    for (const n of list.slice(0, page === 'nodes' ? list.length : 6)) {
      const data = [
        '<div class="row"><span class="nicon">' +
          ic('laptop', 17) +
          '</span>' +
          esc(n.name) +
          '</div>',
        status(nodeState(n)),
        meter(n.online ? n.cpu : null, green),
        meter(n.online ? n.ram : null, blue),
        jobLabel(findJob(n.job)),
        n.completed,
        right,
      ]
      if (page === 'nodes') data.splice(4, 0, n.online ? fmt(n.gpu) : '—')
      rows.push(['node', n.name, data])
    }
  } else if (page === 'jobs') {
    head = ['Job', 'Status', 'Progress', 'Tasks', 'Nodes', 'Retries', 'Duration', '']
    for (const j of state.jobs.filter((j) => ok(j.state, j.name + ' ' + j.kind + ' ' + j.id))) {
      rows.push([
        'job',
        j.id,
        [
          jobLabel(j),
          status(j.state),
          meter(Math.floor((j.done * 100) / j.total), kinds[j.kind].color),
          j.done + ' / ' + j.total,
          j.busy,
          j.retries,
          elapsed((j.finished || state.now) - j.created),
          right,
        ],
      ])
    }
    title = 'All jobs' + badge(rows.length)
  } else {
    head = ['Time', 'Type', 'Event', '']
    for (const ev of state.events.filter((e) => ok(e.kind, e.message))) {
      rows.push([
        '',
        '',
        [
          timestamp(ev.time),
          '<span class="row">' +
            dot({ retry: amber, node: blue, done: green, job: purple }[ev.kind] || grey) +
            cap(ev.kind) +
            '</span>',
          esc(ev.message),
          '',
        ],
      ])
    }
    title = 'Session events' + badge(rows.length)
  }
  $('#tabletitle').innerHTML = title
  const holder = $('#table'),
    focused = holder.contains(document.activeElement) ? document.activeElement.dataset.id : null
  holder.innerHTML = rows.length
    ? '<table><thead><tr>' +
      head.map((h) => '<th>' + h + '</th>').join('') +
      '</tr></thead><tbody>' +
      rows
        .map(
          ([cmd, id, data]) =>
            '<tr ' +
            (cmd ? 'tabindex="0" data-cmd="' + cmd + '" data-id="' + esc(id) + '"' : '') +
            '>' +
            data.map((s) => '<td>' + s + '</td>').join('') +
            '</tr>',
        )
        .join('') +
      '</tbody></table>'
    : '<div class="empty">' +
      (filter || term
        ? 'No matching results.'
        : page === 'jobs'
          ? 'No jobs submitted.'
          : 'Waiting for workers to connect.') +
      '</div>'
  if (focused)
    holder.querySelector('[data-id="' + CSS.escape(focused) + '"]')?.focus({ preventScroll: true })
}
function render() {
  $('#connection').innerHTML = dot(green) + (recording ? 'Recorded run' : 'Connected')
  const mode = recording ? 'Replay' : state.demo ? 'Local demo' : 'LAN cluster'
  $('#mode').innerHTML = ic('laptop', 14) + mode
  const actions = recording
    ? btn('restart', 'Restart', 'rotate') +
      btn('playback', playing ? 'Pause' : 'Play', playing ? 'pause' : 'play', 'primary')
    : btn('addnode', 'Add node', 'add') + btn('new', 'New job', 'plus', 'primary')
  if ($('#actions').dataset.last !== actions) {
    $('#actions').innerHTML = actions
    $('#actions').dataset.last = actions
  }
  if (page === 'overview') {
    stats()
    map.update(state.nodes)
    jobs()
  }
  updateTable()
  $('#clock').textContent = (recording ? 'Recorded at ' : 'Updated ') + timestamp(state.now)
  if (modal?.type === 'node' || modal?.type === 'job') refreshDetail()
}
function show(title, html) {
  $('#modalTitle').textContent = title
  $('#body').innerHTML = html
  if (!$('dialog').open) $('dialog').showModal()
}
const detail = (k, v) =>
  '<div class="detail"><span>' + k + '</span><span>' + esc(v) + '</span></div>'
function refreshDetail() {
  const { type, id } = modal
  let title, body
  if (type === 'node') {
    const n = state.nodes.find((n) => n.name === id)
    if (!n) return closeModal()
    title = n.name
    body =
      detail('Status', cap(nodeState(n))) +
      detail('Operating system', n.system === 'Darwin' ? 'macOS' : n.system) +
      detail('Current job', findJob(n.job)?.name || '—') +
      detail('Completed tasks', n.completed) +
      detail('Mean task time', n.avg ? n.avg.toFixed(2) + ' s' : '—') +
      detail('System CPU', n.online ? fmt(n.cpu) : '—') +
      detail('System RAM', n.online ? fmt(n.ram) : '—') +
      detail('NVIDIA GPU', n.online ? fmt(n.gpu) : '—') +
      detail('Logical CPUs', n.cores ?? '—') +
      detail('Installed memory', n.memory ? n.memory + ' GiB' : '—')
    if (state.demo)
      body +=
        '<p class="sub">Local processes share one computer. System readings describe the same host.</p>'
    if (state.demo && !recording)
      body +=
        '<div class="buttons">' +
        (n.online
          ? btn('stop', 'Disconnect worker', '', 'danger', id)
          : btn('start', 'Restart worker', 'rotate', 'primary', id)) +
        '</div>'
  } else {
    const j = findJob(id)
    if (!j) return closeModal()
    title = 'Job #' + j.id
    body =
      jobCard(j, true) +
      detail('Workload', kinds[j.kind].name) +
      detail('Reassigned tasks', j.retries) +
      detail('Submitted', timestamp(j.created))
    if (j.result) {
      const r = j.result
      if (j.kind === 'pi')
        body +=
          detail('Estimate of π', r.pi.toFixed(8)) +
          detail('Samples', r.samples.toLocaleString()) +
          detail('Absolute error', r.absolute_error.toFixed(8))
      if (j.kind === 'digits')
        body +=
          detail('Synthetic images', r.images.toLocaleString()) +
          detail('Classification accuracy', (r.accuracy * 100).toFixed(2) + '%')
      if (j.kind === 'render')
        body += detail('Animation', r.frames + ' frames · 10 fps') + '<div id="media"></div>'
    }
    if (!recording) {
      const download = (file, label) =>
        '<a href="/api/jobs/' + j.id + '/' + file + '" class="btn" download>' + label + '</a>'
      body += '<div class="buttons">'
      if (!j.finished) {
        body +=
          (j.state === 'paused'
            ? btn('resume', 'Resume', 'play', 'primary', id)
            : btn('pause', 'Pause', 'pause', '', id)) +
          btn('confirm', 'Cancel job', '', 'danger', id)
      } else {
        if (j.kind === 'render' && j.result) {
          body += download('output.gif', 'GIF')
          if (state.mp4) body += download('output.mp4', 'MP4')
        }
        if (j.result) body += download('report.json', 'JSON report')
        body += btn('again', 'Run again', 'rotate', 'primary', id)
      }
      body += '</div>'
    }
  }
  const old = $('#preview'),
    focus = $('dialog [data-cmd]:focus')?.dataset.cmd
  if ($('#body').dataset.last !== body) {
    show(title, body)
    $('#body').dataset.last = body
    if ($('#media') && (!recording || window.previewImage)) {
      const image = old || new Image()
      if (!old) {
        image.src = window.previewImage || '/api/jobs/' + Number(id) + '/preview.gif'
        image.id = 'preview'
        image.alt = 'Sample frames from the animation'
      }
      $('#media').append(image)
    }
    if (focus) $('dialog [data-cmd="' + focus + '"]')?.focus({ preventScroll: true })
  }
}
function openModal(type, id) {
  if (!state) return
  modal = { type, id }
  $('#body').dataset.last = ''
  if (type === 'node' || type === 'job') return refreshDetail()
  if (type === 'new') {
    show(
      'New job',
      '<form><label class="field">Workload<select id="kind">' +
        Object.keys(kinds)
          .map((k) => '<option value="' + k + '">' + kinds[k].name + '</option>')
          .join('') +
        '</select></label><p id="help" class="sub"></p><label class="field">Job name<input type="text" maxlength="48" id="name"></label><label class="field">Number of tasks<input type="number" required min="1" max="900" id="tasks" value="60"></label><p id="size" class="sub"></p><div class="buttons"><button class="primary" type="submit">Submit job</button></div></form>',
    )
    const size = () => {
      const n = +$('#tasks').value
      $('#size').textContent = {
        render: n / 10 + ' seconds of animation',
        digits: (n * 128).toLocaleString() + ' synthetic images',
        pi: (n * 150000).toLocaleString() + ' samples',
      }[$('#kind').value]
    }
    $('#kind').onchange = () => {
      const k = kinds[$('#kind').value]
      $('#help').textContent = k.desc
      $('#name').placeholder = k.name
      size()
    }
    $('#kind').onchange()
    $('#tasks').oninput = size
    $('form').onsubmit = (e) => {
      e.preventDefault()
      post(
        'jobs',
        {
          name: $('#name').value.trim() || $('#name').placeholder,
          kind: $('#kind').value,
          total: +$('#tasks').value,
        },
        'Job submitted',
      )
    }
  } else if (type === 'confirm') {
    show(
      'Cancel job?',
      '<p>This permanently discards the partial results for job #' +
        Number(id) +
        '.</p><div class="buttons">' +
        btn('close', 'Keep job') +
        btn('cancel', 'Cancel job', '', 'danger', id) +
        '</div>',
    )
  } else if (type === 'addnode') {
    show(
      'Add node',
      state.demo
        ? '<h3>Local worker</h3><p>Launch one more Python process on this computer. The local demo supports up to 32 workers.</p><div class="buttons">' +
            btn('add', 'Launch worker', 'plus', 'primary') +
            '</div><h3>Connect other laptops</h3><p>Start a separate LAN cluster with the host command in the quick guide.</p><div class="buttons">' +
            btn('guide', 'Quick guide', 'book') +
            '</div>'
        : joinHelp(),
    )
  } else if (type === 'settings') {
    show(
      'Cluster settings',
      detail('Mode', recording ? 'Recorded demo' : state.demo ? 'Local demo' : 'Private LAN') +
        detail('Worker transport', state.demo ? 'Loopback TCP' : 'Pinned TLS') +
        detail('Worker port', state.workerPort) +
        detail('Task timeout', '20 seconds') +
        detail('Scheduler', 'Round robin across jobs') +
        (recording
          ? ''
          : '<label class="field">Refresh interval<select id="speed">' +
            [500, 1000, 2000, 5000]
              .map(
                (i) =>
                  '<option value="' +
                  i +
                  '" ' +
                  (interval === i ? 'selected' : '') +
                  '>' +
                  i / 1000 +
                  ' s</option>',
              )
              .join('') +
            '</select></label>') +
        '<div class="buttons">' +
        btn('guide', 'Quick guide', 'book') +
        '</div>',
    )
    if ($('#speed'))
      $('#speed').onchange = () => {
        interval = +$('#speed').value
      }
  } else if (type === 'guide') {
    show(
      'Quick guide',
      (recording
        ? '<h3>Recorded demo</h3><p>This is a read-only capture of 20 local workers. Scrub through the run or inspect jobs, nodes and the activity log. Use the source package to submit jobs.</p>'
        : '') +
        '<h3>Explore the cluster</h3><p>Drag the map to rotate it. Select a laptop for details. In the local demo, disconnect a busy worker and check Activity to see its task reassigned.</p><h3>Local demo</h3><code class="code">python run.py demo</code><p>Starts 20 local processes with a short delay per task. Export results before closing the temporary demo.</p><h3>Host a LAN cluster</h3><code class="code">python run.py host</code>' +
        joinHelp() +
        '<h3>Reading the charts</h3><p>CPU and memory show system averages. Throughput counts completed tasks over the last five seconds. Sparklines show up to 40 readings. A dash means no measurement.</p>',
    )
  }
}
function joinHelp() {
  return '<h3>Join from another laptop</h3><p>On the same trusted network, open the shared project folder and run</p><code class="code">python run.py join --name node-01</code><p>Use a different name on each laptop. Paste the private code from the host terminal at the prompt. If discovery fails, add <b>--host</b> and the coordinator’s LAN address. Keep the code private.</p>'
}
function closeModal() {
  modal = null
  $('dialog').close()
}
$('dialog').onclose = () => {
  modal = null
}
$('dialog').onclick = (e) => {
  if (e.target === $('dialog')) closeModal()
}
let posting = false
async function post(endpoint, data, message) {
  if (recording || posting) return
  posting = true
  try {
    const r = await fetch('/api/' + endpoint, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-Orbit': 'console' },
      body: JSON.stringify(data),
    })
    const reply = await r.json()
    if (!r.ok) throw Error(reply.error)
    closeModal()
    notify(message)
    await poll()
  } catch (e) {
    if ($('dialog').open) {
      $('#body .error')?.remove()
      const p = document.createElement('p')
      p.className = 'error'
      p.style.color = 'var(--red)'
      p.textContent = e.message
      $('#body').append(p)
    } else notify(e.message)
  } finally {
    posting = false
  }
}
function command(cmd, id) {
  if (['rotate', 'reset', 'plus', 'minus'].includes(cmd)) return map.control(cmd)
  if (cmd === 'expand') {
    const on = $('.map').classList.toggle('expanded')
    const button = $('[data-cmd=expand]')
    button.innerHTML = ic(on ? 'shrink' : 'expand', 17)
    button.title = on ? 'Restore topology' : 'Expand topology'
    button.setAttribute('aria-label', button.title)
    return
  }
  if (cmd === 'close') return closeModal()
  if (['pause', 'resume', 'cancel'].includes(cmd))
    return post('control', { id: +id, action: cmd }, 'Job updated')
  if (['add', 'start', 'stop'].includes(cmd))
    return post(
      'local',
      { name: id, action: cmd },
      cmd === 'stop' ? 'Worker stopped' : 'Starting worker…',
    )
  if (cmd === 'again') {
    const j = findJob(id)
    return post('jobs', { kind: j.kind, total: j.total, name: j.name }, 'Job submitted')
  }
  if (cmd === 'restart' || cmd === 'playback') {
    if (cmd === 'restart' || frame === recording.length - 1) {
      frame = 0
      playing = true
    } else playing = !playing
    return replay()
  }
  openModal(cmd, id)
}
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-cmd]')
  if (b) command(b.dataset.cmd, b.dataset.id)
})
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && !$('dialog').open && $('.expanded')) command('expand')
  if (e.target.matches('tr[data-cmd]') && e.key === 'Enter') e.target.click()
})
$('#search').oninput = updateTable
$('#filter').onchange = updateTable
async function poll() {
  if (reading) return
  reading = true
  try {
    const r = await fetch('/api/state', { signal: AbortSignal.timeout(5000) })
    if (!r.ok) throw Error()
    state = await r.json()
    $('#notice').hidden = true
    render()
  } catch (e) {
    $('#connection').innerHTML = dot(amber) + 'Reconnecting'
    $('#notice').textContent = 'Waiting for the coordinator. Last readings may be out of date.'
    $('#notice').hidden = false
    if (!(e instanceof TypeError || e instanceof DOMException)) console.error(e)
  } finally {
    reading = false
  }
}
function replay() {
  state = recording[frame]
  if (frame === recording.length - 1) playing = false
  $('#seek').value = frame
  $('#pos').textContent =
    elapsed(state.now - recording[0].now) + ' / ' + elapsed(recording.at(-1).now - recording[0].now)
  render()
}
navigate()
if (recording) {
  $('#timeline').hidden = false
  $('#timeline').innerHTML =
    '<label for="seek">20 local workers · Read-only replay</label><input id="seek" type="range" min="0" max="' +
    (recording.length - 1) +
    '"><span id="pos"></span>'
  $('#seek').oninput = (e) => {
    frame = +e.target.value
    playing = false
    replay()
  }
  replay()
  setInterval(() => {
    if (playing && frame < recording.length - 1) {
      frame++
      replay()
    }
  }, 1000)
} else {
  async function run() {
    await poll()
    setTimeout(run, interval)
  }
  run()
}
