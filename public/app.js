import { heap, burst } from './stall.js'
import { play, stop, preload, listen, useClips } from './audio.js'
import { words, bazaar, line, explain, rupees, useData } from './numbers.js'

const $ = id => document.getElementById(id)
const counter = $('counter'), tag = $('tag'), chart = $('chart')
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c])
const local = ['localhost', '127.0.0.1'].includes(location.hostname)

const memory = {
  get(key, otherwise) { try { return JSON.parse(localStorage.getItem('kitna-' + key)) ?? otherwise } catch { return otherwise } },
  set(key, value) { try { localStorage.setItem('kitna-' + key, JSON.stringify(value)) } catch { /* private window */ } },
}

let data, live = true
let turn = 0                  // goes up on every change of screen, so late answers are dropped
let view = null

/* ---------- the price tag ---------- */

function show(amount, under = '', mood = 'ask', { slap = false } = {}) {
  $('amount').textContent = amount
  const width = amount.length + (/\d\?/.test(amount) ? 0.6 : 0)
  $('amount').dataset.size = width < 4.5 ? 'l' : width < 7 ? 'm' : width < 9 ? 's' : 'xs'
  $('under').textContent = under
  tag.dataset.mood = mood
  tag.classList.remove('slap')
  if (slap) { void tag.offsetWidth; tag.classList.add('slap') }
}

let item = null
function put(kind) {
  if (kind !== item) $('heap').innerHTML = heap(item = kind)
}

let talks = 0
async function talk(id, text, options) {
  const me = ++talks
  tag.dataset.talking = ''
  const ok = await play(id, text, options)
  if (me === talks) delete tag.dataset.talking
  return ok
}

const cut = n => {
  const w = explain(n)
  const parts = n < 100 ? w.parts : [w?.roman ?? words(n, 'roman')]
  return `<p class="word"><span>${parts.map(p => `<span>${p}</span>`).join('')}</span><i lang="hi">${w?.hindi ?? words(n)}</i></p>`
}

const BY_HEART = 'There is no pattern in this one. Learn it by heart.'

const silent = () => (local && !live
  ? `<p class="notice">The voices are off. Add your key to <code>.env</code> after <code>SARVAM_API_KEY=</code>, then start the app again.</p>`
  : `<p class="notice">This price can't be played right now. Try the next one.</p>`)

/* ---------- number pad, shared by Test, Practice and Say it ---------- */

const pad = (left, right) => `<div class="keys">${[1, 2, 3, 4, 5, 6, 7, 8, 9].map(n => `<button class="key" data-key="${n}">${n}</button>`).join('')}${left}<button class="key" data-key="0">0</button>${right}</div>`
const eraser = `<button class="key words" data-key="Backspace">Erase</button>`

/* ---------- one price: hear it, pay, find out ---------- */

function round({ id, intro = '', count = '', buttons, onAnswer }) {
  const l = line(id), me = ++turn
  let typed = '', paid = false
  put(l.item)
  show('₹?')

  const draw = () => {
    counter.innerHTML = `${intro}<div class="row"><button class="plain-button" data-do="again">Hear it again</button><button class="plain-button" data-do="slow">Slower</button><span class="count">${count}</span></div>
      ${pad(eraser, `<button class="key pay" data-do="pay" disabled>Pay</button>`)}
      <button class="link-button" data-do="no-idea">No idea. Just tell me.</button>`
  }
  const hear = async slow => {
    if (!await talk(id, l.hindi, { slow }) && me === turn && !counter.querySelector('.notice')) counter.querySelector('.row').insertAdjacentHTML('afterend', silent())
  }
  const pay = amount => {
    paid = true
    stop()
    const right = amount === l.n
    onAnswer(right, amount, l)
    show(rupees(l.n), l.roman, right ? 'right' : 'wrong', { slap: true })
    const gap = amount - l.n
    const verdict = right ? `Right, ${l.roman} is ${rupees(l.n)}.`
      : amount == null ? `It was ${rupees(l.n)}.`
      : gap > 0 ? `You paid ${rupees(gap)} too much.` : `You're ${rupees(-gap)} short.`
    const mixed = !right && amount != null && amount < 100 ? `<p>You paid ${rupees(amount)}, which is ${data.small[amount].roman}.</p>` : ''
    counter.innerHTML = `<h2>${verdict}</h2>${mixed}${cut(l.n)}<p>${explain(l.n).tip || BY_HEART}</p>
      <p class="said" lang="hi">“${l.hindi.replace(l.word, `<mark>${l.word}</mark>`)}”</p>
      <div class="row">${buttons(right)}<button class="plain-button" data-do="again">Hear it again</button></div>`
    counter.querySelector('.main-button')?.focus({ preventScroll: true })
  }
  draw()
  hear()
  return {
    again: () => hear(),
    slow: () => hear(true),
    pay: () => typed && pay(Number(typed)),
    'no-idea': () => pay(null),
    key(k) {
      if (paid) return
      typed = k === 'Backspace' ? typed.slice(0, -1) : (typed + k).replace(/^0+/, '').slice(0, 5)
      show(typed ? rupees(Number(typed)) : '₹?')
      const b = counter.querySelector('.pay')
      b.disabled = !typed
    },
    enter() { paid ? counter.querySelector('.main-button').click() : this.pay() },
    get paid() { return paid },
  }
}

