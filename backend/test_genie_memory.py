import asyncio
import selectors

from app.agent.memory import create_checkpointer


async def main():
    pool, checkpointer = await create_checkpointer()

    try:
        config = {
            "configurable": {
                "thread_id": "user_8_session_memory-clean-test-001"
            }
        }

        checkpoint = await checkpointer.aget_tuple(config)

        if checkpoint is None:
            print("No checkpoint found.")
            return

        messages = checkpoint.checkpoint["channel_values"].get(
            "messages", []
        )

        print("\n--- STORED GENIE CONVERSATION ---")

        for message in messages:
            print(f"\n{message.type}:")
            print(message.content)

        print("\n--- END OF CONVERSATION ---")

    finally:
        await pool.close()


if __name__ == "__main__":
    asyncio.run(
        main(),
        loop_factory=lambda: asyncio.SelectorEventLoop(
            selectors.SelectSelector()
        )
    )
