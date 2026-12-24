const STORAGE_KEY = 'judo_mgr_manual_mats'

export function loadManualMats(storage) {
  try {
    const saved = storage.getItem(STORAGE_KEY)
    if (saved === null) return null
    const parsed = JSON.parse(saved)
    if (!Array.isArray(parsed)) return null
    if (!parsed.every((mat) => Number.isInteger(mat) && mat > 0)) return null
    return [...new Set(parsed)]
  } catch {
    return null
  }
}

export function saveManualMats(storage, mats) {
  storage.setItem(STORAGE_KEY, JSON.stringify(mats))
}
