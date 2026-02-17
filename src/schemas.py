from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class RunMetadata(BaseModel):
    run_id: str
    started_at: datetime = Field(default_factory=datetime.now(timezone.utc))
    query_text: Optional[str] = None
    input_files: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    sources: List[str] = Field(default_factory=list)
    status: str = "started"
    error: Optional[str] = None
    params: Dict[str, str] = Field(default_factory=dict)
