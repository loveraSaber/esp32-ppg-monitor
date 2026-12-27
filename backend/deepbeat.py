import os
import numpy as np
from backend.config import MODEL_PATH
from backend.schemas import AnalysisResponse

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")

class DeepBeatService:
    def __init__(self):
        self._model = None

    def _load_model(self):
        if self._model is None:
            from tensorflow import keras
            self._model = keras.models.load_model(MODEL_PATH, compile=False)
        return self._model

    def analyze(self, ppg: np.ndarray, sampling_hz: float, ir_range: int) -> AnalysisResponse:
        quality, rhythm = self._load_model()(ppg, training=False)
        quality_scores = quality.numpy()[0].tolist()
        rhythm_scores = rhythm.numpy()[0].tolist()
        quality_class = int(np.argmax(quality_scores))
        result = "无法判断" if quality_class != 2 else (
            "疑似房颤" if rhythm_scores[1] >= rhythm_scores[0] else "未提示房颤"
        )
        return AnalysisResponse(
            result=result,
            quality_class=quality_class,
            quality_label=["较差", "一般", "良好"][quality_class],
            quality_scores=[round(float(score), 3) for score in quality_scores],
            sampling_hz=sampling_hz,
            ir_range=ir_range,
            af_model_score=round(float(rhythm_scores[1]), 3) if quality_class == 2 else None,
        )

deepbeat_service = DeepBeatService()
