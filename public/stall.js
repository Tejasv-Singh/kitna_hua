// Draws the stall: a heap of vegetables with a cut-out price tag stuck in it.
function random(seed) {
  return () => {
    seed = (seed * 16807) % 2147483647
    return seed / 2147483647
  }
}

const round = x => Math.round(x * 10) / 10

const DRAW = {
  tomato: { colour: '#e8382d', shade: '#b51f1f', light: '#ff9686', wide: 1.06, top: 'leaf' },
  onion: { colour: '#b63d78', shade: '#852458', light: '#e58db9', wide: 1, top: 'tip' },
  potato: { colour: '#cfa164', shade: '#a27238', light: '#e9c999', wide: 1.22, top: 'eyes' },
  lime: { colour: '#c9dc3c', shade: '#93a51f', light: '#eef7a0', wide: 1.12, top: 'nub' },
  orange: { colour: '#ff9124', shade: '#d3640c', light: '#ffc587', wide: 1.03, top: 'dot' },
  brinjal: { colour: '#55308c', shade: '#371b63', light: '#9a78cf', wide: 0.98, top: 'cap' },
}

function leaf(r, turn) {
  let d = ''
  for (let i = 0; i < 5; i++) {
    const a = turn + i * 1.257, b = a + 0.38, c = a - 0.38
    d += `M0 0L${round(Math.cos(c) * r * 0.2)} ${round(Math.sin(c) * r * 0.2)}L${round(Math.cos(a) * r * 0.52)} ${round(Math.sin(a) * r * 0.52)}L${round(Math.cos(b) * r * 0.2)} ${round(Math.sin(b) * r * 0.2)}Z`
  }
  return `<path d="${d}" fill="#2f8a34"/><path d="M0 0l${round(r * 0.05)} ${round(-r * 0.24)}" stroke="#256e2a" stroke-width="${round(r * 0.1)}" stroke-linecap="round"/>`
}

function vegetable(kind, x, y, r, rand) {
  const v = DRAW[kind], w = r * v.wide, tilt = Math.round((rand() - 0.5) * 70)
  const top = {
    leaf: () => (rand() < 0.62 ? `<g transform="translate(${round(w * (rand() - 0.5) * 0.7)} ${round(-r * 0.45)}) scale(1 .62)">${leaf(r, rand() * 6)}</g>` : ''),
    tip: () => `<path d="M${round(-w * 0.55)} ${round(-r * 0.6)}Q0 ${round(r * 0.1)} ${round(-w * 0.3)} ${round(r * 0.85)}M0 ${round(-r * 0.95)}Q${round(w * 0.25)} 0 ${round(w * 0.06)} ${round(r * 0.95)}M${round(w * 0.5)} ${round(-r * 0.62)}Q${round(w * 0.75)} ${round(r * 0.1)} ${round(w * 0.42)} ${round(r * 0.75)}" fill="none" stroke="${v.shade}" stroke-width="1.6" opacity=".6"/><path d="M${round(-r * 0.12)} ${round(-r * 0.94)}L0 ${round(-r * 1.28)}L${round(r * 0.12)} ${round(-r * 0.94)}Z" fill="${v.shade}"/>`,
    eyes: () => [0, 1, 2].map(() => `<ellipse cx="${round((rand() - 0.5) * w)}" cy="${round((rand() - 0.4) * r)}" rx="${round(r * 0.09)}" ry="${round(r * 0.045)}" fill="${v.shade}"/>`).join(''),
    nub: () => `<ellipse cx="${round(w * 0.98)}" cy="0" rx="${round(r * 0.14)}" ry="${round(r * 0.12)}" fill="${v.colour}"/>`,
    dot: () => `<circle cx="${round(w * (rand() - 0.5) * 0.5)}" cy="${round(-r * 0.5)}" r="${round(r * 0.08)}" fill="#3f7d2c"/>`,
    cap: () => `<path d="M${round(-w * 0.5)} ${round(-r * 0.78)}Q0 ${round(-r * 1.25)} ${round(w * 0.5)} ${round(-r * 0.78)}L${round(w * 0.22)} ${round(-r * 0.62)}L0 ${round(-r * 0.36)}L${round(-w * 0.22)} ${round(-r * 0.62)}Z" fill="#4c9a3c"/><path d="M0 ${round(-r)}l${round(r * 0.08)} ${round(-r * 0.34)}" stroke="#3b7d2f" stroke-width="${round(r * 0.14)}" stroke-linecap="round"/>`,
  }[v.top]
  return `<g transform="translate(${round(x)} ${round(y)}) rotate(${tilt})">
<ellipse rx="${round(w)}" ry="${r}" fill="${v.shade}"/>
<ellipse cx="${round(-w * 0.06)}" cy="${round(-r * 0.09)}" rx="${round(w * 0.92)}" ry="${round(r * 0.89)}" fill="${v.colour}"/>
<ellipse cx="${round(-w * 0.36)}" cy="${round(-r * 0.42)}" rx="${round(w * 0.2)}" ry="${round(r * 0.11)}" fill="${v.light}" transform="rotate(-32 ${round(-w * 0.36)} ${round(-r * 0.42)})"/>${top()}</g>`
}

export function heap(kind) {
  const rand = random(kind.length * 977 + kind.charCodeAt(0))
  const rows = [], r = 50
  for (let row = 0; row < 6; row++) {
    const count = 5 + row * 2, gap = 84
    let s = ''
    for (let i = 0; i < count; i++) {
      const x = 500 + (i - (count - 1) / 2) * gap + (rand() - 0.5) * 18
      const y = 72 + row * 54 + ((x - 500) / 500) ** 2 * 190 + (rand() - 0.5) * 12
      s += vegetable(kind, x, y, r, rand)
    }
    rows.push(s)
  }
  return `<svg viewBox="0 0 1000 380" aria-hidden="true">
${rows.slice(0, 2).join('')}<path d="M500 -90L503 170" stroke="#e9d5a3" stroke-width="12"/><path d="M504 -90L507 170" stroke="#b99a5b" stroke-width="4"/>${rows.slice(2).join('')}</svg>`
}

// A star cut out of fluorescent card with scissors: no two points quite the same.
export function burst() {
  const rand = random(4242), points = [], spikes = 19
  for (let i = 0; i < spikes * 2; i++) {
    const a = (i / (spikes * 2)) * Math.PI * 2 + (rand() - 0.5) * 0.06
    const r = i % 2 ? 80 + rand() * 4 : 94 + rand() * 6
    points.push(`${round(100 + Math.cos(a) * r)},${round(100 + Math.sin(a) * r * 0.94)}`)
  }
  return `<svg viewBox="0 0 200 200" aria-hidden="true"><polygon class="under" points="${points.join(' ')}" transform="translate(2.4 3.4)"/><polygon class="card" points="${points.join(' ')}"/></svg>`
}
