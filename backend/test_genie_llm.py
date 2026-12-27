from app.agent.llm import llm


response = llm.invoke(
    "You are Twiggy Genie. Introduce yourself in one sentence."
)

print("\nGenie response:")
print(response.content)
