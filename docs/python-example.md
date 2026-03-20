# Ejemplo Minimo en Python (Flask)

Este ejemplo muestra lo esencial para:
- Verificar el webhook con `GET /webhook`.
- Validar la firma `X-Hub-Signature-256` con `APP_SECRET`.
- Leer eventos entrantes de mensajes en `POST /webhook`.

```python
from flask import Flask, request, abort
import os
import hmac
import hashlib

app = Flask(__name__)

VERIFY_TOKEN = os.environ["VERIFY_TOKEN"]
APP_SECRET = os.environ["APP_SECRET"]
PORT = int(os.getenv("PORT", "8000"))


@app.get("/webhook")
def verify_webhook():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        return challenge, 200
    return "forbidden", 403


@app.post("/webhook")
def receive_webhook():
    raw_body = request.get_data()
    signature = request.headers.get("X-Hub-Signature-256", "")

    expected = "sha256=" + hmac.new(
        APP_SECRET.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(signature, expected):
        abort(401)

    body = request.get_json(silent=True) or {}
    for entry in body.get("entry", []):
        for change in entry.get("changes", []):
            value = change.get("value", {})
            for msg in value.get("messages", []):
                print(
                    {
                        "id": msg.get("id"),
                        "from": msg.get("from"),
                        "type": msg.get("type"),
                        "text": (msg.get("text") or {}).get("body"),
                    }
                )

    return "ok", 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=True)
```

## Ejecucion local rapida

1. Crear y activar entorno virtual.
2. Instalar dependencias:
   - `pip install flask`
3. Definir variables en `.env` (ver `docs/env-vars.md`).
4. Ejecutar:
   - `python run.py`

## Nota sobre exponer localhost con ngrok

Meta necesita una URL publica para verificar y enviar eventos al webhook. En local, podes exponer el puerto con ngrok:

- `ngrok http 8000`

Luego usar la URL HTTPS generada por ngrok como `Callback URL` en Meta, apuntando a `/webhook`.
