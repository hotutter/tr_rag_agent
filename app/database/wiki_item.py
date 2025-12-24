from typing import Optional
from pydantic import BaseModel


class WikiItem(BaseModel):
    id: str
    name: Optional[str] = None
    description: str
    source: int
    score: float = 0.0

    def __hash__(self):
        return hash(self.id)

    def __eq__(self, other):
        if isinstance(other, WikiItem):
            return self.id == other.id
        return False


class FAQ(BaseModel):
    id: str
    query: str
    answer: str
    source: str
    score: float = 0.0
