"""Cryptomus payment integration service."""
import hashlib
import json
import base64
from typing import Optional, Dict, Any
import aiohttp
import config


def generate_sign(data: dict) -> str:
    """
    Generate signature for Cryptomus API request.

    Args:
        data: Request payload dictionary

    Returns:
        Base64 encoded signature
    """
    json_data = json.dumps(data, separators=(',', ':'))
    sign_string = base64.b64encode(json_data.encode()).decode() + config.CRYPTOMUS_API_KEY
    sign = hashlib.md5(sign_string.encode()).hexdigest()
    return sign


def verify_webhook_signature(data: dict, received_sign: str) -> bool:
    """
    Verify webhook signature from Cryptomus.

    Args:
        data: Webhook payload
        received_sign: Signature from webhook headers

    Returns:
        True if signature is valid
    """
    # Remove sign from data if present
    data_copy = data.copy()
    data_copy.pop('sign', None)

    # Generate expected signature
    json_data = json.dumps(data_copy, separators=(',', ':'))
    expected_sign = hashlib.md5(
        (base64.b64encode(json_data.encode()).decode() + config.CRYPTOMUS_API_KEY).encode()
    ).hexdigest()

    return expected_sign == received_sign


async def create_invoice(
    order_id: str,
    amount: float,
    currency: str = "USDT",
    lifetime: int = 3600
) -> Optional[Dict[str, Any]]:
    """
    Create payment invoice via Cryptomus API.

    Args:
        order_id: Unique order identifier
        amount: Payment amount
        currency: Crypto currency (USDT, TRX, LTC, etc.)
        lifetime: Invoice lifetime in seconds (default 1 hour)

    Returns:
        Dict with invoice data or None on error
        {
            'url': 'payment_url',
            'invoice_id': 'invoice_id',
            'amount': amount,
            'currency': currency
        }
    """
    if not config.CRYPTOMUS_API_KEY or not config.CRYPTOMUS_MERCHANT_ID:
        print("Cryptomus credentials not configured")
        return None

    url = f"{config.CRYPTOMUS_API_URL}/payment"

    payload = {
        "amount": str(amount),
        "currency": currency,
        "order_id": order_id,
        "lifetime": lifetime,
        "url_callback": f"{config.WEBHOOK_URL}/payment-webhook"
    }

    sign = generate_sign(payload)

    headers = {
        "merchant": config.CRYPTOMUS_MERCHANT_ID,
        "sign": sign,
        "Content-Type": "application/json"
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, headers=headers) as response:
                if response.status == 200:
                    result = await response.json()
                    if result.get('state') == 0:  # Success
                        invoice_data = result['result']
                        return {
                            'url': invoice_data['url'],
                            'invoice_id': invoice_data['uuid'],
                            'amount': amount,
                            'currency': currency
                        }
                    else:
                        print(f"Cryptomus error: {result}")
                        return None
                else:
                    print(f"HTTP error: {response.status}")
                    return None

    except Exception as e:
        print(f"Create invoice error: {e}")
        return None


async def check_payment_status(invoice_id: str) -> Optional[str]:
    """
    Check payment status via Cryptomus API.

    Args:
        invoice_id: Invoice UUID from Cryptomus

    Returns:
        Payment status string or None
        Possible statuses: 'paid', 'pending', 'failed', 'canceled', 'expired'
    """
    if not config.CRYPTOMUS_API_KEY or not config.CRYPTOMUS_MERCHANT_ID:
        return None

    url = f"{config.CRYPTOMUS_API_URL}/payment/info"

    payload = {
        "uuid": invoice_id,
        "order_id": invoice_id  # Can use either
    }

    sign = generate_sign(payload)

    headers = {
        "merchant": config.CRYPTOMUS_MERCHANT_ID,
        "sign": sign,
        "Content-Type": "application/json"
    }

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, headers=headers) as response:
                if response.status == 200:
                    result = await response.json()
                    if result.get('state') == 0:
                        payment_data = result['result']
                        return payment_data.get('status')
                    return None
                else:
                    return None

    except Exception as e:
        print(f"Check payment error: {e}")
        return None


def get_subscription_type_from_amount(amount: float) -> Optional[str]:
    """
    Determine subscription type from payment amount.

    Args:
        amount: Payment amount in USDT

    Returns:
        Subscription type string or None
    """
    if abs(amount - config.PRICE_MONTH) < 0.01:
        return 'month'
    elif abs(amount - config.PRICE_LIFETIME) < 0.01:
        return 'lifetime'
    return None
