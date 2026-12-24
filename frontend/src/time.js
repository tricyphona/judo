// Shared time helpers for match entries ({ start_time: ISO datetime string }).

export function matchMinutes(m) {
  const d = new Date(m.start_time)
  return d.getHours() * 60 + d.getMinutes()
}

export function fmtTime(m) {
  return m.start_time.slice(11, 16)
}

// 1 minuten buffer: een wedstrijd telt pas als 'gespeeld' ná starttijd + 1 uur / 60 minuten
export const MATCH_BUFFER_MIN = 60
