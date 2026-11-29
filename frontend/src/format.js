export function formatDate(iso) {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  return d.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
}

// Style ids look like "modern_glass"; options from the server give nicer labels.
export function styleLabel(id, options) {
  const found = options?.styles?.find((s) => s.id === id)
  if (found) return found.label
  const text = String(id).replace(/_/g, ' ')
  return text.charAt(0).toUpperCase() + text.slice(1)
}

export const DEFAULT_PROMPT_TEXT = 'Default prompt (modern university campus)'
