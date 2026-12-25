// Playing clips, and listening through the microphone.
import { ears, FRAME } from './ears.js'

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

// A coin on the counter, for a right answer.
let bell
export function ting() {
  try {
    bell ||= new AudioContext()
    bell.resume()
    const now = bell.currentTime
    for (const [pitch, loud, long] of [[2950, 0.05, 0.5], [4420, 0.03, 0.35], [7080, 0.015, 0.2]]) {
      const tone = bell.createOscillator(), volume = bell.createGain()
      tone.frequency.value = pitch
      volume.gain.setValueAtTime(0, now)
      volume.gain.linearRampToValueAtTime(loud, now + 0.004)
      volume.gain.exponentialRampToValueAtTime(0.0001, now + long)
      tone.connect(volume).connect(bell.destination)
      tone.start(now)
      tone.stop(now + long)
    }
  } catch { /* it is only a sound */ }
}

const TAP = `registerProcessor('tap', class extends AudioWorkletProcessor {
  process([input]) { if (input[0]) this.port.postMessage(input[0].slice()); return true }
})`

// Records until the talking stops. onLevel gets the loudness, 0 to 1. Returns { stop, done }.
// The browser's own noise filter is off: it hides the crowd, and then nobody can tell that the place was too loud.
// done resolves with { wav, loud }: a 16 kHz mono WAV, and whether the place was about as loud as the voice.
// It resolves with null if nobody spoke.
export async function listen(onLevel) {
  stop()
  const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, noiseSuppression: false, autoGainControl: false, echoCancellation: false } })
  const ctx = new AudioContext()
  await ctx.resume()
  await ctx.audioWorklet.addModule(URL.createObjectURL(new Blob([TAP], { type: 'text/javascript' })))
  const tap = new AudioWorkletNode(ctx, 'tap', { numberOfOutputs: 0 })
  ctx.createMediaStreamSource(stream).connect(tap)

  const chunks = [], ear = ears(), size = ctx.sampleRate * FRAME
  let samples = 0, sum = 0, count = 0, finish
  const done = new Promise(r => { finish = r }).then(async verdict => {
    tap.port.onmessage = null
    stream.getTracks().forEach(t => t.stop())
    const rate = ctx.sampleRate
    await ctx.close()
    onLevel(0)
    return verdict === 'done' && samples ? { wav: toWav(await resample(chunks, samples, rate)), loud: ear.loud } : null
  })
  tap.port.onmessage = ({ data }) => {
    chunks.push(data)
    samples += data.length
    for (const x of data) sum += x * x
    count += data.length
    if (count < size) return
    const power = sum / count
    sum = count = 0
    onLevel(Math.min(1, Math.sqrt(power) * 9))
    const verdict = ear.hear(power)
    if (verdict) finish(verdict)
  }
  return { stop: () => finish('done'), done }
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
