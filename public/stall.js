// Draws the stall: a sabzi thela with a heap of vegetables, the loudspeaker, the price tag and the free dhaniya.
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

// "ताज़ी सब्ज़ी", fresh vegetables, in sign-painter letters (Yatra One, SIL Open Font License).
const SIGN = 'M28 -0.1V-19.6L16.6 -19.8Q12.7 -19.9 10.5 -17.6Q8.2 -15.2 8.5 -11.5Q8.9 -7.7 12.2 -4Q14.9 -0.9 17.7 1.7L15.4 3.6Q11.9 0.5 10.4 -0.9Q8.8 -2.3 6.2 -4.9Q3.6 -7.4 2.4 -9.2Q1.2 -11.1 1 -12.5Q0.8 -13.5 1.5 -15.7Q2.2 -17.9 3.6 -20.2Q4.9 -22.5 7.2 -24.2Q9.5 -25.9 12 -25.9L28 -25.8V-33.5H-2.9V-39.6H40.9V-33.5H36V3.5ZM39.7 -33.5V-39.6H57.4V-33.5H52.5V3.6L44.5 0V-33.5ZM97.4 0V-19.5H88Q89.7 -18 91 -16.4Q92.4 -14.7 92.7 -13.8Q93.4 -11.5 91.5 -9Q89.5 -6.6 86.4 -5.2Q83.2 -3.8 79.8 -3.4Q76.4 -2.9 74.2 -4.4Q70.1 -7.2 59.5 -23L61.1 -24.1Q66 -18.1 68 -16.2Q74.9 -9.4 80.2 -10.9Q81 -11.2 81.9 -11.6Q82.8 -12 83.6 -12.8Q84.5 -13.6 84.9 -14.5Q85.4 -15.4 85.2 -16.7Q85.1 -18 84.1 -19.5H79.5L72.5 -25.7H97.4V-33.5H56.8V-39.6H110.8V-33.5H105.3V3.6ZM65.6 3.5Q62.1 1.9 60.5 -1.5Q60.6 -2.6 62.5 -4.3Q64.4 -6 65.5 -6.2Q69 -4.7 70.5 -1.4Q69.5 1.5 65.6 3.5ZM99.2 -38.7 94.2 -38.7Q91.6 -41 90 -43.7Q88.4 -46.3 89.5 -48.1Q91.2 -50.9 94.4 -53.1Q97.5 -55.3 100.9 -55.3Q101.9 -55.3 103.1 -54.5Q104.3 -53.6 105.7 -51.9Q107.2 -50.2 108.5 -48.5Q109.8 -46.8 111.8 -44.2Q113.9 -41.5 115.3 -39.6H123.5V-33.5H118.6V3.5L110.7 -0.1V-33.5H105.8V-39.6H111.9L107.5 -44.7Q105.3 -47.2 103.3 -48.3Q101.2 -49.5 99.8 -49.4Q98.3 -49.3 97.2 -48.6Q96.1 -47.9 95.5 -46.9Q95 -46 95.1 -45.1Q95.3 -42.8 99.2 -38.7ZM180.5 -0.1V-12.9Q176.4 -10.9 173.6 -10.9Q171.3 -10.9 165.4 -15Q162.7 -12 158.4 -10.6Q159.6 -8.4 163.6 -4.9Q167.7 -1.4 171.5 1.2L169.7 3.6Q160.8 -2 157.2 -5Q149.6 -11.4 147 -18.6Q148.5 -22.7 150 -24.4Q150.5 -25.2 152.1 -24.4Q153.6 -23.6 154.8 -22.5Q155.1 -22.1 155.4 -21.3Q155.6 -20.6 155.8 -19.4Q156 -18.1 156.3 -17.2Q158.8 -18 160.3 -19.9Q161.7 -21.8 162 -24.1Q162.2 -26.4 161.8 -28.8Q161.5 -31.1 160.6 -33.5H145.3V-39.6H191.9V-33.5H188.4V3.5ZM165 -33.5Q167.7 -29.2 168.3 -25Q168.8 -20.7 166.9 -17.2Q168.8 -16.4 171.1 -16.3Q173.4 -16.2 176.1 -17.5Q178.8 -18.8 180.5 -21.7V-33.5ZM222.1 -6.2Q225.7 -4.7 227.2 -1.4Q226.2 1.5 222.3 3.5Q218.8 1.9 217.2 -1.5Q217.3 -2.6 219.2 -4.3Q221.1 -6 222.1 -6.2ZM205.9 -21.5 213.6 -14Q216.4 -16.2 218.4 -19.7L217.6 -20.9Q212 -25 205.9 -21.5ZM211.7 -12.6 203.9 -20.2Q201.7 -18.3 201 -16.2Q200.2 -14.1 201.3 -12.9Q201.9 -12.1 203.4 -11.5Q204.8 -10.9 207.1 -11.1Q209.5 -11.3 211.7 -12.6ZM267.5 -39.6V-33.5H262V3.6L254.1 0V-19.5H244.7Q246.4 -18 247.7 -16.4Q249 -14.7 249.3 -13.8Q250.1 -11.5 248.2 -9Q246.2 -6.6 243 -5.2Q239.9 -3.8 236.4 -3.4Q233 -2.9 230.9 -4.4Q228 -6.4 221.7 -15Q220.9 -13.8 219.9 -12.5Q218.9 -11.2 217.2 -9.2Q215.4 -7.2 213.2 -5.9Q211.1 -4.5 209 -4.5Q201.4 -4.5 195.1 -16.8Q193.7 -19.4 196.9 -22.8Q200.1 -26.3 204.5 -28.4Q209 -30.4 210.9 -29.4Q216.8 -26.4 218.6 -23.3V-23.1Q220.5 -20.7 221.5 -19.6Q222.4 -18.5 224.7 -16.2Q227.1 -13.8 228.7 -12.8Q230.3 -11.8 232.6 -11.1Q234.9 -10.4 236.9 -10.9Q237.7 -11.2 238.6 -11.6Q239.4 -12 240.3 -12.8Q241.2 -13.6 241.6 -14.5Q242 -15.4 241.9 -16.7Q241.7 -18 240.8 -19.5H236.2L229.2 -25.7H254.1V-33.5H191.1V-39.6ZM257.6 -38.7 252.6 -38.7Q250 -41 248.4 -43.7Q246.8 -46.3 247.9 -48.1Q249.6 -50.9 252.8 -53.1Q255.9 -55.3 259.3 -55.3Q260.3 -55.3 261.5 -54.5Q262.7 -53.6 264.1 -51.9Q265.6 -50.2 266.9 -48.5Q268.2 -46.8 270.2 -44.2Q272.3 -41.5 273.7 -39.6H281.9V-33.5H277V3.5L269.1 -0.1V-33.5H264.2V-39.6H270.3L265.9 -44.7Q263.7 -47.2 261.7 -48.3Q259.6 -49.5 258.2 -49.4Q256.7 -49.3 255.6 -48.6Q254.5 -47.9 253.9 -46.9Q253.4 -46 253.5 -45.1Q253.7 -42.8 257.6 -38.7Z'

