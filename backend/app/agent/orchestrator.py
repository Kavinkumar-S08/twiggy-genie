import re

from typing import AsyncIterator

from langchain.agents import create_agent

from app.agent.llm import llm
from app.agent.prompts import GENIE_SYSTEM_PROMPT
from app.agent.tools import load_genie_tools



ALLERGENS = [
    "tree nuts",
    "groundnuts",
    "groundnut",
    "peanuts",
    "peanut",
    "shellfish",
    "sulfites",
    "gluten",
    "wheat",
    "milk",
    "dairy",
    "eggs",
    "egg",
    "soy",
    "soya",
    "fish",
    "shrimp",
    "prawns",
    "crab",
    "lobster",
    "sesame",
    "mustard",
    "celery",
    "lupin",
    "corn",
]


ALLERGY_PHRASE = re.compile(
    r"(?P<negative>not\s+|no longer\s+)?"
    r"(?:allergic to|allergy to|have an allergy to)\s+"
    r"(?P<allergens>[^.!?\n]*)",
    re.IGNORECASE,
)

REVERSE_ALLERGY_PHRASE = re.compile(
    r"(?P<negative>not\s+|no longer\s+)?"
    r"(?:have|has)\s+"
    r"(?P<allergen>[a-zA-Z ]+?)\s+allerg(?:y|ies)",
    re.IGNORECASE,
)


def get_message_content(message) -> str:
    if isinstance(message, dict):
        content = message.get("content", "")
        role = message.get("role", "")

        if role not in {"user", "human"}:
            return ""

    else:
        if getattr(message, "type", "") != "human":
            return ""

        content = message.content

    if isinstance(content, str):
        return content.lower()

    if isinstance(content, list):
        return " ".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict)
        ).lower()

    return ""


def find_allergens(text: str) -> set[str]:
    found = set()

    for allergen in ALLERGENS:
        pattern = (
            r"(?<![a-zA-Z])"
            + re.escape(allergen)
            + r"(?![a-zA-Z])"
        )

        if re.search(pattern, text):
            found.add(allergen)

    return found


def extract_session_allergens(messages) -> list[str]:
    allergens = set()

    for message in messages:
        text = get_message_content(message)

        if not text:
            continue

        for match in ALLERGY_PHRASE.finditer(text):
            detected = find_allergens(
                match.group("allergens")
            )

            if match.group("negative"):
                allergens.difference_update(detected)
            else:
                allergens.update(detected)

        for match in REVERSE_ALLERGY_PHRASE.finditer(text):
            detected = find_allergens(
                match.group("allergen")
            )

            if match.group("negative"):
                allergens.difference_update(detected)
            else:
                allergens.update(detected)

    return sorted(allergens)


async def create_genie_agent(
    access_token: str,
    checkpointer,
    session_context: dict,
):
    client, tools = await load_genie_tools(
        access_token,
        session_context,
    )

    agent = create_agent(
        model=llm,
        tools=tools,
        system_prompt=GENIE_SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )

    return client, agent



async def run_genie_agent(
    access_token: str,
    user_message: str,
    session_id: str,
    user_id: int,
    checkpointer,
    profile_allergens: list[str] | None = None,
):
    if not user_message.strip():
        raise ValueError("Message cannot be empty.")

    if not session_id.strip():
        raise ValueError("Session ID cannot be empty.")

    session_context = {
        "profile_allergens": profile_allergens or [],
        "allergens": [],
    }

    client, agent = await create_genie_agent(
        access_token,
        checkpointer,
        session_context,
    )

    config = {
        "configurable": {
            "thread_id": f"user_{user_id}_session_{session_id}"
        }
    }

    previous_state = await agent.aget_state(config)

    previous_messages = (
        previous_state.values.get("messages", [])
        if previous_state and previous_state.values
        else []
    )

    session_messages = previous_messages + [
        {"role": "user", "content": user_message}
    ]

    session_allergens = extract_session_allergens(
        session_messages
    )

    session_context["allergens"] = session_allergens

    response = await agent.ainvoke(
        {
            "messages": [
                {"role": "user", "content": user_message}
            ]
        },
        config=config,
    )

    return {
        **response,
        "session_allergens": session_allergens,
    }



def extract_stream_text(chunk) -> str:
    """Extract user-visible text from an LLM message chunk."""

    content = getattr(chunk, "content", "")

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        return "".join(
            block.get("text", "")
            for block in content
            if isinstance(block, dict)
            and block.get("type") == "text"
        )

    return ""



async def stream_genie_agent(
    access_token: str,
    user_message: str,
    session_id: str,
    user_id: int,
    checkpointer,
    profile_allergens: list[str] | None = None,
) -> AsyncIterator[str]:

    if not user_message.strip():
        raise ValueError("Message cannot be empty.")

    if not session_id.strip():
        raise ValueError("Session ID cannot be empty.")

    session_context = {
        "profile_allergens": profile_allergens or [],
        "allergens": [],
    }

    client, agent = await create_genie_agent(
        access_token,
        checkpointer,
        session_context,
    )

    config = {
        "configurable": {
            "thread_id": f"user_{user_id}_session_{session_id}"
        }
    }

    previous_state = await agent.aget_state(config)

    previous_messages = (
        previous_state.values.get("messages", [])
        if previous_state and previous_state.values
        else []
    )

    session_messages = previous_messages + [
        {"role": "user", "content": user_message}
    ]

    session_context["allergens"] = extract_session_allergens(
        session_messages
    )

    async for event in agent.astream_events(
        {
            "messages": [
                {"role": "user", "content": user_message}
            ]
        },
        config=config,
        version="v2",
    ):
        if event["event"] != "on_chat_model_stream":
            continue

        metadata = event.get("metadata", {})

        if metadata.get("langgraph_node") != "model":
            continue

        chunk = event["data"]["chunk"]

        # Skip chunks containing tool calls.
        if getattr(chunk, "tool_call_chunks", None):
            continue

        # Skip chunks containing complete tool calls.
        if getattr(chunk, "tool_calls", None):
            continue

        text = extract_stream_text(chunk)

        if text:
            yield text
