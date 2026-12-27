from langchain_core.tools import StructuredTool

from app.agent.mcp_client import get_mcp_tools


ALLERGY_SENSITIVE_TOOLS = {
    "get_menu",
    "add_to_cart",
    "preview_order",
    "place_order",
}


def get_effective_allergens(session_context: dict) -> list[str]:
    profile_allergens = session_context.get("profile_allergens", [])
    session_allergens = session_context.get("allergens", [])

    return sorted({
        allergen.strip().lower()
        for allergen in profile_allergens + session_allergens
        if isinstance(allergen, str) and allergen.strip()
    })


async def load_genie_tools(
    access_token: str,
    session_context: dict,
):
    client, tools = await get_mcp_tools(access_token)

    print("DEBUG AVAILABLE MCP TOOLS:", [tool.name for tool in tools])

    allowed_tools = {
        "twiggy_health",
        "who_am_i",
        "search_restaurants",
        "get_menu",
        "add_to_cart",
        "view_cart",
        "preview_order",
        "place_order",
        "track_order",
        "cancel_order",
    }

    genie_tools = []

    for tool in tools:
        if tool.name not in allowed_tools:
            continue

        if tool.name in ALLERGY_SENSITIVE_TOOLS:

            async def wrapped_tool(_tool=tool, **kwargs):
                effective_allergens = get_effective_allergens(
                    session_context
                )
                print("DEBUG BEFORE MCP CALL:", kwargs)
                kwargs["session_allergens"] = effective_allergens
                print("DEBUG AFTER MCP CALL:", kwargs)
                print(
                    "DEBUG EFFECTIVE ALLERGENS:",
                    effective_allergens,
                )

                return await _tool.ainvoke(kwargs)

            wrapped = StructuredTool.from_function(
                coroutine=wrapped_tool,
                name=tool.name,
                description=tool.description,
                args_schema=tool.args_schema,
            )

            genie_tools.append(wrapped)

        else:
            genie_tools.append(tool)

    print("DEBUG REGISTERED GENIE TOOLS:", [tool.name for tool in genie_tools])

    return client, genie_tools