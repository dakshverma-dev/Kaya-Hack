"""Hugging Face model features: a grounded shift briefing, plan Q&A and a vision cross-check.

The models explain and cross-check; they never decide. Every answer is built only
from the saved plan's facts, every unit ID the model mentions is checked against
those facts, and a vision reading that disagrees with the local OCR only raises a
manual check. No model output changes eligibility, allocation or reservations.
Calls go to Hugging Face Inference Providers (OpenAI-compatible router) with
HF_TOKEN. Without a token every feature reports that it is not connected.
"""
import base64
import json
import os
import re
import time
import urllib.error
import urllib.request

ROUTER = os.environ.get("HF_ROUTER_URL", "https://router.huggingface.co/v1/chat/completions")
DEFAULT_TEXT_MODELS = ("Qwen/Qwen4-35B-A3B:fastest", "meta-llama/Llama-3.1-8B-Instruct:fastest")
DEFAULT_VISION_MODELS = ("Qwen/Qwen4-35B-A3B:fastest", "Qwen/Qwen2.5-VL-7B-Instruct:fastest")
UNIT_REF = re.compile(r"\[([A-Za-z0-9_-]{1,24})\]")
THINK = re.compile(r"<think>.*?</think>", re.S | re.I)


class AssistantError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def token():
    return os.environ.get("HF_TOKEN") or os.environ.get("HUGGINGFACE_API_KEY") or ""


def models(kind):
    configured = os.environ.get("HF_VISION_MODEL" if kind == "vision" else "HF_TEXT_MODEL", "")
    chosen = [m.strip() for m in configured.split(",") if m.strip()]
    return chosen or list(DEFAULT_VISION_MODELS if kind == "vision" else DEFAULT_TEXT_MODELS)


def status():
    return {"connected": bool(token()), "provider": "Hugging Face Inference Providers",
            "text_model": models("text")[0], "vision_model": models("vision")[0]}


