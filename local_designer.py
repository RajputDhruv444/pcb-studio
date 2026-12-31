"""Opt-in prompt translation. Only the design request goes to the loopback API."""

from http.client import HTTPConnection
import json
import re

SYSTEM = """Select exactly one supported electrical design. Return a JSON object
with one key, description, containing the design in one of these patterns:
5V LED at 5mA (3.3, 5, 9 or 12 V, 1-10 mA)
12V to 3.3V divider into 100k (replace input, output and load in kilohms)
5V low-pass at 1kHz (or high-pass, replace voltage and frequency)
and gate (or or, xor, nand, nor)
Uno ultrasonic alarm
Uno motor driver
Preserve requested numbers and units. If unsupported or underspecified return
an empty description. Never return code, files, instructions or a netlist."""


def translate(prompt, model):
    if not isinstance(prompt, str) or not 1 <= len(prompt.strip()) <= 1000:
        raise ValueError("Enter a request of 1–1000 characters")
    if (
        not re.fullmatch(r"[a-zA-Z0-9_.-]{1,64}(:[a-zA-Z0-9_.-]{1,64})?", model)
        or "cloud" in model.lower()
    ):
        raise ValueError("Choose a locally installed Ollama model")
    client = HTTPConnection("127.0.0.1", 11434, timeout=60)
    try:
        payload = json.dumps(
            dict(
                model=model,
                system=SYSTEM,
                prompt=prompt,
                stream=False,
                format="json",
                options=dict(temperature=0, num_predict=96),
            )
        )
        client.request(
            "POST", "/api/generate", payload, {"Content-Type": "application/json"}
        )
        response = client.getresponse()
        if response.status != 200:
            raise ValueError(
                f"Local Ollama HTTP {response.status}. Check installed models."
            )
        raw = response.read(65537)
        if len(raw) > 65536:
            raise ValueError("Oversized model response")
        output = json.loads(raw)
        if output.get("done") is not True or output.get("done_reason") == "length":
            raise ValueError("Incomplete local response")
        spec = json.loads(output["response"])
        if (
            not isinstance(spec, dict)
            or set(spec) != {"description"}
            or not isinstance(spec["description"], str)
        ):
            raise ValueError("Expected one design description")
        text = spec["description"].strip()
        if not 1 <= len(text) <= 100 or not text.isprintable():
            raise ValueError(
                "No supported design matched. Specify the circuit and ratings."
            )
        return text
    except OSError as exc:
        raise ValueError(
            "Local Ollama unavailable on port 11434. Offline patterns remain available."
        ) from exc
    finally:
        client.close()
