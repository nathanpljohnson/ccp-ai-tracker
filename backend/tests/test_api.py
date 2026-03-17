"""Integration tests for the statements and admin API."""
import pytest
from fastapi.testclient import TestClient


SAMPLE = {
    "speaker": "Xi Jinping",
    "role": "General Secretary",
    "organization": "CCP",
    "date": "2024-01-15",
    "venue_event": "Politburo study session",
    "quote_en": "We must develop artificial intelligence in a safe and controllable manner.",
    "source_url": "https://example.com/test-statement-1",
    "topic_tags": ["AI governance", "safety"],
    "ai_safety_score": 0.85,
    "ai_safety_summary": "Explicit call for AI safety controls.",
    "ai_safety_categories": ["governance_regulation", "alignment_control"],
}


# ─── Stats ────────────────────────────────────────────────────────────────────

def test_stats_empty(client: TestClient):
    r = client.get("/api/stats")
    assert r.status_code == 200
    data = r.json()
    assert data["total_statements"] == 0
    assert data["tagged_statements"] == 0
    assert data["avg_safety_score"] is None
    assert data["recent_7d"] == 0


# ─── Import + list ────────────────────────────────────────────────────────────

def test_import_requires_auth(client: TestClient):
    r = client.post("/api/admin/import", json=[SAMPLE])
    assert r.status_code == 422  # missing header


def test_import_wrong_key(client: TestClient):
    r = client.post("/api/admin/import", json=[SAMPLE], headers={"x-admin-key": "wrong"})
    assert r.status_code == 403


