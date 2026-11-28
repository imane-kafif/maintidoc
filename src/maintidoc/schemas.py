from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator

Status = Literal["answered", "needs_clarification", "abstain", "denied", "ticket_pending"]

class Citation(BaseModel):
    document_id: str
    page: int
    element_id: str

class LLMOut(BaseModel):
    """Ce que le modèle a le droit de produire."""
    status: Literal["answered", "needs_clarification", "abstain"]
    answer: str = ""
    sources: list[str] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    clarification_question: Optional[str] = None

    @field_validator("sources", "uncertainties", mode="before")
    @classmethod
    def _to_str_list(cls, v):
        if v is None:
            return []
        if not isinstance(v, list):
            v = [v]
        return [str(x) for x in v]

class AgentAnswer(BaseModel):
    """Réponse finale (format de la page 6 du cahier des charges)."""
    status: Status
    answer: str
    citations: list[Citation] = Field(default_factory=list)
    uncertainties: list[str] = Field(default_factory=list)
    clarification_question: Optional[str] = None
    proposed_action: Optional[dict] = None
