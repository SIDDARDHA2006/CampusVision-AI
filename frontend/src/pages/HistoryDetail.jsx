import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api, assetUrl } from '../api.js'
import Compare from '../components/Compare.jsx'
import { DEFAULT_PROMPT_TEXT, formatDate, styleLabel } from '../format.js'

export default function HistoryDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const [options, setOptions] = useState(null)
  const [item, setItem] = useState(null)
  const [error, setError] = useState('')
  const [selected, setSelected] = useState(1)
  const [showControl, setShowControl] = useState(false)
  const [deleting, setDeleting] = useState(false)
  const [sketchMissing, setSketchMissing] = useState(false)

  useEffect(() => {
    api.options().then(setOptions).catch(() => {})
  }, [])

  useEffect(() => {
    let alive = true
    setItem(null)
    setError('')
    setSelected(1)
    setSketchMissing(false)
    api
      .historyItem(id)
      .then((data) => alive && setItem(data))
      .catch((e) => alive && setError(e.message))
    return () => {
      alive = false
    }
  }, [id])

  // Check that the original sketch still exists before offering a comparison.
  useEffect(() => {
    if (!item?.sketch_url) return
    const probe = new Image()
    probe.onerror = () => setSketchMissing(true)
    probe.src = assetUrl(item.sketch_url)
  }, [item])

  async function remove() {
    if (!window.confirm('Delete this render and its images? This cannot be undone.')) return
    setDeleting(true)
    try {
      await api.deleteHistory(id)
      navigate('/history')
    } catch (e) {
      setError(e.message)
      setDeleting(false)
    }
  }

  function renderAgain() {
    const hasSketch = item.sketch_url && !sketchMissing
    navigate('/workspace', {
      state: {
        prefill: {
          form: {
            prompt: item.prompt,
            style: item.style,
            mode: item.mode,
            quality: item.quality,
            guidance_scale: item.guidance_scale,
            control_strength: item.control_strength,
            num_variations: item.num_variations,
            seed: String(item.seeds[0] ?? ''),
          },
          upload: hasSketch
            ? { upload_id: item.upload_id, preview_url: item.sketch_url, filename: 'Sketch from history' }
            : null,
        },
      },
    })
  }

  if (error && !item) {
    return (
      <div className="max-w-3xl mx-auto px-5 py-14">
        <p className="border border-alert text-alert px-4 py-3 text-sm" role="alert">{error}</p>
        <Link to="/history" className="mt-4 inline-block font-semibold underline">Back to history</Link>
      </div>
    )
  }
  if (!item) {
    return <div className="max-w-3xl mx-auto px-5 py-14 text-graphite" role="status">Loading</div>
  }

  const current = item.images.find((i) => i.index === selected) ?? item.images[0]
  const canCompare = item.sketch_url && !sketchMissing
  const before = showControl ? item.control_map_url : item.sketch_url

  return (
    <div className="max-w-6xl mx-auto px-5 py-10">
      <Link to="/history" className="text-sm font-semibold underline">Back to history</Link>
      <h1 className="mt-3 font-display font-bold text-3xl">{item.prompt || DEFAULT_PROMPT_TEXT}</h1>
      <p className="mt-1 text-graphite">
        {styleLabel(item.style, options)}, made {formatDate(item.created_at)}
      </p>

      {error && (
        <p className="mt-4 border border-alert text-alert px-4 py-3 text-sm" role="alert">{error}</p>
      )}
      {item.backend === 'demo' && (
        <p className="mt-4 bg-alert text-white text-sm px-4 py-2">
          This entry was made in demo mode. The image is a placeholder, not an AI render.
        </p>
      )}

      <div className="mt-6 grid lg:grid-cols-[1fr_340px] gap-8">
        <div className="space-y-4">
          {canCompare ? (
            <Compare
              before={assetUrl(before)}
              after={assetUrl(current.url)}
              beforeLabel={showControl ? 'Line map the model saw' : 'Sketch'}
              afterLabel={`Render ${current.index}`}
            />
          ) : (
            <div>
              <img
                src={assetUrl(current.url)}
                alt={`Render ${current.index}`}
                className="w-full border border-rule bg-white"
              />
              <p className="mt-2 text-xs text-graphite">
                The original sketch is not available for this entry, so there is nothing to compare.
              </p>
            </div>
          )}

          {item.images.length > 1 && (
            <div className="flex flex-wrap gap-2" role="group" aria-label="Variations">
              {item.images.map((img) => (
                <button
                  key={img.index}
                  type="button"
                  onClick={() => setSelected(img.index)}
                  aria-pressed={img.index === current.index}
                  className={`px-3 py-1.5 text-sm border ${
                    img.index === current.index ? 'bg-ink text-white border-ink' : 'border-rule bg-white hover:border-ink'
                  }`}
                >
                  Variation {img.index}
                </button>
              ))}
            </div>
          )}

          <div className="flex flex-wrap items-center gap-3">
            <a href={assetUrl(current.download_url)} className="bg-ink text-white font-semibold px-4 py-2 text-sm hover:bg-trace">
              Download render {current.index}
            </a>
            {canCompare && (
              <label className="text-sm flex items-center gap-2">
                <input type="checkbox" checked={showControl} onChange={(e) => setShowControl(e.target.checked)} />
                Compare with the line map instead of the sketch
              </label>
            )}
          </div>
        </div>

        <aside>
          <h2 className="font-display font-bold text-lg">Settings used</h2>
          <dl className="mt-3 space-y-2 text-sm">
            {[
              ['Style', styleLabel(item.style, options)],
              ['Quality', item.quality],
              ['Line map mode', item.mode],
              ['Prompt guidance', item.guidance_scale],
              ['Sketch strength', item.control_strength],
              ['Seeds', item.seeds.join(', ')],
              ['Device', item.device],
              ['Time', `${item.generation_seconds} s generating, ${item.load_seconds} s loading the model`],
            ].map(([label, value]) => (
              <div key={label} className="flex justify-between gap-4 border-b border-rule pb-2">
                <dt className="text-graphite">{label}</dt>
                <dd className="font-semibold text-right">{value}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-4 text-xs text-graphite">Prompt sent to the model:</p>
          <p className="text-sm">{item.full_prompt}</p>

          <div className="mt-6 flex flex-col gap-3">
            <button
              type="button"
              onClick={renderAgain}
              className="bg-trace text-white font-semibold px-4 py-2 text-sm hover:bg-ink"
            >
              Render again with these settings
            </button>
            <button
              type="button"
              onClick={remove}
              disabled={deleting}
              className="border border-alert text-alert font-semibold px-4 py-2 text-sm hover:bg-white disabled:opacity-50"
            >
              {deleting ? 'Deleting' : 'Delete this render'}
            </button>
          </div>
        </aside>
      </div>
    </div>
  )
}
