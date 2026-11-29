import { Link } from 'react-router-dom'
import CampusSketch from '../components/CampusSketch.jsx'

const STEPS = [
  ['Upload a sketch', 'A pen or pencil drawing of buildings, roads and open space. PNG, JPEG or WEBP, up to 10 MB.'],
  ['Describe it and pick a style', 'Add a short prompt such as "brick library with a clock tower", then choose lighting and mood.'],
  ['Compare and download', 'Slide between your sketch and the render. Ask for up to four variations and keep the best.'],
]

export default function Home() {
  return (
    <div>
      <section className="grid-paper border-b border-rule">
        <div className="max-w-6xl mx-auto px-5 py-14 md:py-20 grid md:grid-cols-2 gap-10 items-center">
          <div>
            <h1 className="font-display font-bold text-4xl md:text-5xl leading-tight tracking-tight">
              Turn a campus sketch into a rendered view.
            </h1>
            <p className="mt-5 text-lg text-graphite max-w-md">
              Upload a hand-drawn layout. CampusVision keeps your buildings, paths and roads where you drew them and generates a photorealistic image from them.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link to="/workspace" className="bg-trace text-white font-semibold px-5 py-3 hover:bg-ink">
                Open the workspace
              </Link>
              <Link to="/about" className="border border-ink font-semibold px-5 py-3 hover:bg-white">
                How it works
              </Link>
            </div>
          </div>
          <div className="bg-white border border-rule p-4">
            <CampusSketch className="w-full h-auto" />
            <p className="mt-2 text-xs text-graphite">The kind of sketch the workspace expects: simple outlines, no shading.</p>
          </div>
        </div>
      </section>

      <section className="max-w-6xl mx-auto px-5 py-14">
        <h2 className="font-display font-bold text-2xl">Three steps</h2>
        <ol className="mt-6 grid md:grid-cols-3 gap-8">
          {STEPS.map(([title, text], i) => (
            <li key={title} className="border-t-2 border-ink pt-4">
              <p className="text-sm text-graphite">Step {i + 1}</p>
              <h3 className="font-display font-bold text-lg mt-1">{title}</h3>
              <p className="mt-2 text-graphite">{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="border-t border-rule bg-white">
        <div className="max-w-6xl mx-auto px-5 py-14 grid md:grid-cols-2 gap-10">
          <div>
            <h2 className="font-display font-bold text-2xl">What to expect</h2>
            <p className="mt-3 text-graphite max-w-md">
              Your lines steer the layout, but the model invents what a sketch cannot show, such as materials and road markings.
            </p>
          </div>
          <ul className="space-y-3 text-graphite">
            <li>Street-level sketches work best. Top-down plans have not been tested yet.</li>
            <li>Roads and small details can come out ambiguous. Naming them in the prompt helps.</li>
            <li>On an Apple-silicon MacBook, one 512 px render took about 14 seconds once the model was loaded. The first render after starting the server takes longer.</li>
          </ul>
        </div>
      </section>
    </div>
  )
}
