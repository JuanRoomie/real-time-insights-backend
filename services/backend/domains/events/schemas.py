from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field

class BBox(BaseModel):
    l: float; t: float; w: float; h: float

class BaseVisionEvent(BaseModel):
    # quién/cuándo/dónde
    ts: str = Field(default_factory=lambda: datetime.utcnow().isoformat() + "Z")
    station: Optional[str] = None
    station_id: Optional[int] = None
    source_id: Optional[int] = None
    pipeline_id: Optional[str] = None

    # semántica
    type: Optional[str] = None       # THEFT | DETECTION | CROSSING | PRESENCE | PURCHASE ...
    subject: Optional[str] = None    # product | person | ...
    rule: Optional[str] = None       # compat

    # objeto
    frame: Optional[int] = None
    track_id: Optional[int] = None
    class_id: Optional[int] = None
    label: Optional[str] = None
    sku: Optional[str] = None

    # vínculos
    session_id: Optional[str] = None
    reid: Optional[str] = None

    # analytics
    confidence: Optional[float] = Field(default=None, alias="conf")
    roi: Optional[str] = None
    line: Optional[str] = None
    bbox: Optional[BBox] = None

    # extra
    extra: Optional[Dict[str, Any]] = None


# Compatibilidad con pipelines que ya envían "THEFT"
class TheftEvent(BaseVisionEvent):
    type: Optional[str] = "THEFT"
    subject: Optional[str] = "product"
    rule: Optional[str] = "THEFT"
