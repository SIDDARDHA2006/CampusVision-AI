# CampusVision AI

CampusVision AI turns a campus sketch into a concept visualization using a
Stable Diffusion 1.5 image-to-image pipeline with ControlNet. It includes a
React web interface, a FastAPI backend, sketch preprocessing, generation
history, and a demo mode for trying the workflow without loading an AI model.

> **Important:** AI renders are concept images, not architectural plans or
> construction documents. The project is not a trained campus-specific model;
> results may be inaccurate and should not be treated as factual designs.

## Features

- Upload and validate campus sketches.
- Prepare sketch inputs for Scribble or Canny ControlNet modes.
- Generate and compare multiple render variations, with style and seed options.
- Browse generation history and view or download generated images.
- Use demo mode to test the interface without downloading model weights.

## Requirements

- Python 3.10 or newer (Python 3.11 recommended).
- Node.js 18 or newer and npm.
- Internet access for the first AI model download.
- For AI generation, a GPU is recommended. Apple Silicon can use MPS; NVIDIA
  users need a compatible CUDA/PyTorch setup. CPU generation may be very slow.
- Allow at least 15 GB of free disk space for model downloads and dependencies.

## Setup

Clone the repository, then create and activate a Python environment from its
root:

```bash
git clone https://github.com/SIDDARDHA2006/CampusVision-AI.git
cd CampusVision-AI
```

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

For hardware-specific PyTorch builds, first use the official
[PyTorch installation selector](https://pytorch.org/get-started/locally/) to
install the appropriate `torch` and `torchvision` packages. Then install the
project's Python dependencies:

```bash
pip install -r requirements.txt
```

Create the local configuration file:

```bash
cp .env.example .env
```

The root `.env` file is read by the backend and is intentionally ignored by
Git. Never commit API tokens, passwords, or other secrets.

Install the frontend dependencies:

```bash
cd frontend
npm ci
cd ..
```

## Run the application

1. In the root `.env`, set `DEMO_MODE=true` to try the workflow without loading
   an AI model, or `DEMO_MODE=false` for real generation.
2. In a backend terminal, activate the virtual environment (`source
   .venv/bin/activate` on macOS/Linux or `.venv\Scripts\Activate.ps1` on
   Windows PowerShell), then start the backend from the project root:

   ```bash
   python -m uvicorn app.main:create_app --factory --app-dir backend --reload --port 8000
   ```

3. In a second terminal, start the frontend:

   ```bash
   cd frontend
   npm run dev
   ```

4. Open [http://localhost:5173](http://localhost:5173). The frontend's Vite
   development proxy forwards `/api` requests to the backend at
   `http://127.0.0.1:8000`.

The backend API and interactive OpenAPI documentation are available at
[http://localhost:8000/docs](http://localhost:8000/docs).

On Windows PowerShell, create and activate the environment with
`py -3.11 -m venv .venv` and `.venv\Scripts\Activate.ps1`. Use
`Copy-Item .env.example .env` to create the local configuration file.

## AI generation

Real generation downloads pretrained model weights on first use and requires
the compatible `torch`, `diffusers`, `transformers`, `accelerate`, and
`safetensors` dependencies in the root `requirements.txt`. See
[backend/AI_SETUP.md](backend/AI_SETUP.md) for hardware and model setup notes.

The default model IDs are configurable in `.env`. Some model repositories may
require accepting their terms or authenticating with Hugging Face. Configure
any required Hugging Face credentials in your local environment; do not put
tokens in committed files.

Demo mode exercises upload and interface flows but **does not produce an AI
render**.

## Tests and checks

With the Python environment activated, run the backend test suite from the
project root:

```bash
pytest
```

To check the installed Python libraries and available compute device without
downloading model weights:

```bash
python scripts/check_environment.py
```

To verify that the frontend builds:

```bash
cd frontend
npm ci
npm run build
```

## Repository layout

```text
backend/       FastAPI application, storage services, and API tests
dataset/       Dataset placeholders; local/raw data is not committed
docs/          Project documentation
frontend/      React + Vite web application
ml/            Sketch preprocessing and image-generation pipeline
notebooks/     Optional notebook workflows
outputs/       Local uploads and generated renders (ignored by Git)
sample_sketches/ Small example inputs included with the project
scripts/       Environment and preprocessing helper scripts
```

## Limitations and responsible use

- AI output is stochastic and may alter or invent architectural details.
- Generation quality and runtime depend on the selected models and hardware.
- Do not upload sensitive, private, or personally identifying images.
- Review the applicable licenses and usage terms for Stable Diffusion,
  ControlNet, and any other downloaded model before using generated results.
- This repository does not include model weights or user-generated uploads.

## License

This project is licensed under the MIT License.

You are free to use, modify, and distribute this software, subject to the terms
and conditions of the MIT License.

See the [LICENSE](LICENSE) file for the complete license information.
