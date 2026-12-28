// Orthographic projection of a small 3D scene. Local geometry is in x, up, depth.
function topology(canvas, select) {
  const ctx = canvas.getContext('2d')
  const tooltip = document.querySelector('#tooltip')
  const tau = Math.PI * 2
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches
  let nodes = [],
    rotation = 0,
    tilt = 0,
    zoom = 1,
    auto = false,
    drag = null,
    hover = '',
    hits = []
  let width,
    height,
    scale,
    pitch,
    x0,
    y0,
    last = 0,
    dirty = true
  function line(ps, stroke, w, fill, closed = true) {
    ctx.beginPath()
    for (const [x, y] of ps) ctx.lineTo(x, y)
    if (closed) ctx.closePath()
    if (fill) {
      ctx.fillStyle = fill
      ctx.fill()
    }
    if (stroke) {
      ctx.lineWidth = w
      ctx.strokeStyle = stroke
      ctx.stroke()
    }
  }
  function gradient(x, y, u, v, ...colors) {
    const g = ctx.createLinearGradient(x, y, u, v)
    colors.forEach((c, i) => g.addColorStop(i / (colors.length - 1), c))
    return g
  }
  function glow(x, y, r, color) {
    const g = ctx.createRadialGradient(x, y, 0, x, y, r)
    g.addColorStop(0, color)
    g.addColorStop(1, 'transparent')
    ctx.fillStyle = g
    ctx.fillRect(x - r, y - r, 2 * r, 2 * r)
  }
  function dot(x, y, r, color) {
    ctx.fillStyle = color
    ctx.beginPath()
    ctx.arc(x, y, r, 0, tau)
    ctx.fill()
  }
  function coord(x, z, h = 0) {
    return [x0 + x * scale, y0 + (pitch * z - h * Math.sqrt(1 - pitch * pitch)) * scale]
  }
  function laptop(node) {
    const { x, z, status, n } = node
    const [u, v] = coord(x, z)
    const yaw = 0.48 * Math.tanh(x / 130)
    const s = scale * (n.name === hover ? 1.22 : 1) * (nodes.length > 36 ? 0.69 : 1)
    const sin = Math.sin(yaw),
      cos = Math.cos(yaw)
    const tint = status === 'busy' ? '#b99bff' : status === 'idle' ? '#52e8c5' : '#8992a6'
    ctx.save()
    ctx.translate(u, v)
    ctx.scale(s, s)
    if (status === 'offline') ctx.globalAlpha = 0.5
    const p = (x, h, z) => [
      cos * x - sin * z,
      pitch * (sin * x + cos * z) - Math.sqrt(1 - pitch * pitch) * h,
    ]
    function rect(x1, x2, z1, z2, h, fill, edge, weight = 0.65) {
      line([p(x1, h, z1), p(x2, h, z1), p(x2, h, z2), p(x1, h, z2)], edge, weight, fill)
    }
    function screen(x1, x2, h1, h2, fill, edge, weight = 0.7) {
      const a = (x, h) => p(x, h, -11 - h * 0.16)
      line([a(x1, h1), a(x2, h1), a(x2, h2), a(x1, h2)], edge, weight, fill)
    }
    ctx.save()
    ctx.scale(1, 0.45)
    glow(0, 8, 46, '#00000ddd')
    ctx.restore()
    if (status === 'busy') glow(0, -11, 43, '#7c50ff40')
    if (n.name === hover) glow(0, -11, 52, '#a392ff8a')
    const body = gradient(-23, 0, 24, 5, '#666f97', '#b5bddc', '#6c769f')
    rect(-23, 23, -12, 19, 0, '#454c72', '#858ab7')
    line([p(-23, 0, 19), p(23, 0, 19), p(23, 2.5, 19), p(-23, 2.5, 19)], '#a9afcf', 0.45, '#6f789d')
    rect(-23, 23, -12, 19, 2.5, body, '#dbdfff')
    rect(-20, 20, -7, 9, 2.8, '#16182e', '#4a4f70')
    for (let r = -5; r < 9; r += 4)
      for (let k = -19; k < 19; k += 4) rect(k, k + 3, r, r + 2.8, 2.95, '#414566')
    rect(-6, 6, 10, 16, 2.9, '#878db2', '#c1c8e4', 0.45)
    screen(
      -22,
      22,
      3,
      32,
      gradient(-23, -30, 19, 0, '#767fac', '#343951', '#626991'),
      '#b5bbdc',
      0.9,
    )
    screen(-20.5, 20.5, 4, 30.7, '#090c1b', '#171c32')
    const lcd =
      status === 'busy'
        ? ['#261754', '#4531ae', '#8565ff']
        : status === 'idle'
          ? ['#0d263b', '#105163', '#269b93']
          : ['#151720', '#2c3347', '#484e59']
    screen(-19, 19, 5.3, 29, gradient(-4, -34, 6, -5, ...lcd))
    // Terminal glyph on the illuminated lid.
    line([p(-6, 21, -14.4), p(-2, 17, -13.7), p(-6, 13, -13.1)], '#ece9ff', 1.55, null, false)
    line([p(0, 13, -13), p(6, 13, -13)], '#ece9ff', 1.55, null, false)
    const [lx, ly] = p(17, 1, 19)
    dot(lx, ly, 1.15, status === 'offline' ? tint : '#72ffd5')
    ctx.restore()
    hits.push({ x: u, y: v - 13 * s, r: Math.max(12, 28 * s), n })
  }
  function core(t) {
    ctx.save()
    ctx.translate(x0, y0 + 10 * scale)
    ctx.scale(scale, scale)
    glow(0, -24, 120, '#7651ff87')
    ctx.save()
    ctx.scale(1, 0.47)
    glow(0, 0, 99, '#7447ffae')
    for (let k = 0; k < 3; k++) {
      ctx.strokeStyle = ['#b69cffaa', '#9379f863', '#9a87ff30'][k]
      ctx.lineWidth = 1
      ctx.beginPath()
      ctx.arc(0, 0, 67 + k * 11, 0, tau)
      ctx.stroke()
    }
    ctx.restore()
    const face = (h, d, high) => {
      const l = [-53, -h],
        a = [0, -h + 24],
        b = [53, -h],
        c = [0, -h - 24]
      const low = ([x, y]) => [x, y + d]
      line(
        [l, a, low(a), low(l)],
        '#b5a3ff',
        0.85,
        gradient(-53, 0, 0, 0, '#6b42da', '#9c76ff', '#754af1'),
      )
      line(
        [a, b, low(b), low(a)],
        '#a58aff',
        0.85,
        gradient(0, 0, 53, 0, '#372584', '#542ad0', '#7251eb'),
      )
      line(
        [l, c, b, a],
        '#dacbff',
        1.25,
        gradient(-31, -h - 25, 28, -h + 24, '#d2bbff', '#a07cff', '#6943e3'),
      )
      ctx.shadowColor = '#a688ff'
      ctx.shadowBlur = high ? 9 : 6
      line([low(l), low(a), low(b)], '#d4caff', 1.5, null, false)
      if (!high) for (let i = 0; i < 3; i++) dot(34 + i * 4, -h + 15 - i * 1.8, 1, '#e3dbff')
      ctx.shadowBlur = 0
    }
    face(15, 11, false)
    face(32, 11, false)
    face(49, 12, true)
    ctx.save()
    ctx.translate(0, -49)
    ctx.scale(1, 0.48)
    ctx.rotate(0.64)
    ctx.strokeStyle = '#f6f1ff'
    ctx.lineWidth = 3.1
    for (const r of [9, 15]) {
      ctx.beginPath()
      ctx.ellipse(0, 0, r, 23, 0, 0, tau)
      ctx.stroke()
    }
    ctx.restore()
    ctx.restore()
  }
  function draw(t) {
    const dpr = Math.min(window.devicePixelRatio || 1, 2)
    width = canvas.clientWidth
    height = canvas.clientHeight
    if (!width || !height) return
    if (canvas.width !== Math.round(width * dpr) || canvas.height !== Math.round(height * dpr)) {
      canvas.width = Math.round(width * dpr)
      canvas.height = Math.round(height * dpr)
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    ctx.clearRect(0, 0, width, height)
    ctx.lineJoin = 'round'
    ctx.lineCap = 'round'
    const mobile = width < 480
    x0 = width / 2
    y0 = height * 0.5 + 13
    scale = Math.min(width / 753, (height - 100) / 342) * zoom
    pitch = Math.min(0.72, Math.max(0.31, (height - 145) / ((652 * scale) / zoom) + tilt))
    hits = []
    // A perspective-free dot field behind the network.
    for (let i = 0; i < height; i += 18)
      for (let j = i % 36 ? 9 : 0; j < width; j += 18) {
        const opacity = Math.max(0, 0.22 - 0.16 * ((j - x0) / x0) ** 2 - 0.3 * ((i - y0) / y0) ** 2)
        if (opacity > 0) dot(j, i, 0.83, 'rgba(132,135,195,' + opacity + ')')
      }
    const list = []
    let left = nodes.length,
      offset = 0
    const rings = left < 11 ? 1 : left < 29 ? 2 : Math.ceil(Math.sqrt(left / 5))
    for (let ring = 0; ring < rings; ring++) {
      let radius = rings === 1 ? 260 : 168 + (ring * 155) / (rings - 1)
      if (rings > 2) radius = 110 + (ring * 225) / (rings - 1)
      const count =
        ring === rings - 1
          ? left
          : Math.round((left * (ring + 2)) / (((rings - ring) * (ring + rings + 3)) / 2))
      for (let i = 0; i < count; i++) {
        const n = nodes[offset++]
        const status = n.online ? (n.job ? 'busy' : 'idle') : 'offline'
        const a = rotation + (tau * (i + (ring % 2 ? 0.5 : 0))) / count
        const x = radius * Math.cos(a),
          z = radius * Math.sin(a)
        const [u, v] = coord(x, z)
        const col =
          status === 'busy' ? '157,128,255' : status === 'idle' ? '63,219,179' : '117,126,155'
        const theta = Math.atan2(v - y0, u - x0)
        const bend = (ring % 2 ? -1 : 1) * Math.min(22, Math.hypot(u - x0, v - y0) * 0.11)
        const cx = (x0 + u) / 2 - Math.sin(theta) * bend,
          cy = (y0 + v) / 2 + Math.cos(theta) * bend
        ctx.beginPath()
        ctx.moveTo(x0, y0)
        ctx.quadraticCurveTo(cx, cy, u, v)
        ctx.lineWidth = mobile ? 0.8 : 1.15
        ctx.strokeStyle = 'rgba(' + col + ',' + (status === 'busy' ? 0.6 : 0.31) + ')'
        if (status !== 'busy') ctx.setLineDash([4, 4])
        ctx.stroke()
        ctx.setLineDash([])
        if (status === 'busy') {
          const k = ((reduce ? 0 : t / (2300 + (offset % 3) * 470)) + offset * 0.291) % 1
          const a = 1 - k,
            px = x0 * a * a + 2 * k * a * cx + u * k * k,
            py = y0 * a * a + 2 * k * a * cy + v * k * k
          glow(px, py, 10 * scale, '#ac88ffea')
          dot(px, py, 2 * scale, '#e4d8ff')
        }
        list.push({ x, z, n, status })
      }
      left -= count
    }
    list.sort((a, b) => a.z - b.z)
    list.filter((o) => o.z < 0).forEach(laptop)
    core(t)
    list.filter((o) => o.z >= 0).forEach(laptop)
  }
  function animate(t) {
    if (
      !canvas.closest('[hidden]') &&
      !document.hidden &&
      (dirty || ((!reduce || auto) && t - last > 40))
    ) {
      if (auto && !drag) rotation += Math.min(t - last, 100) * 0.00014
      draw(t)
      last = t
      dirty = false
    }
    requestAnimationFrame(animate)
  }
  requestAnimationFrame(animate)
  function hit(e) {
    const r = canvas.getBoundingClientRect()
    const x = e.clientX - r.left,
      y = e.clientY - r.top
    return hits.findLast((h) => Math.hypot(x - h.x, y - h.y) < h.r)
  }
  function clear() {
    hover = ''
    tooltip.hidden = true
    dirty = true
  }
  canvas.onpointerdown = (e) => {
    canvas.setPointerCapture(e.pointerId)
    clear()
    drag = { x: e.clientX, y: e.clientY, rotation, tilt }
    canvas.style.cursor = 'grabbing'
  }
  canvas.onpointermove = (e) => {
    if (drag) {
      rotation = drag.rotation + (e.clientX - drag.x) * 0.007
      tilt = Math.max(-0.18, Math.min(0.22, drag.tilt + (e.clientY - drag.y) * 0.0015))
      dirty = true
      return
    }
    const h = hit(e)
    canvas.style.cursor = h ? 'pointer' : 'grab'
    if (!h) {
      clear()
      return
    }
    hover = h.n.name
    dirty = true
    tooltip.textContent =
      hover + ' · ' + (!h.n.online ? 'Offline' : h.n.job ? 'Job #' + h.n.job : 'Idle')
    tooltip.hidden = false
    tooltip.style.left =
      Math.max(6, Math.min(width - tooltip.offsetWidth - 6, h.x - tooltip.offsetWidth / 2)) + 'px'
    tooltip.style.top = Math.max(8, h.y - h.r - 40) + 'px'
  }
  canvas.onpointerleave = clear
  canvas.onpointercancel = () => {
    drag = null
    clear()
  }
  canvas.onpointerup = (e) => {
    if (drag && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 6) {
      const h = hit(e)
      if (h) select(h.n.name)
    }
    drag = null
    clear()
    canvas.style.cursor = 'grab'
  }
  new ResizeObserver(() => (dirty = true)).observe(canvas)
  return {
    update(v) {
      nodes = v
      dirty = true
    },
    control(cmd) {
      if (cmd === 'rotate') auto = !auto
      if (cmd === 'reset') {
        rotation = 0
        zoom = 1
        tilt = 0
        auto = false
      }
      if (cmd === 'plus' || cmd === 'minus')
        zoom = Math.min(1.8, Math.max(0.6, Math.round(10 * zoom + (cmd === 'plus' ? 1 : -1)) / 10))
      document.querySelector('[data-cmd=rotate]').classList.toggle('on', auto)
      document.querySelector('[data-cmd=reset]').textContent = Math.round(100 * zoom) + '%'
      dirty = true
    },
  }
}
