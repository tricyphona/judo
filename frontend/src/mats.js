export const FINAL_MAT_PENDING = 'The final mat is still being determined.'

export function isKnownMat(mat) {
  return Number.isInteger(mat) && mat > 0
}

export function knownMatNumbers(values) {
  return [...new Set(values.filter(isKnownMat))].sort((a, b) => a - b)
}

export function matLabel(mat) {
  return isKnownMat(mat) ? `Mat ${mat}` : 'Mat TBD'
}
