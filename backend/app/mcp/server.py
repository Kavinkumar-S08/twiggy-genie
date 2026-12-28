import os
import httpx
import uvicorn

from contextlib import asynccontextmanager

from starlette.applications import Starlette
from starlette.routing import Mount
from mcp.server.transport_security import TransportSecuritySettings 
from mcp.server.fastmcp import FastMCP
from mcp.server.auth.settings import AuthSettings
from mcp.server.auth.middleware.auth_context import get_access_token

from app.mcp.token_verifier import TwiggyTokenVerifier


COMMERCE_API_BASE_URL = os.getenv("COMMERCE_API_BASE_URL")

MCP_PUBLIC_URL = os.getenv("MCP_PUBLIC_URL")

if not COMMERCE_API_BASE_URL:
    raise ValueError("COMMERCE_API_BASE_URL is missing")

if not MCP_PUBLIC_URL:
    raise ValueError("MCP_PUBLIC_URL is missing")


mcp = FastMCP(
    "Twiggy Genie",
    token_verifier=TwiggyTokenVerifier(),
    auth=AuthSettings(
        issuer_url=COMMERCE_API_BASE_URL,
        resource_server_url=f"{MCP_PUBLIC_URL}/mcp",
        required_scopes=[],
        validate_token_resource=False
    ),
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[
            "twiggy-genie-mcp-4diu.onrender.com"
        ]
    )
)

@mcp.tool()
def twiggy_health() -> dict:
    """Check whether Twiggy Genie MCP server is running."""
    return {
        "status": "healthy",
        "service": "Twiggy Genie MCP Server"
    }


@mcp.tool()
def who_am_i() -> dict:
    """Return the authenticated Twiggy user identity."""

    access_token = get_access_token()

    if access_token is None:
        raise ValueError("Authentication required")

    return {
        "authenticated": True,
        "user_id": int(access_token.subject),
        "client_id": access_token.client_id
    }


@mcp.tool()
async def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = None,
    is_open: bool | None = None,
    search: str | None = None,
    vegetarian_friendly: bool = False,
    vegetarian_only: bool = False,
    skip: int = 0,
    limit: int = 20
) -> dict:
    """Search Twiggy restaurants using available filters."""

    access_token = get_access_token()

    if access_token is None:
        raise ValueError("Authentication required")

    if skip < 0:
        raise ValueError("skip cannot be negative")

    if limit < 1 or limit > 100:
        raise ValueError("limit must be between 1 and 100")

    if min_rating is not None and not 0 <= min_rating <= 5:
        raise ValueError("min_rating must be between 0 and 5")

    params = {
        "city": city,
        "cuisine": cuisine,
        "min_rating": min_rating,
        "is_open": is_open,
        "search": search,
        "vegetarian_friendly": vegetarian_friendly,
        "vegetarian_only": vegetarian_only,
        "skip": skip,
        "limit": limit
    }

    params = {
        key: value
        for key, value in params.items()
        if value is not None
    }

    headers = {
        "Authorization": f"Bearer {access_token.token}"
    }

    async with httpx.AsyncClient(timeout=20) as client:
        try:
            response = await client.get(
                f"{COMMERCE_API_BASE_URL}/api/restaurants",
                params=params,
                headers=headers
            )
            response.raise_for_status()
            return response.json()

        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Restaurant API returned HTTP {exc.response.status_code}"
            ) from exc

        except httpx.RequestError as exc:
            raise RuntimeError(
                "Unable to connect to Twiggy Commerce API"
            ) from exc


@mcp.tool()
async def get_menu(
    restaurant_id: str,
    diet: str | None = None,
    allergens: list[str] | None = None,
    session_allergens: list[str] | None = None,
    max_price: float | None = None,
    spice_level: str | None = None,
    min_rating: float | None = None,
    search: str | None = None,
    skip: int = 0,
    limit: int = 50
) -> dict:
    """
    Retrieve restaurant dishes with dietary, allergen,
    price, spice, rating and name filters.

    session_allergens contains temporary allergies
    mentioned during the current Genie conversation.
    """

    access_token = get_access_token()

    if access_token is None:
        raise ValueError("Authentication required")

    if not restaurant_id.strip():
        raise ValueError("Restaurant ID is required")

    if diet is not None and diet not in {
        "veg", "jain", "eggetarian", "nonveg"
    }:
        raise ValueError("Invalid diet type")

    if max_price is not None and max_price < 0:
        raise ValueError("Maximum price cannot be negative")

    if min_rating is not None and not 0 <= min_rating <= 5:
        raise ValueError("Minimum rating must be between 0 and 5")

    if skip < 0:
        raise ValueError("skip cannot be negative")

    if limit < 1 or limit > 100:
        raise ValueError("limit must be between 1 and 100")

    effective_allergens = sorted({
        allergen.strip().lower()
        for allergen in (allergens or []) + (session_allergens or [])
        if isinstance(allergen, str) and allergen.strip()
    })

    print("DEBUG MCP ALLERGENS:", {
        "allergens": allergens,
        "session_allergens": session_allergens,
        "effective_allergens": effective_allergens,
        }
    )

    params = {
        "diet": diet,
        "allergens": effective_allergens,
        "max_price": max_price,
        "spice_level": spice_level,
        "min_rating": min_rating,
        "search": search,
        "skip": skip,
        "limit": limit
    }

    params = {
        key: value
        for key, value in params.items()
        if value is not None
    }

    headers = {
        "Authorization": f"Bearer {access_token.token}"
    }

    async with httpx.AsyncClient(timeout=20) as client:
        try:
            response = await client.get(
                f"{COMMERCE_API_BASE_URL}/api/restaurants/{restaurant_id}/menu",
                params=params,
                headers=headers
            )
            response.raise_for_status()
            return response.json()

        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Menu API returned HTTP {exc.response.status_code}"
            ) from exc

        except httpx.RequestError as exc:
            raise RuntimeError(
                "Unable to connect to Twiggy Commerce API"
            ) from exc


