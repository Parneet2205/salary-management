from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.analytics import Dimension
from app.schemas.employee import EmployeeFilters

Measure = Literal["median", "average", "minimum", "maximum", "total", "headcount"]


class QueryPlan(BaseModel):
    """What a question asks for. Rules or an LLM fill this in; only SQL turns it into numbers."""

    model_config = ConfigDict(extra="forbid")

    intent: Literal["figures", "earners", "bands"] = Field(
        description="figures: pay statistics or headcount. earners: a ranked list of people. "
        "bands: how many people fall into each salary band."
    )
    measure: Measure | None = Field(None, description="The statistic asked for, if one is named")
    group_by: Dimension | None = Field(None, description="Only for figures: what to compare")
    order: Literal["highest", "lowest"] = "highest"
    limit: int | None = Field(None, ge=1, le=50, description="Only when a number is asked for")
    filters: EmployeeFilters = EmployeeFilters()

    @model_validator(mode="after")
    def only_figures_can_be_grouped(self) -> Self:
        if self.group_by and self.intent != "figures":
            raise ValueError("Only figures can be compared by group")
        return self


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=300)


class AnswerTable(BaseModel):
    columns: list[str]
    rows: list[list[str]]


class AskResponse(BaseModel):
    understood: bool
    answer: str
    read_as: str | None = None
    read_by: Literal["rules", "llm"] | None = None
    table: AnswerTable | None = None
