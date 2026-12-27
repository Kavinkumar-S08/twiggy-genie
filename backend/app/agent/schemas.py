from pydantic import BaseModel, Field


class GenieChatRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=5000,
        description="User message sent to Twiggy Genie",
    )

    session_id: str = Field(
        min_length=1,
        max_length=100,
        description="Unique conversation session identifier",
    )


class GenieChatResponse(BaseModel):
    session_id: str
    response: str


class GenieToolTrace(BaseModel):
    tool_name: str
    tool_input: dict = Field(default_factory=dict)
    tool_output: str | dict | list | None = None
    status: str = "completed"
