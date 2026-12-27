from langchain_groq import ChatGroq

from app.agent.config import GROQ_API_KEY, GENIE_MODEL


llm = ChatGroq(
    model = GENIE_MODEL,
    api_key = GROQ_API_KEY,
    temperature = 0,
    max_retries = 2,
    timeout = 30,
)
