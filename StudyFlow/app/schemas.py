from pydantic import BaseModel, ConfigDict, Field
from typing import Literal
class TaskCreate(BaseModel):
 title: str = Field(min_length=1, max_length=120)
 description: str = Field(default="", max_length=1000)
 priority: Literal["low", "medium", "high"] = "medium"
class TaskUpdate(BaseModel):
 title: str = Field(min_length=1, max_length=120)
 description: str = Field(default="", max_length=1000)
 priority: Literal["low", "medium", "high"]
 completed: bool
class TaskRead(BaseModel):
 model_config = ConfigDict(from_attributes=True)
 id: int
 title: str
 description: str
 priority: str
 completed: bool