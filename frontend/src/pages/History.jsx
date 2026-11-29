import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, assetUrl } from '../api.js'
import { DEFAULT_PROMPT_TEXT, formatDate, styleLabel } from '../format.js'

const PAGE = 12

export default function History() {
  const [options, setOptions] = useState(null)
  const [input, setInput] = useState('')
  const [query, setQuery] = useState('')
  const [items, setItems] = useState([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [loadingMore, setLoadingMore] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api.options().then(setOptions).catch(() => {})
  }, [])

  // Wait for a short pause in typing before searching.
  useEffect(() => {
    const id = setTimeout(() => setQuery(input), 300)
    return () => clearTimeout(id)
  }, [input])

  useEffect(() => {
    let alive = true
    setLoading(true)
    setError('')
    api
      .history({ q: query, limit: PAGE, offset: 0 })
      .then((data) => {
        if (!alive) return
        setItems(data.items)
        setTotal(data.total)
      })
      .catch((e) => alive && setError(e.message))
      .finally(() => alive && setLoading(false))
    return () => {
      alive = false
    }
  }, [query])

  async function showMore() {
    setLoadingMore(true)
    try {
      const data = await api.history({ q: query, limit: PAGE, offset: items.length })
      setItems((prev) => [...prev, ...data.items])
      setTotal(data.total)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoadingMore(false)
    }
  }

  return (
    <div className="max-w-6xl mx-auto px-5 py-10">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display font-bold text-3xl">History</h1>
          <p className="mt-1 text-graphite">Every render you have made, newest first.</p>
        </div>
        <label className="block w-full sm:w-72">
          <span className="block text-sm font-semibold">Search prompts and styles</span>
          <input
            type="search"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="library"
            className="mt-1 w-full border border-rule bg-white px-3 py-2 text-sm"
          />
        </label>
      </div>

      {error && (
        <p className="mt-6 border border-alert text-alert px-4 py-3 text-sm" role="alert">{error}</p>
      )}

      {loading && <p className="mt-8 text-graphite" role="status">Loading history</p>}

      {!loading && !error && items.length === 0 && (
        <div className="mt-8 border border-dashed border-rule p-10 text-center text-graphite">
          {query ? (
            <p>No renders match "{query}". Try a different word.</p>
          ) : (
            <>
              <p>No renders yet.</p>
              <Link to="/workspace" className="mt-4 inline-block bg-trace text-white font-semibold px-5 py-3 hover:bg-ink">
                Open the workspace
              </Link>
            </>
          )}
        </div>
      )}

      {items.length > 0 && (
        <>
          <p className="mt-6 text-sm text-graphite">
            Showing {items.length} of {total} {total === 1 ? 'render' : 'renders'}
          </p>
          <ul className="mt-3 grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
            {items.map((item) => (
              <li key={item.generation_id} className="border border-rule bg-white">
                <Link to={`/history/${item.generation_id}`} className="block">
                  <div className="aspect-[4/3] bg-paper overflow-hidden">
                    <img
                      src={assetUrl(item.thumbnail_url)}
                      alt={`Render for ${item.prompt || 'default prompt'}`}
                      loading="lazy"
                      className="w-full h-full object-cover"
                      onError={(e) => {
                        e.currentTarget.style.visibility = 'hidden'
                      }}
                    />
                  </div>
                  <div className="p-4">
                    <p className={`font-semibold ${item.prompt ? '' : 'text-graphite italic'}`}>
                      {item.prompt || DEFAULT_PROMPT_TEXT}
                    </p>
                    <p className="mt-1 text-sm text-graphite">
                      {styleLabel(item.style, options)}, {item.num_variations}{' '}
                      {item.num_variations === 1 ? 'variation' : 'variations'}
                    </p>
                    <p className="mt-1 text-xs text-graphite">
                      {formatDate(item.created_at)}
                      {item.backend === 'demo' && (
                        <span className="ml-2 bg-alert text-white px-1.5 py-0.5">Demo</span>
                      )}
                    </p>
                  </div>
                </Link>
              </li>
            ))}
          </ul>
          {items.length < total && (
            <button
              type="button"
              onClick={showMore}
              disabled={loadingMore}
              className="mt-8 border border-ink px-5 py-2 font-semibold hover:bg-white disabled:opacity-50"
            >
              {loadingMore ? 'Loading' : 'Show more'}
            </button>
          )}
        </>
      )}
    </div>
  )
}
