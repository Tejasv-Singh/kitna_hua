// The same two functions as kitna/numbers.py, so that "Say it" answers while you type.
let d
export const useData = data => { d = data }

const pick = script => (script === 'hindi' ? 0 : 1)
const small = (n, script) => d.small[n][script]

export function words(n, script = 'hindi') {
  if (n < 100) return small(n, script)
  if (n === 100) return d.scales.at(-1)[1 + pick(script)]
  const out = []
  for (const [value, ...names] of d.scales) {
    const count = Math.floor(n / value)
    n %= value
    if (count) out.push(words(count, script), names[pick(script)])
  }
  if (n) out.push(small(n, script))
  return out.join(' ')
}

export function bazaar(n, script = 'hindi') {
  const quarter = name => d.quarters[name][pick(script)]
  for (const [value, ...names] of d.scales) {
    const quarters = n * 4 / value
    if (!Number.isInteger(quarters) || quarters <= 4 || quarters >= 400 || quarters % 4 === 0) continue
    const whole = Math.floor(quarters / 4), part = quarters % 4
    let name
    if (part === 3) {
      if (whole + 1 > 10) return null
      name = [quarter('paune'), small(whole + 1, script)]
    } else if (part === 2) {
      name = whole === 1 ? [quarter('dedh')] : whole === 2 ? [quarter('dhai')] : [quarter('saadhe'), small(whole, script)]
    } else {
      name = whole > 1 ? [quarter('sava'), small(whole, script)] : [quarter('sava')]
    }
    return [...name, names[pick(script)]].join(' ')
  }
  return null
}

export const rupees = n => '₹' + n.toLocaleString('en-IN', Number.isInteger(n) ? {} : { minimumFractionDigits: 2 })

// "s-69-0" -> what the shopkeeper says in that clip
export function line(id) {
  const [, n, k] = id.split('-').map(Number)
  const l = d.lines[k]
  const say = script => bazaar(n, script) || words(n, script)
  return { n, item: l.item, hindi: l.hindi.replace('{w}', say('hindi')), word: say('hindi'), roman: say('roman'), sentence: l.roman.replace('{w}', say('roman')) }
}

export const explain = n => (n < 100 ? d.small[n] : d.big[n]) || null
