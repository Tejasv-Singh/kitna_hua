// Playing clips, and listening through the microphone.
const player = new Audio()
let ready = new Set()
let onStop = () => {}

export const useClips = ids => { ready = new Set(ids) }
const address = id => (ready.has(id) ? `/clips/${id}.mp3` : `/api/clip/${id}`)

export function preload(id) {
  const a = new Audio()
  a.preload = 'auto'
  a.src = address(id)
}

export function stop() {
  player.pause()
  window.speechSynthesis?.cancel()
  onStop()
  onStop = () => {}
}

// Resolves true when the clip has played, false if there was no way to play it.
export async function play(id, text, { slow = false } = {}) {
  stop()
  player.src = address(id)
  player.playbackRate = slow ? 0.7 : 1
  try {
    const done = new Promise((resolve, reject) => {
      player.onended = () => resolve(true)
      player.onerror = () => reject(new Error('no clip'))
      onStop = () => resolve(true)
    })
    done.catch(() => {})
    await player.play()
    return await done
  } catch (e) {
    if (e.name === 'AbortError') return true
    return browserVoice(text, slow)
  }
}

// If a clip cannot be made (no credits, no network), the device's own Hindi voice is better than silence.
function browserVoice(text, slow) {
  const voice = window.speechSynthesis?.getVoices().find(v => v.lang.replace('_', '-').startsWith('hi'))
  if (!voice) return false
  return new Promise(resolve => {
    const u = new SpeechSynthesisUtterance(text)
    Object.assign(u, { voice, lang: 'hi-IN', rate: slow ? 0.6 : 0.95, onend: () => resolve(true), onerror: () => resolve(false) })
    speechSynthesis.speak(u)
  })
}

const TAP = `registerProcessor('tap', class extends AudioWorkletProcessor {
  process([input]) { if (input[0]) this.port.postMessage(input[0].slice()); return true }
})`

const LONGEST = 8, PATIENCE = 5, PAUSE = 1.1       // seconds

// Records until the talking stops. onLevel gets the loudness, 0 to 1. Returns { stop, done }.
// done resolves with a 16 kHz mono WAV, or null if nobody spoke.
export async function listen(onLevel) {
  stop()
  const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, noiseSuppression: true, autoGainControl: true, echoCancellation: false } })
  const ctx = new AudioContext()
  await ctx.resume()
  await ctx.audioWorklet.addModule(URL.createObjectURL(new Blob([TAP], { type: 'text/javascript' })))
  const tap = new AudioWorkletNode(ctx, 'tap', { numberOfOutputs: 0 })
  ctx.createMediaStreamSource(stream).connect(tap)

  const chunks = []
  let samples = 0, spoken = 0, quiet = 0, floor = 0.02, finish
  const done = new Promise(r => { finish = r }).then(async () => {
    tap.port.onmessage = null
    stream.getTracks().forEach(t => t.stop())
    const rate = ctx.sampleRate
    await ctx.close()
    onLevel(0)
    return spoken > 0.15 ? toWav(await resample(chunks, samples, rate)) : null
  })
  tap.port.onmessage = ({ data }) => {
    chunks.push(data)
    samples += data.length
    const length = data.length / ctx.sampleRate, now = samples / ctx.sampleRate
    const loud = Math.sqrt(data.reduce((s, x) => s + x * x, 0) / data.length)
    floor = loud < floor ? floor * 0.95 + loud * 0.05 : Math.min(0.05, floor * 1.0005)
    if (loud > Math.max(0.01, floor * 2.2)) { spoken += length; quiet = 0 } else quiet += length
    onLevel(Math.min(1, loud * 7))
    if (now > LONGEST || (spoken > 0.25 && quiet > PAUSE) || (spoken < 0.15 && now > PATIENCE)) finish()
  }
  return { stop: () => { spoken = Math.max(spoken, samples / ctx.sampleRate > 0.4 ? 0.2 : 0); finish() }, done }
}

async function resample(chunks, samples, rate) {
  const off = new OfflineAudioContext(1, Math.ceil(samples * 16000 / rate), 16000)
  const buffer = off.createBuffer(1, samples, rate)
  let at = 0
  for (const c of chunks) { buffer.copyToChannel(c, 0, at); at += c.length }
  const source = off.createBufferSource()
  source.buffer = buffer
  source.connect(off.destination)
  source.start()
  return (await off.startRendering()).getChannelData(0)
}

function toWav(audio) {
  const view = new DataView(new ArrayBuffer(44 + audio.length * 2))
  const text = (at, s) => [...s].forEach((c, i) => view.setUint8(at + i, c.charCodeAt(0)))
  text(0, 'RIFF'); view.setUint32(4, 36 + audio.length * 2, true); text(8, 'WAVEfmt ')
  view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true)
  view.setUint32(24, 16000, true); view.setUint32(28, 32000, true); view.setUint16(32, 2, true); view.setUint16(34, 16, true)
  text(36, 'data'); view.setUint32(40, audio.length * 2, true)
  let peak = 0.05
  for (const x of audio) peak = Math.max(peak, Math.abs(x))
  audio.forEach((x, i) => view.setInt16(44 + i * 2, x / peak * 0.9 * 32767, true))
  return new Blob([view], { type: 'audio/wav' })
}
