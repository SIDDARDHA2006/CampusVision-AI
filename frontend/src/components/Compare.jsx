import { useState } from 'react'

// Before/after slider. "before" is clipped on top of "after".
export default function Compare({ before, after, beforeLabel = 'Sketch', afterLabel = 'Render' }) {
  const [pos, setPos] = useState(50)
  const [ratio, setRatio] = useState(4 / 3)

  return (
    <div>
      <div
        className="relative w-full overflow-hidden border border-rule bg-white select-none"
        style={{ aspectRatio: ratio }}
      >
        <img
          src={after}
          alt={afterLabel}
          className="absolute inset-0 w-full h-full object-cover"
          onLoad={(e) => {
            const { naturalWidth: w, naturalHeight: h } = e.currentTarget
            if (w && h) setRatio(w / h)
          }}
        />
        <img
          src={before}
          alt={beforeLabel}
          className="absolute inset-0 w-full h-full object-cover bg-white"
          style={{ clipPath: `inset(0 ${100 - pos}% 0 0)` }}
        />
        <div
          className="absolute top-0 bottom-0 w-0.5 bg-trace pointer-events-none"
          style={{ left: `${pos}%` }}
        />
        <span className="absolute top-2 left-2 bg-ink text-white text-xs px-2 py-1">{beforeLabel}</span>
        <span className="absolute top-2 right-2 bg-ink text-white text-xs px-2 py-1">{afterLabel}</span>
        <input
          type="range"
          min="0"
          max="100"
          value={pos}
          onChange={(e) => setPos(Number(e.target.value))}
          aria-label="Compare sketch and render"
          className="absolute inset-0 w-full h-full opacity-0 cursor-ew-resize"
        />
      </div>
      <p className="mt-2 text-xs text-graphite">Drag across the image, or use the left and right arrow keys, to compare.</p>
    </div>
  )
}
