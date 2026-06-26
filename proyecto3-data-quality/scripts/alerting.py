"""
Envía una alerta cuando una validación crítica de calidad de datos falla.

Usa el formato estándar de Slack Incoming Webhooks (payload con "text" y
bloques), pero funciona con cualquier servicio compatible (Discord, Teams
vía conector, un endpoint propio, etc.).

Si la variable de entorno QUALITY_ALERT_WEBHOOK_URL no está configurada,
la alerta se simula: se imprime el payload exacto que se habría enviado.
Esto permite que el pipeline sea completamente runnable en un entorno de
portafolio/CI sin necesitar credenciales reales, mientras el código que
sí habla con el webhook es el mismo que se usaría en producción.
"""
from __future__ import annotations

import json
import os

import requests


def _build_slack_payload(report) -> dict:
    failures = report.critical_failures
    lines = [f"*Alerta de calidad de datos* — {len(failures)} validación(es) crítica(s) fallaron"]
    for r in failures[:10]:
        lines.append(f"• `{r.table}.{r.column}` — {r.expectation_type}")
    if len(failures) > 10:
        lines.append(f"... y {len(failures) - 10} más")

    return {
        "text": "\n".join(lines),
        "blocks": [
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": "\n".join(lines)},
            }
        ],
    }


def send_alert(report) -> bool:
    """Envía (o simula) una alerta. Devuelve True si se envió/simuló sin error."""
    webhook_url = os.environ.get("QUALITY_ALERT_WEBHOOK_URL")
    payload = _build_slack_payload(report)

    if not webhook_url:
        print("\n[SIMULACIÓN DE ALERTA] QUALITY_ALERT_WEBHOOK_URL no está configurada.")
        print("Payload que se habría enviado a Slack:")
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return True

    try:
        response = requests.post(webhook_url, json=payload, timeout=10)
        response.raise_for_status()
        print(f"Alerta enviada correctamente a {webhook_url}")
        return True
    except requests.RequestException as exc:
        print(f"ERROR al enviar la alerta: {exc}")
        return False