def test_import_and_list(client: TestClient, admin_headers: dict):
    r = client.post("/api/admin/import", json=[SAMPLE], headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["inserted"] == 1

    r2 = client.get("/api/statements")
    assert r2.status_code == 200
    data = r2.json()
    assert data["total"] == 1
    assert data["items"][0]["speaker"] == "Xi Jinping"
    assert data["items"][0]["ai_safety_score"] == 0.85


def test_import_deduplicates(client: TestClient, admin_headers: dict):
    client.post("/api/admin/import", json=[SAMPLE], headers=admin_headers)
    r = client.post("/api/admin/import", json=[SAMPLE], headers=admin_headers)
    assert r.json()["updated"] == 1
    assert r.json()["inserted"] == 0

    r2 = client.get("/api/statements")
    assert r2.json()["total"] == 1


# ─── Filtering ────────────────────────────────────────────────────────────────

def test_filter_by_speaker(client: TestClient, admin_headers: dict):
    client.post("/api/admin/import", json=[SAMPLE], headers=admin_headers)
    r = client.get("/api/statements", params={"speaker": "Xi Jinping"})
    assert r.json()["total"] == 1

    r2 = client.get("/api/statements", params={"speaker": "Wang Yi"})
    assert r2.json()["total"] == 0


def test_filter_by_safety_score(client: TestClient, admin_headers: dict):
    client.post("/api/admin/import", json=[SAMPLE], headers=admin_headers)
    r = client.get("/api/statements", params={"min_safety_score": 0.5})
    assert r.json()["total"] == 1

    r2 = client.get("/api/statements", params={"min_safety_score": 0.9})
    assert r2.json()["total"] == 0


def test_search(client: TestClient, admin_headers: dict):
    client.post("/api/admin/import", json=[SAMPLE], headers=admin_headers)
    r = client.get("/api/statements", params={"search": "controllable"})
    assert r.json()["total"] == 1

    r2 = client.get("/api/statements", params={"search": "notinthequote"})
    assert r2.json()["total"] == 0


def test_filter_by_tag(client: TestClient, admin_headers: dict):
    client.post("/api/admin/import", json=[SAMPLE], headers=admin_headers)
    # Verify tags are stored
    tags_r = client.get("/api/tags")
    stored_tags = [t["tag"] for t in tags_r.json()]
    assert "AI governance" in stored_tags

    r = client.get("/api/statements", params={"tags": "AI governance"})
    assert r.json()["total"] == 1

    r2 = client.get("/api/statements", params={"tags": "nonexistent-tag"})
    assert r2.json()["total"] == 0


# ─── Detail ───────────────────────────────────────────────────────────────────

def test_get_statement(client: TestClient, admin_headers: dict):
    client.post("/api/admin/import", json=[SAMPLE], headers=admin_headers)
    items = client.get("/api/statements").json()["items"]
    sid = items[0]["id"]

    r = client.get(f"/api/statements/{sid}")
    assert r.status_code == 200
    assert r.json()["speaker"] == "Xi Jinping"


def test_get_statement_404(client: TestClient):
    r = client.get("/api/statements/99999")
    assert r.status_code == 404


# ─── Speakers / tags ──────────────────────────────────────────────────────────

def test_speakers(client: TestClient, admin_headers: dict):
    client.post("/api/admin/import", json=[SAMPLE], headers=admin_headers)
    r = client.get("/api/speakers")
    assert r.status_code == 200
    speakers = r.json()
    assert any(s["speaker"] == "Xi Jinping" for s in speakers)


def test_tags(client: TestClient, admin_headers: dict):
    client.post("/api/admin/import", json=[SAMPLE], headers=admin_headers)
    r = client.get("/api/tags")
    assert r.status_code == 200
    tags = [t["tag"] for t in r.json()]
    assert "AI governance" in tags
    assert "safety" in tags


# ─── Stats after import ───────────────────────────────────────────────────────

def test_stats_after_import(client: TestClient, admin_headers: dict):
    # Include tagged_at so it counts as tagged
    tagged_sample = {**SAMPLE, "tagged_at": "2024-01-15T12:00:00"}
    client.post("/api/admin/import", json=[tagged_sample], headers=admin_headers)
    r = client.get("/api/stats")
    data = r.json()
    assert data["total_statements"] == 1
    assert data["tagged_statements"] == 1
    assert abs(data["avg_safety_score"] - 0.85) < 0.001
    assert data["top_speakers"][0]["speaker"] == "Xi Jinping"


# ─── Export ───────────────────────────────────────────────────────────────────

def test_export_csv(client: TestClient, admin_headers: dict):
    client.post("/api/admin/import", json=[SAMPLE], headers=admin_headers)
    r = client.get("/api/statements/export", params={"fmt": "csv"})
    assert r.status_code == 200
    assert "text/csv" in r.headers["content-type"]
    assert "Xi Jinping" in r.text
    assert "speaker" in r.text  # header row


def test_export_json(client: TestClient, admin_headers: dict):
    client.post("/api/admin/import", json=[SAMPLE], headers=admin_headers)
    r = client.get("/api/statements/export", params={"fmt": "json"})
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    assert data[0]["speaker"] == "Xi Jinping"


# ─── Validation ───────────────────────────────────────────────────────────────

def test_import_invalid_score_clamped(client: TestClient, admin_headers: dict):
    bad = {**SAMPLE, "source_url": "https://example.com/test2", "ai_safety_score": 1.5}
    r = client.post("/api/admin/import", json=[bad], headers=admin_headers)
    assert r.status_code == 200
    items = client.get("/api/statements").json()["items"]
    assert items[0]["ai_safety_score"] == 1.0


def test_import_empty_speaker_rejected(client: TestClient, admin_headers: dict):
    bad = {**SAMPLE, "source_url": "https://example.com/test3", "speaker": "   "}
    r = client.post("/api/admin/import", json=[bad], headers=admin_headers)
    # Pydantic validation failure → 422, or caught and counted as error
    assert r.status_code in (200, 422)
    if r.status_code == 200:
        assert r.json().get("errors", 0) >= 1


# ─── Sort safety ──────────────────────────────────────────────────────────────

def test_sort_by_unknown_col_defaults(client: TestClient, admin_headers: dict):
    """Unknown sort_by should not cause a 500."""
    client.post("/api/admin/import", json=[SAMPLE], headers=admin_headers)
    r = client.get("/api/statements", params={"sort_by": "'; DROP TABLE statements; --"})
    assert r.status_code == 200


def test_delete_statement(client: TestClient, admin_headers: dict):
    client.post("/api/admin/import", json=[SAMPLE], headers=admin_headers)
    sid = client.get("/api/statements").json()["items"][0]["id"]
    r = client.delete(f"/api/admin/statements/{sid}", headers=admin_headers)
    assert r.status_code == 200
    assert client.get("/api/statements").json()["total"] == 0
