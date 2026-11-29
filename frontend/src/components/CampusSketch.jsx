// A hand-built line drawing of a campus street view, used on the landing page.
// Each element uses pathLength="1" so the CSS "draw-in" animation can trace it.

const windowGrid = (x0, y0, cols, rows, dx, dy, w, h) => {
  const out = []
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const x = x0 + c * dx
      const y = y0 + r * dy
      out.push(`M${x} ${y}h${w}v${h}h${-w}z`)
    }
  }
  return out
}

const tree = (cx, base, r) => [
  `M${cx} ${base}V${base - r - 8}`,
  `M${cx - r} ${base - r - 8}a${r} ${r} 0 1 1 ${2 * r} 0a${r} ${r} 0 1 1 ${-2 * r} 0z`,
]

const PATHS = [
  'M0 300H600',
  'M0 338H600',
  'M40 124H230V300H40z',
  'M40 124L60 102H210L230 124',
  ...windowGrid(62, 146, 3, 3, 56, 48, 34, 30),
  'M330 300V170L420 112L510 170V300',
  'M404 300V246H436V300',
  'M352 200h34v32h-34z',
  'M454 200h34v32h-34z',
  ...tree(268, 300, 22),
  ...tree(566, 300, 20),
  'M420 300C420 318 392 324 360 338',
  'M134 300C134 318 170 326 200 338',
]

export default function CampusSketch({ className = '' }) {
  return (
    <svg
      viewBox="0 0 600 360"
      role="img"
      aria-label="Line sketch of two campus buildings, trees and a road"
      className={className}
      fill="none"
      stroke="#0F1B2D"
      strokeWidth="2.2"
      strokeLinecap="round"
      strokeLinejoin="round"
    >
      {PATHS.map((d, i) => (
        <path key={i} d={d} pathLength="1" style={{ animationDelay: `${i * 0.05}s` }} />
      ))}
    </svg>
  )
}
