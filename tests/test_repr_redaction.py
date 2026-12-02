"""repr() of clients and auth objects must never leak credentials (parity with PySolark)."""

from test_api_client import FakeSession as FakeApiSession
from test_local_client import FakeSession as FakeLocalSession

from pytigo.client import TigoClient
from pytigo.local_client import TigoCCAClient
from pytigo.models import TigoAuth

TEST_USERNAME = "user@example.com"
TEST_PASSWORD = "not-a-real-password"
LOCAL_PASSWORD = "test-pass"


def test_cloud_client_and_auth_repr_redact_secrets():
    client = TigoClient(
        username=TEST_USERNAME, password=TEST_PASSWORD, session=FakeApiSession()
    )
    before = repr(client)
    assert TEST_PASSWORD not in before
    assert "password='***'" in before
    assert "authenticated=False" in before

    auth = client.login()
    assert auth.auth_token == "token-abc"
    assert auth.auth_token not in repr(auth)
    assert "raw=" not in repr(auth)
    after = repr(client)
    assert TEST_PASSWORD not in after
    assert auth.auth_token not in after
    assert "authenticated=True" in after
    assert not hasattr(client, "password")


def test_auth_repr_hides_refresh_token():
    auth = TigoAuth(
        user_id=7,
        auth_token="access-secret",
        expires=None,
        user_type="Basic",
        refresh_token="refresh-secret",
        raw={"auth": "access-secret", "refresh_token": "refresh-secret"},
    )
    text = repr(auth)
    assert "access-secret" not in text
    assert "refresh-secret" not in text
    assert "user_id=7" in text
    # fields remain readable for callers
    assert auth.auth_token == "access-secret"
    assert auth.refresh_token == "refresh-secret"


def test_cloud_client_login_still_sends_basic_auth():
    session = FakeApiSession()
    client = TigoClient(username=TEST_USERNAME, password=TEST_PASSWORD, session=session)
    client.login()
    login_calls = [c for c in session.calls if c[0].endswith("/users/login")]
    assert login_calls and login_calls[0][1]["auth"] == (TEST_USERNAME, TEST_PASSWORD)


def test_local_client_repr_redacts_password():
    session = FakeLocalSession()
    client = TigoCCAClient(
        host="192.168.1.50",
        username="Tigo",
        password=LOCAL_PASSWORD,
        session=session,
    )
    before = repr(client)
    assert LOCAL_PASSWORD not in before
    assert "password='***'" in before
    assert "authenticated=False" in before
    assert not hasattr(client, "password")
    # HTTP basic auth still carries the credentials
    assert session.auth == ("Tigo", LOCAL_PASSWORD)

    client.login()
    after = repr(client)
    assert LOCAL_PASSWORD not in after
    assert "authenticated=True" in after
