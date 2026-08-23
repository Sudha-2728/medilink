"""Thin wrapper around the Stripe SDK — all Stripe interaction for the whole
platform goes through billing-service, exactly like Keycloak only goes through
identity-service. Fails closed with a clear configuration error rather than
silently no-op'ing when STRIPE_API_KEY is missing, the same honest-failure
pattern as GeminiProvider in ai-orchestration-service — a missing key must never
be mistaken for "the Stripe call ran and succeeded"."""

import stripe

from app.core.config import settings


class StripeConfigError(Exception):
    pass


def _client() -> stripe:
    if not settings.stripe_api_key:
        raise StripeConfigError(
            "STRIPE_API_KEY is not configured — billing-service cannot talk to Stripe. "
            "Set it before creating customers or subscriptions."
        )
    stripe.api_key = settings.stripe_api_key
    return stripe


def create_customer(tenant_id: str, tenant_name: str, email: str) -> str:
    client = _client()
    customer = client.Customer.create(name=tenant_name, email=email, metadata={"tenant_id": tenant_id})
    return customer.id


def create_subscription(customer_id: str, price_id: str) -> str:
    client = _client()
    subscription = client.Subscription.create(customer=customer_id, items=[{"price": price_id}])
    return subscription.id


def construct_webhook_event(payload: bytes, sig_header: str) -> dict:
    if not settings.stripe_webhook_secret:
        raise StripeConfigError("STRIPE_WEBHOOK_SECRET is not configured — cannot verify webhook signatures.")
    return stripe.Webhook.construct_event(payload, sig_header, settings.stripe_webhook_secret)