function wheel(x, y) {
  const spokes = Array.from({ length: 18 }, (_, i) => {
    const a = i * Math.PI / 9, b = a + (i % 2 ? 0.5 : -0.5)
    return `M${round(Math.cos(b) * 11)} ${round(Math.sin(b) * 11)}L${round(Math.cos(a) * 88)} ${round(Math.sin(a) * 88)}`
  }).join('')
  return `<g transform="translate(${x} ${y})"><circle r="98" fill="none" stroke="#161a2b" stroke-width="15"/><circle r="88" fill="none" stroke="#cfd8e6" stroke-width="6"/><path d="${spokes}" stroke="#aeb9cc" stroke-width="2.4"/><circle r="13" fill="#5d6780"/><circle r="5" fill="#cfd8e6"/></g>`
}

// The wooden cart. The front board carries the sign, and a strip of painted triangles runs along its edge.
function cart() {
  const paint = ['#ff4f8b', '#ffd21f', '#ffffff', '#21b573'], w = 23.5
  const bunting = Array.from({ length: 40 }, (_, i) => `<path d="M${round(30 + i * w)} 338h${w}l${-w / 2} 17z" fill="${paint[i % 4]}"/>`).join('')
  return `<g><path d="M-30 330H110M890 330H1030" stroke="#7b4420" stroke-width="15" stroke-linecap="round"/>
<path d="M236 402V492M764 402V492" stroke="#5f3417" stroke-width="16"/>${wheel(236, 492)}${wheel(764, 492)}
<path d="M30 326H970L956 430H44Z" fill="#a5602c"/><path d="M36 372H964M42 404H958" stroke="#7f451c" stroke-width="2.5"/>
<path d="M150 388h90M620 416h130M790 386h60M80 418h70" stroke="#8f5023" stroke-width="2" stroke-linecap="round"/>
${bunting}<rect x="22" y="318" width="956" height="20" rx="4" fill="#cf8a48"/><rect x="22" y="333" width="956" height="5" fill="#8a4d22"/>
<path d="${SIGN}" transform="translate(362 414)" fill="#5f2f10"/><path d="${SIGN}" transform="translate(359 411)" fill="#fff3cf"/></g>`
}

