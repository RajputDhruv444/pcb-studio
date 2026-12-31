import json
import pytest
import local_designer


def test_model_protocol(monkeypatch):
    calls = []
    description = {"description": "Uno ultrasonic alarm"}

    class Fake:
        status = 200

        def __init__(self, host, port, timeout):
            assert (host, port) == ("127.0.0.1", 11434)

        def request(self, method, path, payload, headers):
            assert (method, path) == ("POST", "/api/generate")
            calls.append(json.loads(payload))

        def getresponse(self):
            return self

        def read(self, n):
            return json.dumps(
                dict(done=True, response=json.dumps(description))
            ).encode()

        def close(self):
            pass

    monkeypatch.setattr(local_designer, "HTTPConnection", Fake)
    assert (
        local_designer.translate("Arduino sonar alarm", "local:1")
        == "Uno ultrasonic alarm"
    )
    assert calls[0]["prompt"] == "Arduino sonar alarm" and "board" not in calls[0]
    description["extra"] = "unknown"
    with pytest.raises(ValueError):
        local_designer.translate("x", "local")
    Fake.status = 307
    with pytest.raises(ValueError):
        local_designer.translate("x", "local")
    with pytest.raises(ValueError):
        local_designer.translate("x", "remote:cloud")
    assert len(calls) == 3
