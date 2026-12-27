import os

from dotenv import load_dotenv

load_dotenv()


GROQ_API_KEY = os.getenv("GROQ_API_KEY")

CHECKPOINT_DATABASE_URL = os.getenv("CHECKPOINT_DATABASE_URL")

GENIE_MODEL = os.getenv(
    "GENIE_MODEL",
    "openai/gpt-oss-120b",
)

MCP_SERVER_URL = os.getenv(
    "MCP_SERVER_URL",
    "http://127.0.0.1:8001/mcp",
)

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY is missing from environment variables.")

if not CHECKPOINT_DATABASE_URL:
    raise ValueError("CHECKPOINT_DATABASE_URL is missing")