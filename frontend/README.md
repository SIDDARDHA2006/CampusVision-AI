# CampusVision AI frontend

The React + Vite + Tailwind CSS frontend communicates with the FastAPI backend
through `/api`.

## Run locally

From the project root, install the Python requirements and start the backend
following the [main README](../README.md#run-the-application). Then, in a
separate terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open [http://localhost:5173](http://localhost:5173). During development, Vite
forwards `/api` requests to `http://127.0.0.1:8000`.

To connect to a different backend, set `VITE_API_URL` in a local
`frontend/.env.local` file. Do not commit environment files containing
credentials.

## Build

```bash
npm ci
npm run build
```

The production bundle is written to `dist/`, which is ignored by Git.