export function stall(kind) {
  const rand = random(kind.length * 977 + kind.charCodeAt(0))
  const rows = [], r = 50, gap = 82
  for (let row = 0; row < 5; row++) {
    const half = [118, 218, 306, 376, 418][row], count = Math.round((2 * half) / gap) + 1
    let s = ''
    for (let i = 0; i < count; i++) {
      const x = 500 + (count > 1 ? (i / (count - 1) - 0.5) * 2 * half : 0) + (rand() - 0.5) * 14
      const y = 74 + row * 53 + ((x - 500) / 500) ** 2 * 60 + (rand() - 0.5) * 10
      s += vegetable(kind, x, y, r, rand)
    }
    rows.push(s)
  }
  return `<svg viewBox="0 0 1000 600" aria-hidden="true"><ellipse cx="500" cy="592" rx="400" ry="9" fill="#06205259"/>
${rows.slice(0, 2).join('')}<path d="M502 40L503 170" stroke="#e9d5a3" stroke-width="12"/><path d="M506 40L507 170" stroke="#b99a5b" stroke-width="4"/>${rows.slice(2).join('')}${cart()}</svg>`
}

export const oneOf = kind => `<svg viewBox="-70 -76 140 140" aria-hidden="true">${vegetable(kind, 0, 0, 50, random(7))}</svg>`

// The loudspeaker every vegetable cart shouts through.
export const horn = `<svg viewBox="0 0 150 120" aria-hidden="true">
<g class="waves" fill="none" stroke="#fff" stroke-width="6" stroke-linecap="round"><path d="M108 44Q116 60 108 76"/><path d="M121 33Q135 60 121 87"/><path d="M134 22Q154 60 134 98"/></g>
<path d="M12 50Q12 44 18 44H34V76H18Q12 76 12 70Z" fill="#3b4460"/><path d="M34 47Q62 44 84 14V106Q62 76 34 73Z" fill="#dfe6f1"/><path d="M34 60Q62 62 84 66V106Q62 76 34 73Z" fill="#b8c3d6"/>
<ellipse cx="85" cy="60" rx="15" ry="47" fill="#e8382d"/><ellipse cx="86" cy="60" rx="10.500" ry="40" fill="#2a3150"/><ellipse cx="84" cy="60" rx="4.500" ry="13" fill="#8d99b3"/></svg>`

// A sprig of dhaniya. The shopkeeper throws one in for free when you pay the right price.
const leaf5 = (x, y, r, turn) => [-1.15, -0.4, 0.4, 1.15].map((a, i) => `<circle cx="${round(x + Math.sin(a + turn) * r)}" cy="${round(y - Math.cos(a + turn) * r)}" r="${round(r * (i % 3 ? 0.56 : 0.48))}"/>`).join('') + `<circle cx="${x}" cy="${y}" r="${round(r * 0.6)}"/>`
export const sprig = `<svg viewBox="0 0 48 60" aria-hidden="true"><path d="M24 58Q24 40 24 22M24 46Q15 38 11 28M24 42Q33 36 37 27" fill="none" stroke="#3f8f3a" stroke-width="3.200" stroke-linecap="round"/><g fill="#2f9e44">${leaf5(24, 15, 8.5, 0)}${leaf5(10, 25, 6.5, -0.5)}${leaf5(38, 24, 6.5, 0.5)}</g></svg>`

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
