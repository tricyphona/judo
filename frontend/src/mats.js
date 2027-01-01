import { t } from './i18n.js'

// Translation keys are resolved at render time so locale changes stay reactive.
export const FINAL_MAT_PENDING = 'mat.finalPending'
export const SCHEDULE_PENDING = 'mat.schedulePending'
export const SOME_FINAL_MAT_PENDING = 'mat.somePending'

export function isKnownMat(mat) {
  return Number.isInteger(mat) && mat > 0
}

export function knownMatNumbers(values) {
  return [...new Set(values.filter(isKnownMat))].sort((a, b) => a - b)
}

export function matLabel(mat) {
  return isKnownMat(mat) ? t('mat.number', { number: mat }) : t('mat.unknown')
}

export function pendingMatState(entries) {
  if (!entries.length) return 'none'
  const pending = entries.filter((entry) => !isKnownMat(entry.mat)).length
  if (pending === entries.length) return 'all'
  return pending ? 'some' : 'none'
}
