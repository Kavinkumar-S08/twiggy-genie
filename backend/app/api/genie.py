import json

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.responses import StreamingResponse

from app.models import User
from app.api.dependencies import get_current_user, security

from app.agent.schemas import GenieChatRequest, GenieChatResponse
from app.agent.orchestrator import run_genie_agent, stream_genie_agent

router = APIRouter(
    prefix="/api/genie",
    tags=["Genie AI"],
)

logger = logging.getLogger(__name__)

@router.post("/chat", response_model=GenieChatResponse)
async def genie_chat(
    chat_data: GenieChatRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    try:
        checkpointer = request.app.state.checkpointer

        response = await run_genie_agent(
            access_token=credentials.credentials,
            user_message=chat_data.message,
            session_id=chat_data.session_id,
            user_id=current_user.id,
            checkpointer=checkpointer,
            profile_allergens=(
                current_user.profile.allergens
                if current_user.profile
                else []
            ),
        )

        messages = response.get("messages", [])

        if not messages:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Genie returned an empty response",
            )

        content = messages[-1].content

        if isinstance(content, list):
            content = "\n".join(
                block["text"]
                for block in content
                if isinstance(block, dict)
                and block.get("type") == "text"
            )

        if not isinstance(content, str) or not content.strip():
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Genie returned an invalid response",
            )

        return GenieChatResponse(
            session_id=chat_data.session_id,
            response=content,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        )

    except HTTPException:
        raise

    except Exception:

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Genie encountered an error. Please try again.",
        )



@router.post("/chat/stream")
async def genie_chat_stream(
    chat_data: GenieChatRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    if not chat_data.message.strip():
        raise HTTPException(
            status_code=400,
            detail="Message cannot be empty.",
        )

    if not chat_data.session_id.strip():
        raise HTTPException(
            status_code=400,
            detail="Session ID cannot be empty.",
        )

    checkpointer = request.app.state.checkpointer

    async def generate():
        try:
            async for text in stream_genie_agent(
                access_token=credentials.credentials,
                user_message=chat_data.message,
                session_id=chat_data.session_id,
                user_id=current_user.id,
                checkpointer=checkpointer,
                profile_allergens=(
                    current_user.profile.allergens
                    if current_user.profile
                    else []
                ),
            ):
                yield (
                    f"event: token\n"
                    f"data: {json.dumps({'text': text})}\n\n"
                )

            yield (
                f"event: done\n"
                f"data: {json.dumps({'session_id': chat_data.session_id})}\n\n"
            )

        except ValueError as error:
            yield (
                f"event: error\n"
                f"data: {json.dumps({'message': str(error)})}\n\n"
            )

        except Exception:
            logger.exception(
                "Genie streaming failed | user_id=%s | session_id=%s",
                current_user.id,
                chat_data.session_id,
            )
            yield (
                f"event: error\n"
                f"data: {json.dumps({'message': 'Genie encountered an error. Please try again.'})}\n\n"
            )

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
