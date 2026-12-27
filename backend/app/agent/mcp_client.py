from langchain_mcp_adapters.client import MultiServerMCPClient

from app.agent.config import MCP_SERVER_URL


def create_mcp_client(access_token: str):
    if not access_token:
        raise ValueError("Authentication token is required.")

    client = MultiServerMCPClient(
        {
            "twiggy": {
                "transport": "streamable_http",
                "url": MCP_SERVER_URL,
                "headers": {
                    "Authorization": f"Bearer {access_token}"
                },
            }
        }
    )

    return client


async def get_mcp_tools(access_token: str):
    client = create_mcp_client(access_token)

    tools = await client.get_tools()

    return client, tools
