import pytest

from app.core.errors import DomainError
from app.services.vless import parse_vless_uri


SAMPLE_URI = (
    "vless://bc13673e-18a1-4197-8b5d-4c9fc958639c@82.41.50.93:14257"
    "?encryption=none&security=reality&flow=xtls-rprx-vision&type=tcp"
    "&sni=www.amazon.com&pbk=5sIUcwcRuKtpaX9zRwqPftkwRXjijkvBTE9E4QNy9SU"
    "&fp=chrome#233boy-reality-82.41.50.93"
)


def test_parse_sample_vless_reality_uri():
    parsed = parse_vless_uri(SAMPLE_URI)

    assert parsed.name == "233boy-reality-82.41.50.93"
    assert parsed.server == "82.41.50.93"
    assert parsed.port == 14257
    assert parsed.uuid == "bc13673e-18a1-4197-8b5d-4c9fc958639c"
    assert parsed.security == "reality"
    assert parsed.network == "tcp"
    assert parsed.public_key == "5sIUcwcRuKtpaX9zRwqPftkwRXjijkvBTE9E4QNy9SU"
    assert parsed.client_fingerprint == "chrome"


@pytest.mark.parametrize(
    ("uri", "code"),
    [
        ("https://example.com", "invalid_scheme"),
        ("vless://not-a-uuid@example.com:443?security=none", "invalid_uuid"),
        ("vless://bc13673e-18a1-4197-8b5d-4c9fc958639c@example.com:0", "invalid_port"),
        (
            "vless://bc13673e-18a1-4197-8b5d-4c9fc958639c@example.com:443?security=reality",
            "missing_reality_public_key",
        ),
        (
            "vless://bc13673e-18a1-4197-8b5d-4c9fc958639c@example.com:443?type=ws",
            "unsupported_network",
        ),
    ],
)
def test_invalid_uri_has_stable_error(uri, code):
    with pytest.raises(DomainError) as error:
        parse_vless_uri(uri)
    assert error.value.code == code
