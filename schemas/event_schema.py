from pydantic.dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class EventData:
    id: int
    title: str
    description: str
    start_at : datetime
    end_at : Optional[datetime]