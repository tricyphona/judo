export const FINAL_MAT_PENDING = 'De definitieve mat wordt nog bepaald.'
export const SCHEDULE_PENDING = 'Het schema wordt nog gemaakt. De definitieve matten volgen later.'
export const SOME_FINAL_MAT_PENDING = 'Voor sommige wedstrijden is de definitieve mat nog niet bekend.'

export function isKnownMat(mat) {
  return Number.isInteger(mat) && mat > 0
}

export function knownMatNumbers(values) {
  return [...new Set(values.filter(isKnownMat))].sort((a, b) => a - b)
}

export function matLabel(mat) {
  return isKnownMat(mat) ? `Mat ${mat}` : 'Mat TBD'
}

export function pendingMatState(entries) {
  if (!entries.length) return 'none'
  const pending = entries.filter((entry) => !isKnownMat(entry.mat)).length
  if (pending === entries.length) return 'all'
  return pending ? 'some' : 'none'
}
