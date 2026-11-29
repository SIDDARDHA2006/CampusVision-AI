# Enable real AI generation

CampusVision uses pretrained Stable Diffusion 1.5 and ControlNet models through
Hugging Face Diffusers. The first generation downloads several gigabytes of
model files; allow at least 15 GB of free disk space.

## Hardware and software

- Python 3.10 or newer (3.11 recommended).
- An NVIDIA GPU with compatible CUDA/PyTorch is recommended. Apple Silicon can
  use MPS. CPU generation may be extremely slow or run out of memory.
- Internet access is needed to download model files.

## Setup

From the project root, follow the Python setup in the
[main README](../README.md#setup). If the default PyTorch package is not
appropriate for your operating system or accelerator, use the official
[PyTorch installation selector](https://pytorch.org/get-started/locally/) to
install the matching version, then install the project requirements:

```bash
pip install -r requirements.txt
```

Copy the root environment template and enable real generation:

```bash
cp .env.example .env
```

Set `DEMO_MODE=false` in `.env`, then start the backend from the project root:

```bash
python -m uvicorn app.main:create_app --factory --app-dir backend --reload --port 8000
```

The configured base and ControlNet model IDs can be changed in `.env` if the
replacement models are compatible with this pipeline. Some model repositories
may require accepting their terms or authenticating with Hugging Face. Keep
credentials in your local environment and never commit access tokens.

## Demo mode

Set `DEMO_MODE=true` in the root `.env` to test the upload and interface flow
without loading models. Demo mode returns a preview of the uploaded sketch; it
does **not** generate an AI render.
