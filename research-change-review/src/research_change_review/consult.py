"""One question to a model, kept whole. Uses the clients of MODEC-CE, which is not needed for the rest.

MODEC-CE is at github.com/g-guarin/modec-ce. It is not in the public index of Python packages: do not install by name one that
appears there.

The answer is saved as text, and it does not count if it came empty, cut, from another model or without its consumption.
Keys are received and used; they are never written or shown. `transport` is the function that goes out to the network:
nothing here goes out by itself.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from decimal import Decimal


BUSY = (429, 500, 502, 503, 529)           # the provider did not take the question: it can be asked again


def modec(provider: str, model: str):
    """(client, highest rate) from MODEC-CE for «anthropic» or «deepseek»."""
    from modec_ce.piloto import tarifa_mas_alta
    from modec_ce.proveedores import PROVEEDORES
    return PROVEEDORES[provider], tarifa_mas_alta(provider, model)


class Budget:
    def __init__(self, cap_usd: str) -> None:
        self.cap, self.spent = Decimal(cap_usd), Decimal(0)
        if not self.cap.is_finite() or self.cap <= 0:
            raise ValueError("the cap must be a positive amount")

    def reserve(self, most: Decimal) -> None:
        if self.spent + most > self.cap:
            raise PermissionError("the question could cost %.4f USD and only %.4f are left" % (most, self.cap - self.spent))


def ask(client, rate, url: str, model: str, prompt: str, key: str, transport, budget: Budget, save_as: str, max_output: int = 4000, seconds: float = 240.0,
        tries: int = 1, wait: float = 20.0) -> dict:
    """Returns {"usable", "reason", "text", ...}. If the consumption is unknown, the most it could cost counts as spent.

    `tries`: how many times to ask if the provider is busy, waiting a little longer each time. `status` is what it answered; 0 if nothing."""
    if os.path.exists(save_as):
        raise FileExistsError(save_as)
    most = Decimal(rate.costo(0, 0, max_output, len(prompt.encode("utf-8")) + 200))
    budget.reserve(most)
    r = {"usable": False, "reason": "", "text": "", "model_asked": model, "model_answered": None, "status": 0, "stopped": None, "cost_usd": str(most), "cost_known": False,
         "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(), "answer_sha256": None}
    try:
        for n in range(1, tries + 1):
            status, raw = transport(url, client.cabeceras(key), json.dumps(client.cuerpo(model, [prompt], max_output, {})).encode("utf-8"), seconds)
            if status not in BUSY or n == tries:
                break
            time.sleep(wait * n)
        r["status"] = status
        data = json.loads(raw.decode("utf-8")) if status == 200 else None
    except Exception as e:                                   # its text could carry data of the connection: only its class is kept
        budget.spent += most
        return {**r, "reason": "no valid answer (%s)" % type(e).__name__}
    if status != 200:
        budget.spent += most
        return {**r, "reason": "the provider answered with error %s" % status}
    if not isinstance(data, dict) or not data:
        budget.spent += most
        return {**r, "reason": "the answer has no content"}
    try:
        text = client.texto_respuesta(data)
        text = text if isinstance(text, str) else ""
    except Exception:
        text = ""
    with open(save_as, "x", encoding="utf-8", newline="\n") as f:
        f.write(text)
    choices = data.get("choices")
    stopped = data.get("stop_reason") or (choices[0].get("finish_reason") if isinstance(choices, list) and choices and isinstance(choices[0], dict) else None)
    r.update(text=text, answer_sha256=hashlib.sha256(text.encode("utf-8")).hexdigest(), model_answered=data.get("model"), stopped=stopped)
    use = client.normalizar(data.get("usage"))
    if use.evaluable:
        cost = Decimal(rate.costo(use.acierto, use.fallo, use.salida, use.escritura))
        r.update(cost_usd=str(cost), cost_known=True)
    budget.spent += Decimal(r["cost_usd"])
    answered = r["model_answered"]
    if not use.evaluable:
        r["reason"] = "the provider did not report the consumption"
    elif not text.strip():
        r["reason"] = "the answer came without text"
    elif stopped not in ("end_turn", "stop"):
        r["reason"] = "the answer was cut (%s)" % stopped
    elif not isinstance(answered, str) or not (answered == model or answered.startswith(model + "-")):
        r["reason"] = "another model answered (%s)" % answered
    else:
        r["usable"] = True
    return r
