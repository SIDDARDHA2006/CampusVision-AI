import { useEffect, useState } from 'react'
import { NavLink, Outlet } from 'react-router-dom'
import { api } from '../api.js'

const linkClass = ({ isActive }) =>
  `px-3 py-2 text-sm font-medium border-b-2 ${
    isActive ? 'border-trace text-ink' : 'border-transparent text-graphite hover:text-ink'
  }`

export default function Layout() {
  const [health, setHealth] = useState(null) // null = checking, false = offline
  useEffect(() => {
    let alive = true
    api
      .health()
      .then((h) => alive && setHealth(h))
      .catch(() => alive && setHealth(false))
    return () => {
      alive = false
    }
  }, [])

  return (
    <div className="min-h-screen flex flex-col">
      {health && health.mode === 'demo' && (
        <div className="bg-alert text-white text-sm text-center px-4 py-2" role="status">
          Demo mode: the backend returns placeholder images, not AI renders.
        </div>
      )}
      <header className="border-b border-rule bg-paper">
        <div className="max-w-6xl mx-auto px-5 flex items-center justify-between h-16">
          <NavLink to="/" className="font-display font-bold text-lg tracking-tight">
            CampusVision AI
          </NavLink>
          <nav className="flex items-center gap-1" aria-label="Main">
            <NavLink to="/" end className={linkClass}>Home</NavLink>
            <NavLink to="/workspace" className={linkClass}>Workspace</NavLink>
            <NavLink to="/history" className={linkClass}>History</NavLink>
            <NavLink to="/about" className={linkClass}>About</NavLink>
            <span
              className="ml-3 hidden sm:inline-flex items-center gap-2 text-xs text-graphite"
              title={health ? `Device: ${health.device}` : ''}
            >
              <span
                className={`w-2 h-2 rounded-full ${
                  health === null ? 'bg-rule' : health ? 'bg-leaf' : 'bg-alert'
                }`}
              />
              {health === null ? 'Checking server' : health ? `Server online (${health.mode})` : 'Server offline'}
            </span>
          </nav>
        </div>
      </header>
      <main className="flex-1">
        <Outlet />
      </main>
      <footer className="border-t border-rule text-sm text-graphite">
        <div className="max-w-6xl mx-auto px-5 py-6">
          CampusVision AI is a student project. It uses pretrained Stable Diffusion and ControlNet models and does not train its own.
        </div>
      </footer>
    </div>
  )
}
