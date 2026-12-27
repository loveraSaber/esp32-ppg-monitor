from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from backend.config import WEB_DIR
from backend.deepbeat import deepbeat_service
from backend.ppg import prepare_ppg
from backend.schemas import AnalysisRequest, AnalysisResponse

app = FastAPI(title="Local PPG Analysis", docs_url="/api/docs", redoc_url=None)

@app.exception_handler(RequestValidationError)
async def validation_error(_request: Request, _exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"error": "请求格式不正确：需要约 25 秒的连续 PPG 样本"})

@app.exception_handler(HTTPException)
async def http_error(_request: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})

@app.get("/", include_in_schema=False)
def index():
    return FileResponse(WEB_DIR / "index.html", headers={"Cache-Control": "no-store"})

@app.post("/api/analyze", response_model=AnalysisResponse)
def analyze(payload: AnalysisRequest):
    try:
        ppg, sampling_hz, ir_range = prepare_ppg(payload.samples)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return deepbeat_service.analyze(ppg, sampling_hz, ir_range)