/* ---------- Test: the same five prices for everyone ---------- */

function test() {
  const ids = data.test
  let answers = [], current = null
  const tally = () => memory.get('tally', null)

  const start = () => {
    turn++
    answers = []
    current = null
    const people = tally()
    put('tomato')
    show('₹?', line(ids[0]).roman)
    preload(ids[0])
    counter.innerHTML = `<h1>How much do you pay?</h1>
      <p>A shopkeeper names five prices in Hindi. Listen, then pay the right amount.</p>
      ${people ? `<p>Person ${people.length + 1}. Hand them the phone.</p>` : ''}
      <button class="main-button" data-do="next">Hear the first price</button>
      ${people ? `<button class="link-button" data-do="results">See the tally so far</button>` : `<button class="link-button" data-do="tally">Testing friends? Keep a tally.</button>`}`
  }

  const next = () => {
    if (answers.length === ids.length) return finish()
    const i = answers.length
    if (ids[i + 1]) preload(ids[i + 1])
    current = round({
      id: ids[i],
      count: `Price ${i + 1} of ${ids.length}`,
      buttons: () => `<button class="main-button" data-do="next">${i + 1 < ids.length ? 'Next price' : 'See how you did'}</button>`,
      onAnswer: (right, amount, l) => { answers.push({ n: l.n, amount, right }); if (!tally()) mark(l.n, right) },
    })
  }

  const finish = () => {
    turn++
    current = null
    const good = answers.filter(a => a.right).length, people = tally()
    if (people) memory.set('tally', [...people, answers.map(a => a.amount)])
    const gaps = answers.filter(a => a.amount != null).map(a => a.amount - a.n)
    const over = gaps.filter(g => g > 0).reduce((a, b) => a + b, 0), under = -gaps.filter(g => g < 0).reduce((a, b) => a + b, 0)
    const cost = [over && `overpaid ${rupees(over)}`, under && `come up ${rupees(under)} short`].filter(Boolean).join(' and ')
    show(`${good}/5`, good === 5 ? 'sab sahi' : '', good >= 4 ? 'right' : good >= 2 ? 'ask' : 'wrong', { slap: true })
    counter.innerHTML = `<h1>${['None of five', 'One of five', 'Two of five', 'Three of five', 'Four of five', 'All five'][good]}</h1>
      <p>${cost ? `In a real market you would have ${cost}.` : good === 5 ? 'No shopkeeper can confuse you.' : 'You would have had to guess.'}</p>
      <ul class="receipt">${answers.map(a => `<li><b>${rupees(a.n)}</b><span>${bazaar(a.n, 'roman') || words(a.n, 'roman')}</span><em>${a.right ? 'right' : a.amount == null ? 'no idea' : `you paid ${rupees(a.amount)}`}</em></li>`).join('')}</ul>
      <div class="row">${people ? `<button class="main-button" data-do="start">Next person</button><button class="plain-button" data-do="results">See the tally</button>`
        : `<button class="main-button" data-do="practise">${good === 5 ? 'Practise harder ones' : 'Practise the ones you missed'}</button><button class="plain-button" data-do="share">Share your score</button>`}</div>
      ${people ? '' : `<button class="link-button" data-do="start">Take the test again</button>`}`
  }

  const results = () => {
    turn++
    const people = tally() || [], prices = ids.map(id => line(id))
    const wrong = prices.map((p, i) => people.filter(a => a[i] !== p.n).length)
    const average = people.length ? people.reduce((s, a) => s + a.filter((x, i) => x === prices[i].n).length, 0) / people.length : 0
    show(String(people.length), people.length === 1 ? 'person' : 'people')
    counter.innerHTML = `<h2>${people.length ? `They got ${average.toFixed(1)} of 5 right on average.` : 'Nobody tested yet.'}</h2>
      <table class="tally"><tr><th>Price</th><th>Word</th><th>Got it wrong</th></tr>
      ${prices.map((p, i) => `<tr><td>${rupees(p.n)}</td><td>${p.roman}</td><td>${wrong[i]} of ${people.length}</td></tr>`).join('')}</table>
      <div class="row"><button class="main-button" data-do="start">Next person</button><button class="plain-button" data-do="copy">Copy every answer</button></div>
      <button class="link-button" data-do="end-tally">Delete the tally</button>`
  }

  start()
  return {
    start, next, results,
    practise() {
      memory.set('set', answers.every(a => a.right) ? 'quarters' : 'missed')
      location.hash = 'practice'
    },
    tally() { memory.set('tally', []); start() },
    'end-tally'(button) {
      if (button.dataset.sure) { memory.set('tally', null); return start() }
      button.dataset.sure = 1
      button.textContent = `Delete ${(tally() || []).length} people's answers? Press again to delete.`
    },
    copy: button => copy([['person', ...ids.map(id => line(id).n)], ...(tally() || []).map((a, i) => [i + 1, ...a.map(x => x ?? '')])].map(r => r.join(',')).join('\n'), button),
    share(button) {
      const good = answers.filter(a => a.right).length, url = local ? '' : ' ' + location.origin
      const text = `I got ${good} of 5 prices right in Hindi. Do you know if "unhattar" is 59, 69 or 79?${url}`
      navigator.share ? navigator.share({ text }).catch(() => {}) : copy(text, button)
    },
    round: () => current,
  }
}

