import asyncio

from app.agent.orchestrator import run_genie_agent


async def main():
    access_token = input("Enter your Twiggy JWT: ").strip()

    message = input("\nYou: ").strip()

    response = await run_genie_agent(
        access_token=access_token,
        user_message=message,
    )

    print("\nTwiggy Genie:")

    for item in response["messages"]:
        if item.type == "ai":
            if item.content:
                print("\nAI:", item.content)

            if item.tool_calls:
                for tool_call in item.tool_calls:
                    print("\nTool called:", tool_call["name"])
                    print("Arguments:", tool_call["args"])

        elif item.type == "tool":
            print("\nTool result:", item.name)
            print(item.content)


if __name__ == "__main__":
    asyncio.run(main())