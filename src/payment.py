import os
import json
import uuid
import requests
from dotenv import load_dotenv

load_dotenv()

MERCADOPAGO_ACCESS_TOKEN = os.getenv("MERCADOPAGO_ACCESS_TOKEN", "")
MERCADOPAGO_API = "https://api.mercadopago.com"


def create_pix_payment(
    amount: float,
    description: str,
    device_id: str,
) -> dict | None:
    if not MERCADOPAGO_ACCESS_TOKEN:
        return {
            "error": "Mercado Pago nao configurado. "
                     "Configure MERCADOPAGO_ACCESS_TOKEN no .env"
        }

    idempotency_key = str(uuid.uuid4())

    payload = {
        "transaction_amount": amount,
        "description": description,
        "payment_method_id": "pix",
        "payer": {
            "entity_type": "individual",
            "type": "customer",
        },
        "metadata": {
            "device_id": device_id,
        },
        "notification_url": (
            "https://webhook.site/your-webhook-url"
        ),
    }

    headers = {
        "Authorization": f"Bearer {MERCADOPAGO_ACCESS_TOKEN}",
        "Content-Type": "application/json",
        "X-Idempotency-Key": idempotency_key,
    }

    try:
        response = requests.post(
            f"{MERCADOPAGO_API}/v1/payments",
            json=payload,
            headers=headers,
            timeout=15,
        )
        data = response.json()

        if response.status_code in (200, 201):
            pix_data = data.get("point_of_interaction", {})
            transaction_data = pix_data.get("transaction_data", {})
            return {
                "payment_id": data.get("id"),
                "status": data.get("status"),
                "qr_code": transaction_data.get("qr_code"),
                "qr_code_base64": transaction_data.get("qr_code_base64"),
                "ticket_url": transaction_data.get("ticket_url"),
                "amount": amount,
            }
        else:
            return {"error": data.get("message", "Erro ao criar pagamento")}
    except Exception as e:
        return {"error": str(e)}


def check_payment_status(payment_id: int) -> dict | None:
    if not MERCADOPAGO_ACCESS_TOKEN:
        return None

    headers = {
        "Authorization": f"Bearer {MERCADOPAGO_ACCESS_TOKEN}",
    }

    try:
        response = requests.get(
            f"{MERCADOPAGO_API}/v1/payments/{payment_id}",
            headers=headers,
            timeout=10,
        )
        if response.status_code == 200:
            return response.json()
    except Exception:
        pass
    return None


PRICING_PLANS = {
    "5_analyses": {
        "label": "5 analises extras",
        "amount": 4.90,
        "quota_add": 5,
        "description": "Pacote com 5 analises extras - ResuMax",
    },
    "10_analyses": {
        "label": "10 analises extras",
        "amount": 7.90,
        "quota_add": 10,
        "description": "Pacote com 10 analises extras - ResuMax",
    },
    "ilimitado_30d": {
        "label": "Ilimitado por 30 dias",
        "amount": 19.90,
        "quota_add": 999,
        "description": "Acesso ilimitado por 30 dias - ResuMax",
    },
}
