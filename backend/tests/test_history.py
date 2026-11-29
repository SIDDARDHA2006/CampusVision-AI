import json

import pytest

from test_api import make_client, upload


def generate(client, upload_id, **extra):
    r = client.post("/api/generate", json={"upload_id": upload_id, **extra})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture
def client(tmp_path):
    return make_client(tmp_path)


def test_empty_history(client):
    body = client.get("/api/history").json()
    assert body == {"total": 0, "limit": 12, "offset": 0, "items": []}


def test_generation_is_recorded_and_listed(client):
    upload_id = upload(client).json()["upload_id"]
    gen = generate(client, upload_id, prompt="brick library", style="golden_hour",
                   num_variations=2, seed=5)
    body = client.get("/api/history").json()
    assert body["total"] == 1
    item = body["items"][0]
    assert item["generation_id"] == gen["generation_id"]
    assert item["prompt"] == "brick library" and item["style"] == "golden_hour"
    assert item["seeds"] == [5, 6] and item["backend"] == "demo"
    assert item["upload_id"] == upload_id and item["sketch_url"].endswith("/image")
    assert [i["index"] for i in item["images"]] == [1, 2]
    assert client.get(item["thumbnail_url"]).status_code == 200
    assert client.get(item["sketch_url"]).status_code == 200


def test_history_detail_and_unknown_ids(client):
    upload_id = upload(client).json()["upload_id"]
    gid = generate(client, upload_id)["generation_id"]
    assert client.get(f"/api/history/{gid}").json()["generation_id"] == gid
    assert client.get("/api/history/" + "e" * 32).status_code == 404
    assert client.get("/api/history/not-an-id").status_code == 404
    assert client.delete("/api/history/" + "e" * 32).status_code == 404
    assert client.delete("/api/history/..%2F..%2Fetc").status_code == 404


def test_history_is_newest_first_with_paging_and_search(client):
    upload_id = upload(client).json()["upload_id"]
    ids = [generate(client, upload_id, prompt=f"hall {i}")["generation_id"] for i in range(3)]
    ids.append(generate(client, upload_id, prompt="library")["generation_id"])
    items = client.get("/api/history").json()["items"]
    assert [i["generation_id"] for i in items] == ids[::-1]
    page = client.get("/api/history?limit=2&offset=2").json()
    assert page["total"] == 4 and [i["generation_id"] for i in page["items"]] == ids[1::-1]
    found = client.get("/api/history?q=libr").json()
    assert found["total"] == 1 and found["items"][0]["prompt"] == "library"
    assert client.get("/api/history?q=%25").json()["total"] == 0  # '%' is literal, not a wildcard
    assert client.get("/api/history?limit=0").status_code == 422
    assert client.get("/api/history?limit=51").status_code == 422


def test_delete_removes_entry_and_files_but_keeps_shared_sketch(client, tmp_path):
    upload_id = upload(client).json()["upload_id"]
    first = generate(client, upload_id)["generation_id"]
    second = generate(client, upload_id)["generation_id"]

    assert client.delete(f"/api/history/{first}").status_code == 204
    assert client.get(f"/api/history/{first}").status_code == 404
    assert client.get(f"/api/generations/{first}/images/1").status_code == 404
    assert not (tmp_path / "out" / first).exists()
    # The second entry still needs the sketch.
    assert client.get(f"/api/uploads/{upload_id}/image").status_code == 200

    assert client.delete(f"/api/history/{second}").status_code == 204
    assert client.get(f"/api/uploads/{upload_id}/image").status_code == 404
    assert client.get("/api/history").json()["total"] == 0


def test_history_survives_a_restart(tmp_path):
    first = make_client(tmp_path)
    gid = generate(first, upload(first).json()["upload_id"], prompt="persisted")["generation_id"]
    second = make_client(tmp_path)  # new app, same folders
    items = second.get("/api/history").json()["items"]
    assert [i["generation_id"] for i in items] == [gid]


def test_old_generation_folders_are_imported(tmp_path):
    out = tmp_path / "out" / ("a" * 32)
    out.mkdir(parents=True)
    (out / "metadata.json").write_text(json.dumps({
        "backend": "ai", "device": "mps", "notes": "old", "prompt": "old, full", "seeds": [42],
        "load_seconds": 0.0, "generation_seconds": 14.1,
        "params": {"prompt": "old render", "style": "modern_glass", "mode": "scribble",
                   "quality": "standard", "guidance_scale": 7.5, "control_strength": 1.0,
                   "num_variations": 1, "seed": 42}}))
    client = make_client(tmp_path)
    item = client.get("/api/history").json()["items"][0]
    assert item["prompt"] == "old render" and item["upload_id"] is None and item["sketch_url"] is None


def test_history_failure_never_loses_a_render(client, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("disk full")
    monkeypatch.setattr(client.app.state.history, "add", boom)
    upload_id = upload(client).json()["upload_id"]
    body = generate(client, upload_id)
    assert client.get(body["images"][0]["url"]).status_code == 200
