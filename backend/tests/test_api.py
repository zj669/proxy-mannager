import yaml

from .test_vless import SAMPLE_URI


def import_node(client, uri=SAMPLE_URI):
    response = client.post("/api/nodes/import", json={"uri": uri})
    assert response.status_code in (200, 201), response.text
    return response.json()["node"]


def test_import_is_idempotent_and_list_redacts_source_uri(client):
    first = client.post("/api/nodes/import", json={"uri": SAMPLE_URI})
    second = client.post("/api/nodes/import", json={"uri": SAMPLE_URI + " "})

    assert first.status_code == 201
    assert first.json()["created"] is True
    assert second.status_code == 200
    assert second.json()["created"] is False
    assert len(client.get("/api/nodes").json()) == 1
    assert "source_uri" not in client.get("/api/nodes").json()[0]


def test_create_preview_and_public_subscription_builds_real_chain(client):
    first = import_node(client)
    second = import_node(
        client,
        SAMPLE_URI.replace("82.41.50.93:14257", "203.0.113.10:443").replace(
            "5sIUcwcRuKtpaX9zRwqPftkwRXjijkvBTE9E4QNy9SU", "other-public-key"
        ),
    )
    third = import_node(
        client,
        SAMPLE_URI.replace("82.41.50.93:14257", "198.51.100.20:8443").replace(
            "5sIUcwcRuKtpaX9zRwqPftkwRXjijkvBTE9QNy9SU", "third-public-key"
        ),
    )

    created = client.post(
        "/api/orchestrations",
        json={"name": "Europe Chain", "node_ids": [first["id"], second["id"], third["id"]]},
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["subscription_token"]
    assert body["subscription_url"].endswith(".yaml")

    preview = client.get(f"/api/orchestrations/{body['id']}/preview")
    assert preview.status_code == 200, preview.text
    document = yaml.safe_load(preview.json()["yaml"])
    proxies = {proxy["name"]: proxy for proxy in document["proxies"]}
    assert len(proxies) == 3
    aliases = preview.json()["aliases"]
    assert "dialer-proxy" not in proxies[aliases[0]]
    assert proxies[aliases[1]]["dialer-proxy"] == aliases[0]
    assert proxies[aliases[2]]["dialer-proxy"] == aliases[1]
    assert document["proxy-groups"][0]["proxies"] == [aliases[-1]]
    assert document["rules"] == [f"MATCH,{document['proxy-groups'][0]['name']}"]

    public = client.get(body["subscription_url"])
    assert public.status_code == 200
    assert public.text == preview.json()["yaml"]


def test_disabled_node_cannot_be_published(client):
    node = import_node(client)
    assert client.patch(f"/api/nodes/{node['id']}", json={"enabled": False}).status_code == 200
    response = client.post("/api/orchestrations", json={"name": "Disabled", "node_ids": [node["id"]]})
    assert response.status_code == 201
    preview = client.get(f"/api/orchestrations/{response.json()['id']}/preview")
    assert preview.status_code == 422
    assert preview.json()["error"]["code"] == "disabled_node"


def test_node_in_use_cannot_be_deleted(client):
    node = import_node(client)
    created = client.post("/api/orchestrations", json={"name": "Keep", "node_ids": [node["id"]]})
    assert created.status_code == 201
    assert client.delete(f"/api/nodes/{node['id']}").status_code == 409


def test_token_rotation_invalidates_previous_subscription_url(client):
    node = import_node(client)
    created = client.post("/api/orchestrations", json={"name": "Rotate", "node_ids": [node["id"]]})
    old_url = created.json()["subscription_url"]
    rotated = client.post(f"/api/orchestrations/{created.json()['id']}/token")

    assert rotated.status_code == 200
    assert rotated.json()["subscription_url"] != old_url
    assert client.get(old_url).status_code == 404
    assert client.get(rotated.json()["subscription_url"]).status_code == 200
