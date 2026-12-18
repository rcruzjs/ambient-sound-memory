import urllib.request
from typing import Any

import numpy as np
from mediapipe.tasks import python
from mediapipe.tasks.python import audio
from mediapipe.tasks.python.components import containers

from src.config import (
    MAX_RESULTS,
    MODEL_PATH,
    MODELS_DIR,
    SAMPLE_RATE,
    SCORE_THRESHOLD,
    YAMNET_URL,
    map_macro_category,
)


def ensure_model() -> None:
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    if not MODEL_PATH.exists():
        print("Baixando modelo yamnet.tflite...")
        urllib.request.urlretrieve(YAMNET_URL, MODEL_PATH)
        print("Download concluído.")


class AmbientSoundClassifier:
    def __init__(
        self,
        max_results: int = MAX_RESULTS,
        score_threshold: float = SCORE_THRESHOLD,
    ) -> None:
        ensure_model()
        base_options = python.BaseOptions(model_asset_path=str(MODEL_PATH))
        options = audio.AudioClassifierOptions(
            base_options=base_options,
            max_results=max_results,
            score_threshold=score_threshold,
            category_denylist=["Silence"],
        )
        self._classifier = audio.AudioClassifier.create_from_options(options)

    def classify_window(self, pcm_float32: np.ndarray) -> tuple[float, list[dict[str, Any]]]:
        wav = np.ascontiguousarray(pcm_float32, dtype=np.float32)

        rms = float(np.sqrt(np.mean(np.square(wav))))
        rms_db = round(float(20.0 * np.log10(rms + 1e-9)), 2)

        audio_clip = containers.AudioData.create_from_array(wav, SAMPLE_RATE)
        results = self._classifier.classify(audio_clip)

        detections: list[dict[str, Any]] = []
        if results and results[0].classifications:
            for cat in results[0].classifications[0].categories:
                detections.append(
                    {
                        "raw_category": cat.category_name,
                        "macro_category": map_macro_category(cat.category_name),
                        "score": round(float(cat.score), 3),
                        "rms_db": rms_db,
                    }
                )
        return rms_db, detections

    def close(self) -> None:
        self._classifier.close()