async function copy(text, button) {
  const before = button.textContent
  try { await navigator.clipboard.writeText(text); button.textContent = 'Copied' } catch { button.textContent = "Couldn't copy" }
  setTimeout(() => { button.textContent = before }, 1800)
}

/* ---------- Practice: the ones you miss come back more often ---------- */

const known = n => (memory.get('marks', {})[n]?.run || 0) >= 2

function mark(n, right) {
  const marks = memory.get('marks', {}), m = marks[n] || { right: 0, wrong: 0, run: 0 }
  marks[n] = { right: m.right + right, wrong: m.wrong + !right, run: right ? m.run + 1 : 0 }
  memory.set('marks', marks)
  if (marks[n].run >= 2) memory.set('heard', memory.get('heard', []).filter(x => x !== n))
}

const clipsOf = numbers => [...new Set(data.sets.flatMap(s => s.clips))].filter(id => numbers.has(line(id).n))
const everyNumber = () => [...new Set(data.sets.flatMap(s => s.clips.map(id => line(id).n)))]

// A few numbers alone are easy to guess, so their look-alikes join in: 69 comes with 59 and 79.
function focus(key, name, numbers) {
  const all = everyNumber(), mixed = new Set(numbers)
  const near = n => (n < 100 ? [n - 10, n + 10] : all.filter(x => x > 100 && x !== n).sort((a, b) => Math.abs(a - n) - Math.abs(b - n)).slice(0, 2))
  if (numbers.length < 4) numbers.flatMap(near).filter(x => all.includes(x)).forEach(x => mixed.add(x))
  return numbers.length ? { key, name, numbers, clips: clipsOf(mixed) } : null
}

