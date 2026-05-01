from pydantic import BaseModel, Field
from typing import Dict, Any, List, Optional

class CypherQueryRequest(BaseModel):
    query: str = Field(..., description="Исходный Cypher-запрос от пользователя")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="Параметры запроса")
    dry_run: bool = Field(default=False, description="Если true, возвращает только переписанный запрос")
    explain: bool = Field(default=False, description="Если true, возвращает объяснение решения доступа")
    audit: bool = Field(default=True, description="Если true, записывает решение доступа в audit log")

class CypherQueryResponse(BaseModel):
    original_query: str
    rewritten_query: str
    user_id: str
    status: str = "success"
    action: str = "READ"
    target_labels: List[str] = Field(default_factory=list)
    dry_run: bool = False
    decision: str = "deny"
    applied_policies: List[Dict[str, Any]] = Field(default_factory=list)
    explanation: Dict[str, Any] = Field(default_factory=dict)
    records: List[Dict[str, Any]] = Field(default_factory=list)
    result_count: int = 0
    counters: Dict[str, int] = Field(default_factory=dict)
    transformation_time_ms: float = 0.0
    execution_time_ms: Optional[float] = None
