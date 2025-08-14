from pydantic.dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class NoteData:
    id: int
    title: str
    content: str
    created_at : datetime
    updated_at : Optional[datetime]