// Both sets let go of a number once you get it right twice in a row.
const FOCUS = {
  heard: () => focus('heard', 'From the shop', memory.get('heard', [])),
  missed: () => focus('missed', 'Ones you missed', Object.entries(memory.get('marks', {})).filter(([, m]) => m.wrong && m.run < 2).map(([n]) => Number(n))),
}

// The part of a price that is worth practising. 437 is chaar sau saintees, so it is 37. Undefined if there is none.
const hardPart = price => [price, price % 100].find(n => n > 10 && (n === price || n % 10) && everyNumber().includes(n))

function practice() {
  const sets = () => [FOCUS.heard(), FOCUS.missed(), ...data.sets].filter(Boolean)
  const find = key => sets().find(s => s.key === key) || data.sets[1]
  let set = find(memory.get('set', 'un'))
  let current = null, last = [], score = [0, 0]

  const draw = () => {
    const marks = memory.get('marks', {})
    const weigh = id => {
      const n = line(id).n, m = marks[n]
      if (last.includes(n)) return 0
      return (set.numbers?.includes(n) ? 4 : 0) + (!m ? 3 : m.run >= 2 ? 1 : 3 + Math.min(4, m.wrong) * 2)
    }
    const pool = set.clips.map(id => [id, weigh(id)]), total = pool.reduce((s, [, w]) => s + w, 0)
    let at = Math.random() * total
    return (pool.find(([, w]) => (at -= w) < 0) || pool[0])[0]
  }

  const chips = () => `<div class="chips" role="group" aria-label="What to practise">${sets().map(s => `<button data-do="set" data-set="${s.key}" aria-pressed="${s.key === set.key}">${s.name}</button>`).join('')}</div>`

  const start = (title, text) => {
    turn++
    current = null
    show('₹?')
    counter.innerHTML = `${chips()}<h1>${title}</h1><p>${text}</p><button class="main-button" data-do="next">Start</button>`
  }

  const next = () => {
    if (FOCUS[set.key]) {
      const left = FOCUS[set.key]()
      set = left || data.sets[1]
      if (!left) return start('All fixed', 'You got every one of them right twice in a row. Pick another set, or carry on with this one.')
    }
    const id = draw(), n = line(id).n
    last = [n, ...last].slice(0, Math.max(0, Math.min(4, new Set(set.clips.map(c => line(c).n)).size - 2)))
    current = round({
      id,
      intro: chips(),
      count: score[1] ? `${score[0]} of ${score[1]} right` : '',
      buttons: () => `<button class="main-button" data-do="next">Next price</button>`,
      onAnswer: (right, amount, l) => { score = [score[0] + right, score[1] + 1]; mark(l.n, right); drawChart() },
    })
  }

  put('orange')
  start('Practice', 'Prices you miss come back more often. Get a number right twice in a row and it gets a green dot on the chart below.')
  drawChart()
  return {
    next,
    set(button) {
      set = find(button.dataset.set)
      memory.set('set', set.key)
      last = []
      next()
    },
    round: () => current,
  }
}

/* ---------- the chart: how the words are built ---------- */

const STARTS = ['', 'ik-, iky-', 'ba-, bay-', 'ti-, tain-', 'chau-', 'pach-, pain-', 'chha-, chhi-', 'sat-, sain-', 'ath-, ad-', 'un-']
const ENDS = ['', '', '-ees', '-tees', '-taalees', '-van, -pan', '-sath', '-hattar', '-aasi', '-aanve']
let chosen = 69

function drawChart() {
  // A number takes the colour of its word family. 69 is unhattar, so it belongs with the 70s.
  const family = n => (n % 10 === 9 && n > 9 && n !== 89 && n !== 99 ? n / 10 + 1 : n / 10) | 0
  const cell = n => `<td class="${family(n) % 2 ? 'a' : 'b'}${known(n) ? ' known' : ''}"><button data-n="${n}" aria-pressed="${n === chosen}" aria-label="${n}, ${data.small[n].roman}${known(n) ? ', learned' : ''}">${n}</button></td>`
  chart.innerHTML = `<div class="chart-inside">
    <div class="intro"><h2>How to crack any number</h2>
    <p>The start of the word gives you the last digit. The end gives you the tens. Look at the last column: 69 has the colour of the 70s, because unhattar means one less than seventy.</p></div>
    <div><table class="grid"><thead><tr><th></th>${STARTS.map((s, i) => `<th scope="col"><b>${i}</b>${s.split(', ').map((x, k) => (k ? `<small><br>${x}</small>` : x)).join('')}</th>`).join('')}</tr></thead>
    <tbody>${ENDS.map((e, t) => `<tr><th scope="row"><b>${t ? t * 10 + 's' : '0 to 9'}</b>${e}</th>${STARTS.map((_, i) => cell(t * 10 + i)).join('')}</tr>`).join('')}</tbody></table></div>
    <div class="chosen">${about(chosen)}</div></div>`
}

