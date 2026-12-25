// Knows when somebody has finished talking, also in the middle of a market.
// It gets the average power of every 50 ms of sound and compares each quarter second with the loudest one so far.
export const FRAME = 0.05
const WINDOW = 5, PAUSE = 22, PATIENCE = 120, LONGEST = 180      // in frames: 0.25 s, 1.1 s, 6 s and 9 s
const VOICE = 6, LOUD = 9.5                                       // in dB
const dB = (a, b) => 10 * Math.log10((a + 1e-12) / (b + 1e-12))

export function ears() {
  const frames = [], smooth = []
  let best = 0, low = Infinity
  const contrast = () => (best > 2e-6 ? dB(best, low) : 0)
  return {
    // 'done' when the talking has stopped, 'nobody' when no voice stands out, undefined to keep listening
    hear(power) {
      frames.push(power)
      if (frames.length < WINDOW) return
      const now = frames.slice(-WINDOW).reduce((a, b) => a + b) / WINDOW
      smooth.push(now)
      best = Math.max(best, now)
      low = Math.min(low, now)
      const c = contrast(), drop = Math.min(15, Math.max(5, c / 2))
      if (c >= VOICE && smooth.length > PAUSE && smooth.slice(-PAUSE).every(p => dB(best, p) > drop)) return 'done'
      if (frames.length >= LONGEST) return c >= VOICE ? 'done' : 'nobody'
      if (frames.length >= PATIENCE && c < VOICE) return 'nobody'
    },
    // The crowd is about as loud as the voice, so a price heard here needs a second look.
    get loud() { return contrast() < LOUD },
  }
}
