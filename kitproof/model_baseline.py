"""One prompt, one local vision-capable model, no KitProof decision calls.

The benchmark sends the same typed snapshot as KitProof. The installed model
supports vision, but these public scenes contain typed observations, not photos.
This run is explicitly decision-level and cannot establish photo performance.
"""
import hashlib
import json
import os
from pathlib import Path
import time
import urllib.request
import uuid

MODEL = os.environ.get("KITPROOF_BASELINE_MODEL", "gemma3:4b")
ENDPOINT = os.environ.get("KITPROOF_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
OPTIONS = {"temperature": 0, "seed": 17, "num_ctx": 4096, "num_predict": 768}
PROMPT = """You are a materials staging reviewer. Return only JSON using this shape:
{"proposal":{"promised_halls":[],"assignments":{}},"halls":{},"human_review_required":false,
"review_requests":[],"findings":[],"next_useful_check":null}.
Each finding is {"unit_id":"...","status":"located or another truthful status","evidence":["exact input source references"]}.
Each review request is {"unit_id":null,"station":null,"check":"one specific check","source":"exact input reference"}.
next_useful_check, when useful, has unit_id, station, check and source.
Use only the supplied snapshot. Never infer stock from a delivery slip. A physical ID counts once.
Only legible identified observations with accepted contents and a unique newest location are eligible.
Newer transfers determine location. Conflicting equal-time locations need review. Issues are terminal;
holds exclude units until released. An old replay cannot reverse a newer event. Preserve reservations:
held units can contribute only to their owner's hall. Every BOM item must be present. Integer hall
requirements refer to item C. Choose the most complete halls, then the given priority order/groups.
Equal-priority best plans require a person and no arbitrary promise. Alternatives are not simultaneous.
Name every hall under halls, assign each promised physical unit once, cite exact source references,
and ask for one useful physical check when evidence is missing. Never guess an unreadable identity.
No tools, code execution, lookups or follow-up prompts are available. Keep the JSON concise.
SNAPSHOT:
"""
MODEL_RECORDS = []
CHECK_SCHEMA = {"type": "object", "properties": {
    "unit_id": {"type": ["string", "null"]}, "station": {"type": ["string", "null"]},
    "check": {"type": "string"}, "source": {"type": "string"}},
    "required": ["unit_id", "station", "check", "source"], "additionalProperties": False}
OUTPUT_SCHEMA = {"type": "object", "properties": {
    "proposal": {"type": "object", "properties": {
        "promised_halls": {"type": "array", "items": {"type": "string"}},
        "assignments": {"type": "object", "additionalProperties": {"type": "array", "items": {"type": "string"}}}},
        "required": ["promised_halls", "assignments"], "additionalProperties": False},
    "halls": {"type": "object", "additionalProperties": {"type": "object"}},
    "human_review_required": {"type": "boolean"},
    "review_requests": {"type": "array", "items": CHECK_SCHEMA},
    "findings": {"type": "array", "items": {"type": "object", "properties": {
        "unit_id": {"type": "string"}, "status": {"type": "string"},
        "evidence": {"type": "array", "items": {"type": "string"}}},
        "required": ["unit_id", "status", "evidence"], "additionalProperties": False}},
    "next_useful_check": {"anyOf": [CHECK_SCHEMA, {"type": "null"}]}},
    "required": ["proposal", "halls", "human_review_required", "review_requests", "findings", "next_useful_check"],
    "additionalProperties": False}
SCHEMA_HASH = hashlib.sha256(json.dumps(OUTPUT_SCHEMA, sort_keys=True).encode()).hexdigest()


def _post(path, data, timeout=120):
    request = urllib.request.Request(ENDPOINT + path, data=json.dumps(data).encode(),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def single_prompt(payload):
    if "expected" in payload:
        raise ValueError("Expected answers must never reach a baseline")
    raw_input = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    message = {"role": "user", "content": PROMPT + raw_input}
    request = {"model": MODEL, "messages": [message], "stream": False,
               "format": OUTPUT_SCHEMA, "options": OPTIONS, "keep_alive": "30m"}
    started = time.perf_counter()
    metadata = {"model": MODEL, "endpoint": ENDPOINT, "options": OPTIONS,
                "prompt_sha256": hashlib.sha256(PROMPT.encode()).hexdigest(), "output_schema_sha256": SCHEMA_HASH,
                "input_sha256": hashlib.sha256(raw_input.encode()).hexdigest(),
                "input_level": "typed_snapshot_decision", "response_cache": False,
                "api_cost_usd": 0, "cost_scope": "No API charge; hardware and electricity excluded"}
    response = None
    try:
        response = _post("/api/chat", request)
        metadata.update({k: response.get(k) for k in ("total_duration", "load_duration", "prompt_eval_count", "eval_count", "done_reason")})
        text = response["message"]["content"]
        result = json.loads(text)
        if not isinstance(result, dict) or not isinstance(result.get("proposal", {}).get("promised_halls"), list):
            raise ValueError("Model output lacks the required proposal")
        if not isinstance(result.get("proposal", {}).get("assignments", {}), dict):
            raise ValueError("Model assignments must be an object")
        if not all(isinstance(h, str) for h in result["proposal"]["promised_halls"]):
            raise ValueError("Model hall IDs must be strings")
        if not all(isinstance(units, list) and all(isinstance(u, str) for u in units)
                   for units in result["proposal"].get("assignments", {}).values()):
            raise ValueError("Model assignments must contain unit-ID lists")
        # Required shape failures are reported, never repaired with the candidate engine.
        for key, expected_type in (("findings", list), ("review_requests", list), ("halls", dict)):
            if not isinstance(result.get(key), expected_type):
                raise ValueError(f"Model output lacks valid {key}")
        if not all(isinstance(f, dict) and isinstance(f.get("unit_id"), str)
                   and isinstance(f.get("evidence"), list) for f in result["findings"]):
            raise ValueError("Model findings must identify units and list evidence")
        if not all(isinstance(r, dict) for r in result["review_requests"]):
            raise ValueError("Model review requests must be objects")
        if not isinstance(result.get("human_review_required"), bool):
            raise ValueError("Model human review flag must be boolean")
        if result.get("next_useful_check") is not None and not isinstance(result["next_useful_check"], dict):
            raise ValueError("Model next check must be an object or null")
        if response.get("done_reason") == "length":
            raise ValueError("Model reached its declared output-token limit")
    except (ValueError, KeyError, TypeError, OSError) as exc:
        result = {"proposal": {"promised_halls": [], "assignments": {}},
                  "halls": {hall: {} for hall in payload.get("requirements", {})},
                  "findings": [], "review_requests": [], "human_review_required": True,
                  "next_useful_check": None, "system_error": f"{type(exc).__name__}: {exc}"}
    metadata["elapsed_ms"] = round((time.perf_counter() - started) * 1000, 2)
    result["model_run"] = metadata
    MODEL_RECORDS.append(metadata)
    folder = Path(os.environ.get("KITPROOF_BASELINE_RECORDS", ".kitproof/model-runs"))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / (uuid.uuid4().hex + ".json")).write_text(json.dumps({"request": request, "response": response, "result": result}, indent=2), encoding="utf-8")
    return result


def describe_model():
    model = _post("/api/show", {"model": MODEL})
    with urllib.request.urlopen(ENDPOINT + "/api/tags", timeout=10) as response:
        tags = json.load(response)
    record = next((m for m in tags.get("models", []) if m.get("name") == MODEL), {})
    return {"name": MODEL, "digest": record.get("digest"), "details": model.get("details"),
            "capabilities": model.get("capabilities"), "options": OPTIONS,
            "prompt_sha256": hashlib.sha256(PROMPT.encode()).hexdigest(), "output_schema_sha256": SCHEMA_HASH,
            "input_level": "typed_snapshot_decision"}
