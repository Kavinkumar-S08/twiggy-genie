import asyncio
from getpass import getpass

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


def print_result(title, result):
    print(f"\n{title}")

    for content in result.content:
        if content.type == "text":
            print(content.text)

    if result.isError:
        print("Tool execution failed.")


async def main():
    token = getpass("Enter your Twiggy JWT: ")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    async with httpx.AsyncClient(
        headers=headers,
        timeout=httpx.Timeout(30, read=300)
    ) as http_client:

        async with streamable_http_client(
            "http://127.0.0.1:8001/mcp",
            http_client=http_client
        ) as (read_stream, write_stream, get_session_id):

            async with ClientSession(
                read_stream,
                write_stream
            ) as session:

                await session.initialize()

                tools = await session.list_tools()

                print("\nAvailable MCP tools:")
                for tool in tools.tools:
                    print("-", tool.name)

                # 1. Authenticated user
                user_result = await session.call_tool(
                    "who_am_i",
                    {}
                )
                print_result("Authenticated user:", user_result)

                # 2. Restaurant search
                restaurant_result = await session.call_tool(
                    "search_restaurants",
                    {
                        "city": "Chennai",
                        "is_open": True,
                        "skip": 0,
                        "limit": 10
                    }
                )
                print_result("Restaurant search result:", restaurant_result)

                # 3. Restaurant menu
                menu_result = await session.call_tool(
                    "get_menu",
                    {
                        "restaurant_id": "R018",
                        "diet": "veg",
                        "allergens": ["peanuts"],
                        "max_price": 300,
                        "skip": 0,
                        "limit": 10
                    }
                )
                print_result("Restaurant menu result:", menu_result)

                # 4. Add to cart
                add_result = await session.call_tool(
                    "add_to_cart",
                    {
                        "dish_id": "D0437",
                        "quantity": 2
                    }
                )
                print_result("Add to cart result:", add_result)

                # 5. View cart
                cart_result = await session.call_tool(
                    "view_cart",
                    {}
                )
                print_result("View cart result:", cart_result)

                # 6. Preview Order
                result = await session.call_tool(
                    "preview_order",
                    {}
                )

                print("\nCheckout preview result:")

                for content in result.content:
                    if content.type == "text":
                        print(content.text)


                # 7. Place Order

                confirmation_id = input(
                    "\nEnter checkout confirmation ID: "
                ).strip()

                result = await session.call_tool(
                    "place_order",
                    {
                        "confirmation_id": confirmation_id
                    }
                )

                print("\nPlace order result:")

                for content in result.content:
                    if content.type == "text":
                        print(content.text)


                # 8. Track Order

                track_result = await session.call_tool(
                    "track_order",
                    {
                        "order_id": 10
                    }
                )

                print("\nTrack order result:")
                print(track_result)


                # 9. Cancel Order

                cancel_result = await session.call_tool(
                    "cancel_order",
                    {
                        "order_id": 10
                    }
                )

                print("\nCancel order result:")
                print(cancel_result)


                # 10. Search restaurants with vegetarian_only filter

                result = await session.call_tool(
                    "search_restaurants",
                    arguments={
                        "city": "Chennai",
                        "is_open": True,
                        "vegetarian_only": True,
                        "limit": 10
                    }
                )
                print("\nVegetarian-only restaurant search result:")
                print(result)


                # 11. Search restaurants with vegetarian_friendly filter

                result = await session.call_tool(
                    "search_restaurants",
                    arguments={
                        "city": "Chennai",
                        "is_open": True,
                        "vegetarian_friendly": True,
                        "limit": 10
                    }
                )
                print("\nVegetarian-friendly restaurant search result:")
                print(result)


if __name__ == "__main__":
    asyncio.run(main())