const about = n => `<strong>${n}</strong>${cut(n)}<button class="plain-button">Hear it</button><p class="tip">${data.small[n].tip || BY_HEART}</p>`

chart.addEventListener('click', async e => {
  const button = e.target.closest('button')
  if (!button) return
  if (button.dataset.n) {
    chosen = Number(button.dataset.n)
    chart.querySelectorAll('[aria-pressed=true]').forEach(b => b.setAttribute('aria-pressed', false))
    button.setAttribute('aria-pressed', true)
    chart.querySelector('.chosen').innerHTML = about(chosen)
  }
  if (!await play(`n-${chosen}`, words(chosen))) chart.querySelector('.chosen').insertAdjacentHTML('beforeend', silent())
})

/* ---------- At the shop: listen to a real shopkeeper ---------- */

const LANGUAGES = { 'hi-IN': 'Hindi or Hinglish', 'pa-IN': 'Punjabi', 'mr-IN': 'Marathi', 'gu-IN': 'Gujarati', 'bn-IN': 'Bengali', 'ta-IN': 'Tamil', 'te-IN': 'Telugu', 'kn-IN': 'Kannada', 'ml-IN': 'Malayalam', 'od-IN': 'Odia', 'en-IN': 'English' }
const TROUBLE = {
  off: 'Live listening is switched off right now. Test and Practice still work.',
  key: 'Sarvam did not accept the API key.',
  busy: 'Too many people are asking at once. Wait a minute and try again.',
  down: "Sarvam's servers didn't answer. Try again.",
  audio: "That recording didn't work. Try again.",
  network: "You're offline. Connect and try again.",
}

const MICROPHONE = {
  NotAllowedError: 'The microphone is blocked. Allow it for this site in your browser settings, then try again.',
  NotFoundError: "I couldn't find a microphone on this device.",
}

