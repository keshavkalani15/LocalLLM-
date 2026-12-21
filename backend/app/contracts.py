from pydantic import BaseModel, ConfigDict, Field
from typing import Literal

class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid')

class NewConversation(StrictModel):
    title: str = Field(default='New conversation', min_length=1, max_length=100)

class ChatRequest(StrictModel):
    model: str = Field(min_length=1, max_length=150)
    content: str = Field(min_length=1, max_length=6000)

class ToolUpdate(StrictModel):
    enabled: bool

class ModelDownloadRequest(StrictModel):
    model: str = Field(min_length=1, max_length=100)
    confirmed: Literal[True]

class ToolProposal(StrictModel):
    name: str = Field(min_length=1, max_length=100)
    arguments: dict

class ToolOutcome(StrictModel):
    ok: bool
    value: dict | None = None
    error: str | None = None

class ApprovalContract(StrictModel):
    """Future write approval boundary; no write tools are exposed in this slice."""
    run_id: str
    tool_name: str
    tool_version: str
    arguments_digest: str
    resource_ids: list[str]
    expires_at: str
