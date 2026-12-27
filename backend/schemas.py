from pydantic import BaseModel, Field

class PpgSample(BaseModel):
    uptime_ms: float
    ir: float
    sample_id: int | None = None
    software_overrun_total: int | None = None

class AnalysisRequest(BaseModel):
    samples: list[PpgSample] = Field(min_length=600, max_length=1000)

class AnalysisResponse(BaseModel):
    result: str
    quality_class: int
    quality_label: str
    quality_scores: list[float]
    sampling_hz: float
    ir_range: int
    af_model_score: float | None