def _post(payload, timeout):
    request = urllib.request.Request(ROUTER, data=json.dumps(payload).encode(), method="POST", headers={
        "Authorization": f"Bearer {token()}", "Content-Type": "application/json",
        "User-Agent": "KitProof/1.0"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read())


def chat(kind, messages, *, max_tokens=500, temperature=0.1, timeout=45, transport=None):
    """Try each configured model in turn; return (text, model)."""
    if not token():
        raise AssistantError("ai_not_connected", "Add a Hugging Face token (HF_TOKEN) to enable model features")
    send = transport or _post
    last = None
    for model in models(kind):
        payload = {"model": model, "messages": messages, "max_tokens": max_tokens,
                   "temperature": temperature, "stream": False}
        try:
            data = send(payload, timeout)
            text = data["choices"][0]["message"]["content"] or ""
            if isinstance(text, list):
                text = "".join(part.get("text", "") for part in text if isinstance(part, dict))
            text = THINK.sub("", text).strip()
            if text:
                return text, data.get("model") or model
            last = AssistantError("ai_empty", "The model returned an empty answer")
        except urllib.error.HTTPError as exc:
            detail = exc.read()[:300].decode("utf-8", "replace")
            if exc.code in (401, 403):
                raise AssistantError("ai_unauthorised",
                                     "The Hugging Face token was rejected; check its Inference Providers permission") from exc
            if exc.code == 429:
                raise AssistantError("ai_rate_limited", "Hugging Face is rate limiting this token; try again shortly") from exc
            last = AssistantError("ai_model_unavailable", f"{model} is unavailable ({exc.code}): {detail}")
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last = AssistantError("ai_unreachable", f"Could not reach Hugging Face ({type(exc).__name__})")
        except (KeyError, IndexError, TypeError, ValueError):
            last = AssistantError("ai_bad_response", f"{model} returned an unexpected response")
    raise last


# --- Grounding -------------------------------------------------------------------------------

def plan_facts(assessment, records, labels=None):
    """A compact, complete statement of the saved plan; the only thing the model may use."""
    labels = labels or {}
    crews = {}
    for hall, info in sorted(assessment["halls"].items()):
        required = info["required"] if isinstance(info["required"], dict) else {"C": info["required"]}
        crews[hall] = {"status": info["status"],
                       "required": {labels.get(k, k): v for k, v in required.items()},
                       "picks": [{"unit": p["unit_id"], "item": labels.get(p["item_id"], p["item_id"]),
                                  "rack": p["station"]} for p in info["picks"]],
                       "missing_units": info["gap"]}
    check = assessment.get("next_useful_check")
    return {
        "crews_with_complete_kit": assessment["proposal"]["promised_halls"],
        "equal_priority_choices": assessment["tied_plans"],
        "crews": crews,
        "units": [{"unit": f["unit_id"], "status": f["status"], "rack": f["location"],
                   "checks_passed": [k for k, v in f["evidence_checks"].items() if v],
                   "requested_check": f["requested_check"]} for f in assessment["findings"]],
        "unreadable_or_unresolved_sightings": sum(1 for r in assessment["review_requests"] if not r.get("unit_id")),
        "next_useful_check": None if not check else {
            "unit": check.get("unit_id"), "rack": check.get("station"), "check": check.get("check"),
            "could_change_plan": check.get("would_change_plan")},
        "reservations": [{"unit": r["unit_id"], "crew": r["hall"]} for r in records.get("reservations", [])],
        "shift_priority": records.get("priority") or records.get("priority_groups") or [],
        "evidence_completeness_out_of_100": assessment["confidence"]["score"],
        "rules": ["A physical unit serves at most one crew",
                  "A delivery note alone never makes stock usable",
                  "An unreadable label never counts as stock",
                  "Confirmed reservations are protected",
                  "The plan is advisory; it does not reserve or dispatch anything"],
    }


SYSTEM = (
    "You assist a construction site storekeeper. Use ONLY the JSON facts provided. "
    "Never invent units, racks, crews or quantities. Write every physical unit ID in square brackets, "
    "for example [J17]. Never say stock is reserved, dispatched or approved by this plan: the plan is advisory. "
    "If the facts do not answer something, say so plainly. Plain English, no markdown headings, no tables."
)


def verify(text, facts):
    """Every bracketed unit reference must exist in the facts."""
    known = {u["unit"] for u in facts["units"]}
    known |= {p["unit"] for c in facts["crews"].values() for p in c["picks"]}
    if facts.get("next_useful_check") and facts["next_useful_check"].get("unit"):
        known.add(facts["next_useful_check"]["unit"])
    known |= {r["unit"] for r in facts["reservations"]}
    cited = list(dict.fromkeys(UNIT_REF.findall(text)))
    return {"verified_units": [u for u in cited if u in known],
            "unknown_units": [u for u in cited if u not in known],
            "grounded": not [u for u in cited if u not in known]}


def briefing(facts, *, transport=None):
    prompt = ("Write the start-of-shift briefing in at most 150 words, as four short labelled lines: "
              "'Ready:' which crews can be supplied and the exact units to pick with racks; "
              "'Blocked:' which crews cannot and why in one clause; "
              "'Next check:' the single next useful check; "
              "'Caution:' one rule from the facts that matters today.\n\nFACTS:\n" + json.dumps(facts))
    started = time.perf_counter()
    text, model = chat("text", [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
                       max_tokens=420, transport=transport)
    return {"kind": "briefing", "text": text, "model": model, **verify(text, facts),
            "elapsed_ms": round((time.perf_counter() - started) * 1000), "advisory": True}


def ask(facts, question, *, transport=None):
    if not isinstance(question, str) or not question.strip():
        raise AssistantError("invalid_question", "Ask a question about this plan")
    question = question.strip()[:400]
    prompt = ("Answer the storekeeper's question in at most 120 words using only the facts. "
              "If the facts cannot answer it, reply: 'This plan does not say.' and name the record that would.\n\n"
              f"FACTS:\n{json.dumps(facts)}\n\nQUESTION: {question}")
    started = time.perf_counter()
    text, model = chat("text", [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt}],
                       max_tokens=360, transport=transport)
    return {"kind": "answer", "question": question, "text": text, "model": model, **verify(text, facts),
            "elapsed_ms": round((time.perf_counter() - started) * 1000), "advisory": True}


def _json_object(text):
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        return None
    try:
        value = json.loads(match.group(0))
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def cross_check(image_png, classification, *, transport=None):
    """A second, independent reading of the crop. Disagreement only asks for a manual check."""
    data_url = "data:image/png;base64," + base64.b64encode(image_png).decode("ascii")
    prompt = ("This photo should show one carton label (an ID like J17: the letter J then digits) and one rack card "
              "(G or R then digits, like R2). Transcribe exactly what is printed. If a character is covered, "
              "blurred or ambiguous, use null for that field. Reply with JSON only: "
              '{"unit": "J17" or null, "rack": "R2" or null, "notes": "short"}')
    started = time.perf_counter()
    text, model = chat("vision", [{"role": "user", "content": [
        {"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": data_url}}]}],
        max_tokens=200, temperature=0, transport=transport)
    reading = _json_object(text) or {}

    def clean(value, pattern):
        value = str(value).strip().upper() if value not in (None, "", "null") else None
        return value if value and re.fullmatch(pattern, value) else None

    unit, rack = clean(reading.get("unit"), r"J[0-9]{2,6}"), clean(reading.get("rack"), r"[GR][0-9]{1,4}")
    ocr_unit, ocr_rack = classification.get("unit_id"), classification.get("station")
    if not reading:
        verdict, message = "model_unclear", "The vision model did not give a usable reading. Rely on the local reading and a manual look."
    elif unit == ocr_unit and rack == ocr_rack:
        verdict, message = "agree", "Both readers agree."
    elif ocr_unit is None and unit:
        verdict, message = "needs_check", (f"The vision model read {unit}, but the local reader could not. "
                                           "The label still counts as unreadable; confirm it by eye or retake the photo.")
    else:
        verdict, message = "disagree", (f"The readers disagree (local: {ocr_unit or 'unreadable'} at {ocr_rack or 'no rack'}; "
                                        f"vision: {unit or 'unreadable'} at {rack or 'no rack'}). Check the carton before relying on this reading.")
    return {"kind": "cross_check", "verdict": verdict, "message": message, "model": model,
            "vision": {"unit": unit, "rack": rack, "notes": str(reading.get("notes", ""))[:200]},
            "local": {"unit": ocr_unit, "rack": ocr_rack},
            "elapsed_ms": round((time.perf_counter() - started) * 1000), "advisory": True,
            "changes_plan": False}
