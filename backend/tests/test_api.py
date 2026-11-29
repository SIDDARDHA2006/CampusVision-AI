import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from app.core.config import Settings
from app.main import create_app
from ml.pipeline.generator import CampusRenderer


def sketch_png(size=(800, 600), blank=False) -> bytes:
    img = Image.new("RGB", size, "white")
    if not blank:
        d = ImageDraw.Draw(img)
        d.rectangle((100, 150, 400, 400), outline="black", width=5)
        d.line((0, 500, size[0], 480), fill="black", width=5)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def make_client(tmp_path, demo=True, factory=None, max_mb=10):
    settings = Settings(DEMO_MODE=demo, MAX_UPLOAD_MB=max_mb,
                        UPLOAD_DIR=str(tmp_path / "up"), OUTPUT_DIR=str(tmp_path / "out"))
    return TestClient(create_app(settings, factory))


def upload(client, data=None, name="sketch.png"):
    return client.post("/api/upload", files={"file": (name, data if data is not None else sketch_png(), "image/png")})


class FakePipe:
    def __call__(self, **kwargs):
        class Out:
            images = [Image.new("RGB", (512, 344), (10, 120, 200))]
        return Out()


@pytest.fixture
def client(tmp_path):
    return make_client(tmp_path)


# ---------- meta ----------
def test_health_and_options(client):
    health = client.get("/api/health").json()
    assert health["status"] == "ok" and health["mode"] == "demo"
    options = client.get("/api/options").json()
    assert {s["id"] for s in options["styles"]} >= {"daylight", "modern_glass"}
    assert options["limits"]["max_variations"] == 4


def test_cors_allows_frontend_origin(client):
    r = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert r.headers["access-control-allow-origin"] == "http://localhost:5173"


# ---------- upload ----------
def test_upload_valid_sketch_and_preview(client):
    r = upload(client)
    assert r.status_code == 201
    body = r.json()
    assert (body["width"], body["height"]) == (800, 600)
    preview = client.get(body["preview_url"])
    assert preview.status_code == 200 and preview.headers["content-type"] == "image/png"


@pytest.mark.parametrize("data", [b"", b"not an image at all"])
def test_upload_rejects_bad_files(client, data):
    r = upload(client, data)
    assert r.status_code == 400 and "detail" in r.json()


def test_upload_rejects_gif_and_tiny(client):
    buf = io.BytesIO()
    Image.new("RGB", (300, 300)).save(buf, "GIF")
    assert upload(client, buf.getvalue()).status_code == 400
    assert upload(client, sketch_png((50, 50))).status_code == 400


def test_upload_rejects_oversized(tmp_path):
    c = make_client(tmp_path, max_mb=1)
    r = upload(c, b"0" * (1024 * 1024 + 10))
    assert r.status_code == 400 and "too large" in r.json()["detail"]


# ---------- full workflow: upload -> generate -> view -> download ----------
def test_full_workflow_demo_mode(client):
    upload_id = upload(client).json()["upload_id"]
    r = client.post("/api/generate", json={"upload_id": upload_id, "prompt": "glass campus",
                                           "style": "modern_glass", "num_variations": 2, "seed": 9})
    assert r.status_code == 200
    body = r.json()
    assert body["backend"] == "demo" and "no AI" in body["notes"]
    assert [i["seed"] for i in body["images"]] == [9, 10]
    assert body["prompt"].startswith("glass campus")

    for image in body["images"]:
        view = client.get(image["url"])
        assert view.status_code == 200 and view.headers["content-type"] == "image/png"
        assert Image.open(io.BytesIO(view.content)).size[0] == 1024
    download = client.get(body["images"][0]["download_url"])
    assert "attachment" in download.headers["content-disposition"]
    assert ".png" in download.headers["content-disposition"]
    assert client.get(body["control_map_url"]).status_code == 200
    meta = client.get(f"/api/generations/{body['generation_id']}").json()
    assert meta["backend"] == "demo" and meta["seeds"] == [9, 10]


def test_full_workflow_ai_path_with_fake_model(tmp_path, monkeypatch):
    monkeypatch.setattr(CampusRenderer, "_make_generator", staticmethod(lambda s: s))
    factory = lambda: CampusRenderer("base", {"scribble": "s", "canny": "c"}, "cpu",
                                     loader=lambda mode: FakePipe())
    c = make_client(tmp_path, demo=False, factory=factory)
    assert c.get("/api/health").json()["mode"] == "ai"
    upload_id = upload(c).json()["upload_id"]
    r = c.post("/api/generate", json={"upload_id": upload_id, "mode": "canny", "quality": "draft"})
    assert r.status_code == 200 and r.json()["backend"] == "ai"
    assert r.json()["params"]["mode"] == "canny"
    assert "not trained" in r.json()["notes"]


# ---------- generate: errors ----------
def test_generate_unknown_and_malformed_upload_ids(client):
    assert client.post("/api/generate", json={"upload_id": "a" * 32}).status_code == 404
    for bad in ("short", "../../etc/passwd", "G" * 32):
        assert client.post("/api/generate", json={"upload_id": bad}).status_code == 422


@pytest.mark.parametrize("extra", [
    {"style": "nope"}, {"num_variations": 9}, {"guidance_scale": 99},
    {"mode": "magic"}, {"quality": "ultra"}, {"seed": -5}, {"prompt": "x" * 301},
])
def test_generate_rejects_invalid_parameters(client, extra):
    upload_id = upload(client).json()["upload_id"]
    r = client.post("/api/generate", json={"upload_id": upload_id, **extra})
    assert r.status_code == 422


def test_generate_blank_sketch_is_rejected(client):
    upload_id = upload(client, sketch_png(blank=True)).json()["upload_id"]
    r = client.post("/api/generate", json={"upload_id": upload_id})
    assert r.status_code == 422 and "No lines" in r.json()["detail"]


def test_model_load_failure_returns_503(tmp_path):
    def broken(mode):
        raise OSError("offline")
    factory = lambda: CampusRenderer("b", {"scribble": "s"}, "cpu", loader=broken)
    c = make_client(tmp_path, demo=False, factory=factory)
    upload_id = upload(c).json()["upload_id"]
    r = c.post("/api/generate", json={"upload_id": upload_id})
    assert r.status_code == 503 and "DEMO_MODE" in r.json()["detail"]


def test_busy_server_returns_429(client):
    upload_id = upload(client).json()["upload_id"]
    service = client.app.state.service
    service._busy.acquire()
    try:
        r = client.post("/api/generate", json={"upload_id": upload_id})
    finally:
        service._busy.release()
    assert r.status_code == 429


# ---------- files ----------
def test_missing_or_malicious_ids_return_404(client):
    assert client.get("/api/generations/" + "b" * 32 + "/images/1").status_code == 404
    assert client.get("/api/generations/nothing/control").status_code == 404
    assert client.get("/api/uploads/" + "c" * 32 + "/image").status_code == 404
    assert client.get("/api/uploads/..%2F..%2Fsecret/image").status_code == 404