function shop() {
  let language = memory.get('language', 'hi-IN'), recorder = null, starting = false, reply = null

  const options = () => `<label>They speak <select data-change="language">${Object.entries(LANGUAGES).map(([k, v]) => `<option value="${k}"${k === language ? ' selected' : ''}>${v}</option>`).join('')}</select></label>
    ${language === 'hi-IN' ? '' : `<p class="small">Outside Hindi the app reads plain numbers only, so always check the price.</p>`}`
  const typing = `<form data-submit="typed" class="row"><label style="flex:1"><span class="small">Or type what they said</span><input type="text" name="said" maxlength="200" placeholder="dhai sau" autocomplete="off" autocapitalize="off"></label><button class="plain-button">Find the price</button></form>`

  const idle = (message = '') => {
    turn++
    recorder = null
    show('₹?')
    counter.innerHTML = `<h1>What did they say?</h1><p>Tap the button, hold your phone towards the shopkeeper and ask “Kitna hua?”</p>${message ? `<p class="notice">${message}</p>` : ''}
      <button class="main-button" data-do="listen">Start listening</button>${options()}${typing}`
  }

  const answer = r => {
    reply = r
    const said = r.heard.map(p => (p.kind === 'price' ? `<mark>${esc(p.text)}</mark>` : esc(p.text))).join('')
    const heard = said.trim() ? `<p class="said">“${said}”</p>` : ''
    if (r.price == null) {
      show('₹?', '', 'wrong', { slap: true })
      counter.innerHTML = `<h2>I didn't hear a price.</h2>${heard}<p>Ask them to say it again, a little closer to the phone.</p><button class="main-button" data-do="listen">Listen again</button>${options()}${typing}`
      return
    }
    const price = rupees(r.price), whole = Number.isInteger(r.price)
    show(r.sure ? price : `${price}?`, r.shop || r.roman || '', r.sure ? 'right' : 'ask', { slap: true })
    const each = r.unit ? ` ${r.unit.label}` : ''
    const heading = r.low ? `Between ${rupees(r.low)} and ${price}.` : r.sure ? `They want ${price}${each}.` : `Probably ${price}${each}.`
    const check = r.low ? 'Ask for the exact price.' : r.alternative ? `It could also be ${rupees(r.alternative)}. Check before you pay.` : r.sure ? '' : 'Check before you pay.'
    counter.innerHTML = `<h2>${heading}</h2>${r.unit?.per_kilo ? `<p>That's ${rupees(r.unit.per_kilo)} a kilo.</p>` : ''}${check ? `<p>${check}</p>` : ''}${heard}
      ${whole && explain(r.price) ? cut(r.price) + (explain(r.price).tip && `<p>${explain(r.price).tip}</p>`) : r.hindi ? `<p class="word"><span><span>${r.shop || r.roman}</span></span><i lang="hi">${r.hindi}</i></p>` : ''}
      <div class="row">${whole ? `<button class="${r.sure ? 'plain-button' : 'main-button'}" data-do="back">Say it back to them</button>` : ''}<button class="${r.sure || !whole ? 'main-button' : 'plain-button'}" data-do="listen">Listen again</button></div>
      ${r.sure ? toLearn(r.price) : ''}`
  }

  // You needed the app for this price, so it goes into Practice.
  const toLearn = price => {
    const n = hardPart(price)
    if (!n || known(n)) return ''
    memory.set('heard', [n, ...memory.get('heard', []).filter(x => x !== n)].slice(0, 20))
    memory.set('set', 'heard')
    return `<p class="small">${n === price ? '' : `The hard part is ${data.small[n].roman}, ${n}. `}<a href="#practice">Practise ${n} now</a>, or find it later in Practice under “From the shop”.</p>`
  }

  const ask = async (path, options) => {
    const me = ++turn
    show('₹…')
    counter.innerHTML = `<h2>Working it out…</h2>`
    let r
    try {
      const response = await fetch(path, options)
      r = await response.json()
      if (r.error || !response.ok) r = { error: r.error || 'down' }
    } catch { r = { error: navigator.onLine ? 'down' : 'network' } }
    if (me !== turn) return
    if (r.error) return idle(r.error === 'off' && local ? 'Add your key to <code>.env</code> after <code>SARVAM_API_KEY=</code>, then start the app again.' : TROUBLE[r.error] || TROUBLE.down)
    answer(r)
  }

  put('tomato')
  idle()
  return {
    async listen() {
      if (recorder) return recorder.stop()
      if (starting) return
      const me = ++turn
      if (!navigator.mediaDevices?.getUserMedia) return idle('Your browser only allows the microphone on a secure page. Open this site with https.')
      counter.innerHTML = `<h2>Listening…</h2><p>It stops by itself when they finish talking.</p><button class="main-button" data-do="listen">Stop</button>`
      show('₹…')
      starting = true
      try {
        recorder = await listen(level => tag.style.setProperty('--level', level))
      } catch (e) {
        if (me === turn) idle(MICROPHONE[e.name] || "The microphone didn't start. Try again.")
        return
      } finally { starting = false }
      if (me !== turn) { recorder.stop(); recorder = null; return }
      tag.dataset.listening = ''
      const wav = await recorder.done
      delete tag.dataset.listening
      recorder = null
      if (me !== turn) return
      if (!wav) return idle("I didn't hear anyone. Hold the phone closer and try again.")
      const form = new FormData()
      form.append('audio', wav, 'price.wav')
      form.append('language', language)
      ask('/api/hear', { method: 'POST', body: form })
    },
    back: () => talk(`r-${reply.price}`, `${[...String(reply.price)].map(d => data.small[d].hindi).join(', ')}। ${words(reply.price)} रुपये?`),
    language(value) { memory.set('language', language = value); recorder?.stop(); idle() },
    typed(form) {
      const said = form.said.value.trim()
      if (said) ask('/api/read', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: said }) })
    },
    leave() { recorder?.stop() },
  }
}

/* ---------- Say it: from a number to the word ---------- */

function say() {
  let typed = ''
  turn++
  put('lime')
  counter.innerHTML = `<div id="said"></div>${pad(eraser, `<button class="key words" data-do="clear">Clear</button>`)}`
  const draw = () => {
    const n = Number(typed)
    show(typed ? rupees(n) : '₹?')
    if (!typed) {
      $('said').innerHTML = `<h1>How do you say it?</h1><p style="margin-top:.6rem">Type an amount to see it and hear it in Hindi.</p>`
      return
    }
    const market = bazaar(n, 'roman')
    const saying = (roman, hindi, what, note) => `<div class="saying"><div>${note ? `<p class="small">${note}</p>` : ''}${roman}</div><button class="plain-button" data-do="${what}" aria-label="Hear ${hindi}">Hear it</button></div>`
    const plain = (roman, hindi) => `<p class="word"><span><span>${roman}</span></span><i lang="hi">${hindi}</i></p>`
    $('said').innerHTML = (market ? saying(plain(market, bazaar(n)), bazaar(n), 'market', 'In the market') : '')
      + saying(n < 100 ? cut(n) : plain(words(n, 'roman'), words(n)), words(n), 'formal', market ? 'At a bank' : '')
  }
  draw()
  const speak = async (id, text) => { if (!await talk(id, text) && !$('said').querySelector('.notice')) $('said').insertAdjacentHTML('beforeend', silent()) }
  return {
    key(k) { typed = k === 'Backspace' ? typed.slice(0, -1) : (typed + k).replace(/^0+(?=\d)/, '').slice(0, 7); draw() },
    clear() { typed = ''; draw() },
    formal: () => speak(`n-${Number(typed)}`, words(Number(typed))),
    market: () => speak(`b-${Number(typed)}`, bazaar(Number(typed))),
    enter() { if (typed) bazaar(Number(typed)) ? this.market() : this.formal() },
  }
}

/* ---------- wiring ---------- */

const VIEWS = { test, practice, shop, say }

function open() {
  const name = VIEWS[location.hash.slice(1)] ? location.hash.slice(1) : 'test'
  stop()
  view?.leave?.()
  delete tag.dataset.listening
  document.querySelectorAll('nav a').forEach(a => (a.hash === '#' + name ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current')))
  chart.hidden = name !== 'practice'
  document.body.dataset.view = name
  scrollTo(0, 0)
  view = VIEWS[name]()
}

// A round (Test and Practice) handles the pad first, then the screen it is part of.
const handler = name => [view.round?.(), view].find(v => v && typeof v[name] === 'function')

counter.addEventListener('click', e => {
  const button = e.target.closest('button')
  if (button?.dataset.key) { const v = handler('key'); v.key(button.dataset.key) }
  else if (button?.dataset.do) { const v = handler(button.dataset.do); v?.[button.dataset.do](button) }
})
counter.addEventListener('change', e => { if (e.target.dataset.change) view[e.target.dataset.change](e.target.value) })
counter.addEventListener('submit', e => { e.preventDefault(); view[e.target.dataset.submit](e.target) })
addEventListener('keydown', e => {
  if (e.ctrlKey || e.metaKey || e.altKey || e.target.closest('input, select')) return
  if (/^\d$/.test(e.key) || e.key === 'Backspace') { const v = handler('key'); if (v && counter.querySelector('.keys')) { v.key(e.key); e.preventDefault() } }
  else if (e.key === 'Enter' && !e.target.closest('button, a')) { e.preventDefault(); handler('enter')?.enter() }
})
addEventListener('hashchange', open)

$('burst').innerHTML = burst()
const json = (path, otherwise) => fetch(path).then(r => (r.ok ? r.json() : otherwise)).catch(() => otherwise)
data = await json('/numbers.json')
if (!data) {
  counter.innerHTML = '<p class="notice">The page did not load fully. Check your connection and reload.</p>'
  throw new Error('numbers.json did not load')
}
useData(data)
open()
useClips(await json('/clips/index.json', []))
live = (await json('/api/status', { live: true })).live
