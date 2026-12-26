from typing import Literal
from pydantic import BaseModel, Field, model_validator

SLOTS = ("09:00–11:00", "11:00–13:00", "14:00–16:00", "16:00–18:00")
MENU = "Press 1 to confirm tomorrow’s visit, 2 to cancel, 3 to reschedule."
QUESTION = "Please tell me the appliance problem, a nearby address landmark, and your preferred two-hour time slot."

class CallInput(BaseModel):
    visit_id: str = Field(min_length=1, max_length=32)
    answered: bool = True
    keypress: str | None = Field(default=None, max_length=8)
    reply: str = Field(default="", max_length=2000)
    request_id: str | None = Field(default=None, min_length=1, max_length=80)

class Details(BaseModel):
    appliance_problem: str | None = Field(default=None, max_length=400)
    address_landmark: str | None = Field(default=None, max_length=300)
    preferred_slot: Literal["09:00–11:00", "11:00–13:00", "14:00–16:00", "16:00–18:00"] | None = None
    intent: Literal["confirm", "reschedule", "cancel", "unavailable", "unclear"] = "unclear"
    urgent: bool = False
    do_not_call: bool = False
    question: str | None = Field(default=None, max_length=400)
    language: Literal["en", "hi"] = "en"

class Decision(BaseModel):
    outcome: Literal["confirmed", "rescheduled", "cancelled", "retry", "human_handoff", "no_answer", "do_not_call", "suppressed"]
    reason: str
    human_required: bool = False
    message: str
    technician_id: str | None = None
    slot: str | None = None

class BatchInput(BaseModel):
    calls: list[CallInput] = Field(min_length=1, max_length=20)
    fill_waiting: bool = True
    @model_validator(mode="after")
    def distinct(self):
        if len({c.visit_id for c in self.calls}) != len(self.calls):
            raise ValueError("A batch must contain at most one call per visit")
        return self
