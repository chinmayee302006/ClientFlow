from typing import Literal
from pydantic import BaseModel

CreatedBy = Literal["user", "claude_mcp"]
CreationSource = Literal["manual", "mcp"]


class DeleteResponse(BaseModel):
    """Standard confirmation payload for deleted resources."""

    deleted: bool = True
    id: str
    message: str