@mcp.tool()
async def add_to_cart(
    dish_id: str,
    quantity: int = 1,
    session_allergens: list[str] | None = None
) -> dict:
    """
    Add a dish to the authenticated user's cart.

    session_allergens contains temporary allergies
    mentioned during the current Genie conversation.
    """

    access_token = get_access_token()

    if access_token is None:
        raise ValueError("Authentication required")

    if not dish_id.strip():
        raise ValueError("Dish ID is required")

    if quantity < 1 or quantity > 50:
        raise ValueError("Quantity must be between 1 and 50")

    headers = {
        "Authorization": f"Bearer {access_token.token}"
    }

    payload = {
        "dish_id": dish_id,
        "quantity": quantity,
        "session_allergens": session_allergens or []
    }

    async with httpx.AsyncClient(timeout=20) as client:
        try:
            response = await client.post(
                f"{COMMERCE_API_BASE_URL}/api/cart/items",
                json=payload,
                headers=headers
            )
            response.raise_for_status()
            return response.json()

        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Cart API returned HTTP {exc.response.status_code}: "
                f"{exc.response.text}"
            ) from exc

        except httpx.RequestError as exc:
            raise RuntimeError(
                "Unable to connect to Twiggy Cart API"
            ) from exc


@mcp.tool()
async def view_cart() -> dict:
    """Retrieve the authenticated user's current Twiggy cart."""

    access_token = get_access_token()

    if access_token is None:
        raise ValueError("Authentication required")

    headers = {
        "Authorization": f"Bearer {access_token.token}"
    }

    async with httpx.AsyncClient(timeout=20) as client:
        try:
            response = await client.get(
                f"{COMMERCE_API_BASE_URL}/api/cart",
                headers=headers
            )
            response.raise_for_status()
            return response.json()

        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Cart API returned HTTP {exc.response.status_code}: "
                f"{exc.response.text}"
            ) from exc

        except httpx.RequestError as exc:
            raise RuntimeError(
                "Unable to connect to Twiggy Cart API"
            ) from exc


@mcp.tool()
async def preview_order(
    session_allergens: list[str] | None = None
) -> dict:
    """
    Generate a checkout preview for the authenticated user's cart.
    Does not place any restaurant orders.
    """

    access_token = get_access_token()

    if access_token is None:
        raise ValueError("Authentication required")

    headers = {
        "Authorization": f"Bearer {access_token.token}"
    }

    payload = {
        "session_allergens": session_allergens or []
    }

    async with httpx.AsyncClient(timeout=30) as client:
        try:
            response = await client.post(
                f"{COMMERCE_API_BASE_URL}/api/checkout/preview",
                json=payload,
                headers=headers
            )
            response.raise_for_status()
            return response.json()

        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Checkout API returned HTTP {exc.response.status_code}: "
                f"{exc.response.text}"
            ) from exc

        except httpx.RequestError as exc:
            raise RuntimeError(
                "Unable to connect to Twiggy Checkout API"
            ) from exc


@mcp.tool()
async def place_order(
    confirmation_id: str,
    session_allergens: list[str] | None = None
) -> dict:
    """
    Place the authenticated user's checkout using a valid confirmation ID.
    """

    access_token = get_access_token()

    if access_token is None:
        raise ValueError("Authentication required")

    if not confirmation_id.strip():
        raise ValueError("Confirmation ID is required")

    headers = {
        "Authorization": f"Bearer {access_token.token}"
    }

    payload = {
        "confirmation_id": confirmation_id,
        "session_allergens": session_allergens or []
    }

    async with httpx.AsyncClient(timeout=30) as client:
        try:
            response = await client.post(
                f"{COMMERCE_API_BASE_URL}/api/checkout/place",
                json=payload,
                headers=headers
            )
            response.raise_for_status()
            return response.json()

        except httpx.HTTPStatusError as exc:
            raise RuntimeError(
                f"Checkout API returned HTTP {exc.response.status_code}: "
                f"{exc.response.text}"
            ) from exc

        except httpx.RequestError as exc:
            raise RuntimeError(
                "Unable to connect to Twiggy Checkout API"
            ) from exc


@mcp.tool()
async def track_order(order_id: int) -> dict:
    """Track an existing order using its order ID."""

    access_token = get_access_token()

    if access_token is None:
        raise ValueError("Authentication required.")

    if order_id < 1:
        raise ValueError("A valid order ID is required.")

    headers = {
        "Authorization": f"Bearer {access_token.token}"
    }

    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.get(
            f"{COMMERCE_API_BASE_URL}/api/orders/{order_id}",
            headers=headers,
        )
        response.raise_for_status()
        return response.json()


@mcp.tool()
async def cancel_order(order_id: int) -> dict:
    """Cancel an eligible order belonging to the authenticated user."""

    access_token = get_access_token()

    if access_token is None:
        raise ValueError("Authentication required.")

    if order_id < 1:
        raise ValueError("A valid order ID is required.")

    headers = {
        "Authorization": f"Bearer {access_token.token}"
    }

    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(
            f"{COMMERCE_API_BASE_URL}/api/orders/{order_id}/cancel",
            headers=headers,
        )
        response.raise_for_status()
        return response.json()


@asynccontextmanager
async def lifespan(app: Starlette):
    async with mcp.session_manager.run():
        yield


app = Starlette(
    routes=[
        Mount("/", app=mcp.streamable_http_app())
    ],
    lifespan=lifespan
)


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(os.getenv("PORT", "8001"))
    )