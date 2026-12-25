"""Prepare Gemini requests offline. Sending requires confirmation of the project's free tier."""
import argparse
import http.client
import json
import os
from pathlib import Path
import time
from scripts.paired_prompts import encode, inputs, grade, check, save

MODEL = "gemini-3.1-flash-lite"


def schema(node):
    if "const" in node:
        value = node["const"]
        if isinstance(value, dict):
            return dict(type="object", properties={k: schema({"const": v}) for k, v in value.items()},
                        required=list(value), additionalProperties=False)
        if isinstance(value, list):
            check(value == ["Ingress"], "Unexpected policy direction")
            return dict(type="array", minItems=1, maxItems=1, items=schema({"const": "Ingress"}))
        check(isinstance(value, str), "Unexpected constant")
        return dict(type="string", enum=[value])
    out = dict(node)
    for k in ("minProperties", "maxLength", "minLength"):
        out.pop(k, None)
    if "enum" in out:
        out.setdefault("type", "string")
    if "properties" in out:
        out["properties"] = {k: schema(v) for k, v in out["properties"].items()}
    if isinstance(out.get("additionalProperties"), dict):
        out["additionalProperties"] = schema(out["additionalProperties"])
    if out.get("maxItems") == 16:
        out.pop("maxItems")
    if "items" in out:
        out["items"] = schema(out["items"])
    return out


def request(body):
    data = json.loads(body)
    system, user = data["messages"]
    check([system["role"], user["role"]] == ["system", "user"], "Message roles")
    opts = data["options"]
    return dict(systemInstruction={"parts": [{"text": system["content"]}]},
                contents=[{"role": "user", "parts": [{"text": user["content"]}]}],
                generationConfig=dict(temperature=opts["temperature"], seed=opts["seed"],
                                      maxOutputTokens=opts["num_predict"], responseMimeType="application/json",
                                      responseJsonSchema=schema(data["format"])))


def generate(payload):
    key = os.environ["GEMINI_API_KEY"]
    conn = http.client.HTTPSConnection("generativelanguage.googleapis.com", timeout=120)
    try:
        conn.request("POST", f"/v1beta/models/{MODEL}:generateContent", body=payload,
                     headers={"Content-Type": "application/json", "x-goog-api-key": key})
        res = conn.getresponse()
        if res.status != 200:
            error = json.loads(res.read()).get("error", {})
            message = str(error.get("message", "")).replace(key, "[redacted]")[:450]
            raise ValueError(f"Gemini HTTP {res.status}: {message}")
        return json.loads(res.read())
    finally:
        conn.close()


def run(records, dest, send=False):
    check(len(records) == 4, "Four cases required")
    bodies = {k: encode(request(row[1])) for k, row in records.items()}
    if send:
        check(bool(os.environ.get("GEMINI_API_KEY")), "Missing GEMINI_API_KEY")
    dest.mkdir()
    save(dest / "run.json", dict(model=MODEL, started=time.time(), freeTierConfirmedByOperator=send))
    responses = dest / "responses"
    responses.mkdir()
    for key in sorted(bodies):
        payload = bodies[key]
        with (dest / (key + ".request.json")).open("xb") as f:
            f.write(payload)
        if not send:
            continue
        raw = generate(payload)
        save(dest / (key + ".response.json"), raw)
        candidates = raw.get("candidates", [])
        check(len(candidates) <= 1, "Multiple answers")
        answer = ""
        if candidates and candidates[0].get("finishReason") == "STOP":
            parts = candidates[0].get("content", {}).get("parts", [])
            answer = "".join(x.get("text", "") for x in parts if not x.get("thought"))
        with (responses / (key + ".txt")).open("xb") as f:
            f.write(answer.encode("utf8"))
    if send:
        save(dest / "screen.json", grade(records, responses))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("ledger", "relay", "destination"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--send-confirmed-free-tier", action="store_true")
    args = parser.parse_args()
    run(inputs(args.ledger, args.relay), args.destination, args.send_confirmed_free_tier)
