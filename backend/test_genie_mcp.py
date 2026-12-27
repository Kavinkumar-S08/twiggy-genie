import asyncio

from app.agent.mcp_client import get_mcp_tools


async def main():
    access_token = input("Enter your Twiggy JWT: ").strip()

    client, tools = await get_mcp_tools(access_token)

    print("\nConnected to Twiggy MCP Server!")

    print("\nAvailable Genie tools:")

    for tool in tools:
        print(f"- {tool.name}")

    print(f"\nTotal tools discovered: {len(tools)}")


if __name__ == "__main__":
    asyncio.run(main())
