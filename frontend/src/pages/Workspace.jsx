import { useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'
import { api, assetUrl } from '../api.js'
import Compare from '../components/Compare.jsx'

const DEFAULT_FORM = {
  prompt: '',
  style: 'daylight',
  mode: 'scribble',
  quality: 'standard',
  guidance_scale: 7.5,
  control_strength: 1.2,
  num_variations: 1,
  seed: '',
}

const MODE_HELP = {
  scribble: 'Scribble: best for hand-drawn sketches.',
  canny: 'Canny: best for clean digital line art. Downloads a second model the first time.',
}

function Field({ label, hint, children }) {
  return (
    <label className="block">
      <span className="block text-sm font-semibold">{label}</span>
      {children}
      {hint && <span className="block mt-1 text-xs text-graphite">{hint}</span>}
    </label>
  )
}

const inputClass = 'mt-1 w-full border border-rule bg-white px-3 py-2 text-sm'

export default function Workspace() {
  // "Render again" on a history entry sends its settings and sketch here.
  const location = useLocation()
  const prefill = useRef(location.state?.prefill ?? null)
  const [options, setOptions] = useState(null)
  const [optionsError, setOptionsError] = useState('')
  const [form, setForm] = useState(DEFAULT_FORM)
  const [upload, setUpload] = useState(prefill.current?.upload ?? null)
  const [uploading, setUploading] = useState(false)
  const [dragging, setDragging] = useState(false)
  const [busy, setBusy] = useState(false)
  const [elapsed, setElapsed] = useState(0)
  const [result, setResult] = useState(null)
  const [selected, setSelected] = useState(1)
  const [showControl, setShowControl] = useState(false)
  const [error, setError] = useState('')
  const fileInput = useRef(null)

  useEffect(() => {
    api
      .options()
      .then((o) => {
        setOptions(o)
        setForm((f) => ({ ...f, ...o.defaults, seed: f.seed, ...(prefill.current?.form ?? {}) }))
      })
      .catch((e) => setOptionsError(e.message))
  }, [])

  useEffect(() => {
    if (!busy) return undefined
    setElapsed(0)
    const id = setInterval(() => setElapsed((s) => s + 1), 1000)
    return () => clearInterval(id)
  }, [busy])

  const set = (key, value) => setForm((f) => ({ ...f, [key]: value }))

  async function handleFile(file) {
    if (!file) return
    setError('')
    const maxMb = options?.limits?.max_upload_mb ?? 10
    if (file.size > maxMb * 1024 * 1024) {
      setError(`That file is larger than ${maxMb} MB. Use a smaller image.`)
      return
    }
    setUploading(true)
    try {
      const data = await api.upload(file)
      setUpload(data)
      setResult(null)
      setShowControl(false)
    } catch (e) {
      setError(e.message)
    } finally {
      setUploading(false)
    }
  }

  async function generate() {
    if (!upload) return
    setError('')
    let seed = null
    if (form.seed !== '') {
      seed = Number(form.seed)
      if (!Number.isInteger(seed) || seed < 0) {
        setError('Seed must be a whole number, 0 or higher. Leave it empty for a random seed.')
        return
      }
    }
    setBusy(true)
    try {
      const data = await api.generate({
        upload_id: upload.upload_id,
        prompt: form.prompt,
        style: form.style,
        mode: form.mode,
        quality: form.quality,
        guidance_scale: Number(form.guidance_scale),
        control_strength: Number(form.control_strength),
        num_variations: Number(form.num_variations),
        seed,
      })
      setResult(data)
      setSelected(1)
      setShowControl(false)
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  const current = result?.images.find((i) => i.index === selected)
  const maxVariations = options?.limits?.max_variations ?? 4

  return (
    <div className="max-w-6xl mx-auto px-5 py-10">
      <h1 className="font-display font-bold text-3xl">Workspace</h1>

      {optionsError && (
        <p className="mt-4 border border-alert text-alert px-4 py-3 text-sm" role="alert">
          {optionsError}
        </p>
      )}

      <div className="mt-8 grid lg:grid-cols-[360px_1fr] gap-8">
        {/* Left column: sketch and settings */}
        <div className="space-y-6">
          <section>
            <h2 className="font-display font-bold text-lg">1. Sketch</h2>
            <div
              onDragOver={(e) => {
                e.preventDefault()
                setDragging(true)
              }}
              onDragLeave={() => setDragging(false)}
              onDrop={(e) => {
                e.preventDefault()
                setDragging(false)
                handleFile(e.dataTransfer.files?.[0])
              }}
              className={`mt-2 border-2 border-dashed p-4 text-center ${
                dragging ? 'border-trace bg-white' : 'border-rule'
              }`}
            >
              {upload ? (
                <img
                  src={assetUrl(upload.preview_url)}
                  alt="Your uploaded sketch"
                  className="mx-auto max-h-52 bg-white border border-rule"
                />
              ) : (
                <p className="text-sm text-graphite py-6">Drop a sketch here</p>
              )}
              <button
                type="button"
                onClick={() => fileInput.current?.click()}
                disabled={uploading}
                className="mt-3 border border-ink px-4 py-2 text-sm font-semibold hover:bg-white disabled:opacity-50"
              >
                {uploading ? 'Uploading' : upload ? 'Choose another sketch' : 'Choose a sketch'}
              </button>
              <input
                ref={fileInput}
                type="file"
                accept="image/png,image/jpeg,image/webp"
                className="hidden"
                onChange={(e) => {
                  handleFile(e.target.files?.[0])
                  e.target.value = ''
                }}
              />
              {upload && (
                <p className="mt-2 text-xs text-graphite">
                  {upload.width ? `${upload.filename}, ${upload.width} x ${upload.height} px` : upload.filename}
                </p>
              )}
              <p className="mt-2 text-xs text-graphite">
                PNG, JPEG or WEBP, up to {options?.limits?.max_upload_mb ?? 10} MB.
              </p>
            </div>
          </section>

          <section className="space-y-4">
            <h2 className="font-display font-bold text-lg">2. Describe the render</h2>
            <Field label="Prompt" hint={`${form.prompt.length} of ${options?.limits?.max_prompt_chars ?? 300} characters. Empty uses "modern university campus".`}>
              <textarea
                rows={3}
                maxLength={options?.limits?.max_prompt_chars ?? 300}
                value={form.prompt}
                onChange={(e) => set('prompt', e.target.value)}
                placeholder="Brick library with a clock tower, students on the lawn"
                className={inputClass}
              />
            </Field>
            <Field label="Style">
              <select value={form.style} onChange={(e) => set('style', e.target.value)} className={inputClass}>
                {(options?.styles ?? [{ id: 'daylight', label: 'Clear daylight' }]).map((s) => (
                  <option key={s.id} value={s.id}>{s.label}</option>
                ))}
              </select>
            </Field>
            <Field label="Quality" hint="Higher quality uses more steps and takes longer.">
              <select value={form.quality} onChange={(e) => set('quality', e.target.value)} className={inputClass}>
                {(options?.qualities ?? [{ id: 'standard', steps: 25 }]).map((q) => (
                  <option key={q.id} value={q.id}>{q.id} ({q.steps} steps)</option>
                ))}
              </select>
            </Field>
            <Field label="Variations" hint="Each variation is a separate render and adds to the wait.">
              <select
                value={form.num_variations}
                onChange={(e) => set('num_variations', Number(e.target.value))}
                className={inputClass}
              >
                {Array.from({ length: maxVariations }, (_, i) => i + 1).map((n) => (
                  <option key={n} value={n}>{n}</option>
                ))}
              </select>
            </Field>

            <details className="border border-rule bg-white px-3 py-2">
              <summary className="cursor-pointer text-sm font-semibold">Advanced settings</summary>
              <div className="mt-3 space-y-4">
                <Field label="Line map mode" hint={MODE_HELP[form.mode]}>
                  <select value={form.mode} onChange={(e) => set('mode', e.target.value)} className={inputClass}>
                    {(options?.modes ?? ['scribble', 'canny']).map((m) => (
                      <option key={m} value={m}>{m}</option>
                    ))}
                  </select>
                </Field>
                <Field label={`Prompt guidance: ${Number(form.guidance_scale).toFixed(1)}`} hint="How closely the image follows your text.">
                  <input
                    type="range" min="1" max="20" step="0.5"
                    value={form.guidance_scale}
                    onChange={(e) => set('guidance_scale', e.target.value)}
                    className="w-full"
                  />
                </Field>
                <Field label={`Sketch strength: ${Number(form.control_strength).toFixed(1)}`} hint="How closely the image follows your lines. Default 1.2 held the layout in our tests.">
                  <input
                    type="range" min="0" max="2" step="0.1"
                    value={form.control_strength}
                    onChange={(e) => set('control_strength', e.target.value)}
                    className="w-full"
                  />
                </Field>
                <Field label="Seed" hint="Leave empty for a random seed. Reuse a seed to repeat a result.">
                  <input
                    type="number" min="0" step="1"
                    value={form.seed}
                    onChange={(e) => set('seed', e.target.value)}
                    className={inputClass}
                  />
                </Field>
              </div>
            </details>
          </section>

          <button
            type="button"
            onClick={generate}
            disabled={!upload || busy || uploading}
            className="w-full bg-trace text-white font-semibold px-5 py-3 hover:bg-ink disabled:opacity-40 disabled:hover:bg-trace"
          >
            {busy ? 'Rendering' : 'Generate render'}
          </button>
          {!upload && <p className="text-xs text-graphite -mt-3">Upload a sketch first.</p>}
        </div>

        {/* Right column: status and results */}
        <div>
          {error && (
            <p className="mb-4 border border-alert text-alert px-4 py-3 text-sm" role="alert">
              {error}
            </p>
          )}

          {busy && (
            <div className="border border-rule bg-white p-6" role="status">
              <p className="font-semibold">Rendering, {elapsed} s</p>
              <p className="mt-2 text-sm text-graphite">
                Keep this page open. The first render after the server starts also loads the model and can take several minutes. Later renders are much faster.
              </p>
            </div>
          )}

          {!busy && !result && (
            <div className="border border-rule border-dashed p-10 text-center text-graphite">
              Your render will appear here. Upload a sketch, then choose Generate render.
            </div>
          )}

          {!busy && result && current && upload && (
            <div className="space-y-4">
              {result.backend === 'demo' && (
                <p className="bg-alert text-white text-sm px-4 py-2">
                  This is a placeholder image from demo mode. It was not generated by AI.
                </p>
              )}

              <Compare
                before={assetUrl(showControl ? result.control_map_url : upload.preview_url)}
                after={assetUrl(current.url)}
                beforeLabel={showControl ? 'Line map the model saw' : 'Sketch'}
                afterLabel={`Render ${current.index}`}
              />

              {result.images.length > 1 && (
                <div className="flex flex-wrap gap-2" role="group" aria-label="Variations">
                  {result.images.map((img) => (
                    <button
                      key={img.index}
                      type="button"
                      onClick={() => setSelected(img.index)}
                      aria-pressed={img.index === selected}
                      className={`px-3 py-1.5 text-sm border ${
                        img.index === selected ? 'bg-ink text-white border-ink' : 'border-rule bg-white hover:border-ink'
                      }`}
                    >
                      Variation {img.index}
                    </button>
                  ))}
                </div>
              )}

              <div className="flex flex-wrap items-center gap-3">
                <a
                  href={assetUrl(current.download_url)}
                  className="bg-ink text-white font-semibold px-4 py-2 text-sm hover:bg-trace"
                >
                  Download render {current.index}
                </a>
                <label className="text-sm flex items-center gap-2">
                  <input type="checkbox" checked={showControl} onChange={(e) => setShowControl(e.target.checked)} />
                  Compare with the line map instead of the sketch
                </label>
              </div>

              <dl className="grid sm:grid-cols-2 gap-x-6 gap-y-2 text-sm border-t border-rule pt-4">
                <div><dt className="text-graphite">Seed</dt><dd className="font-semibold">{current.seed}</dd></div>
                <div><dt className="text-graphite">Device</dt><dd className="font-semibold">{result.device}</dd></div>
                <div>
                  <dt className="text-graphite">Time</dt>
                  <dd className="font-semibold">
                    {result.timings.generation_seconds} s generating, {result.timings.load_seconds} s loading the model
                  </dd>
                </div>
                <div className="sm:col-span-2"><dt className="text-graphite">Prompt sent to the model</dt><dd>{result.prompt}</dd></div>
                {result.notes && (
                  <div className="sm:col-span-2"><dt className="text-graphite">Notes</dt><dd>{result.notes}</dd></div>
                )}
              </dl>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
