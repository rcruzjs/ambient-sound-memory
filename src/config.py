from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "models"
DATA_DIR = BASE_DIR / "data"

MODEL_PATH = MODELS_DIR / "yamnet.tflite"
DB_PATH = DATA_DIR / "sound_memory.db"
YAMNET_URL = (
    "https://storage.googleapis.com/mediapipe-models/"
    "audio_classifier/yamnet/float32/1/yamnet.tflite"
)

SAMPLE_RATE = 16000
WINDOW_SAMPLES = 15600  # 0.975s a 16 kHz (janela nativa do YAMNet)
MAX_RESULTS = 4
SCORE_THRESHOLD = 0.25

MACRO_CATEGORY_MAP: dict[str, str] = {
    # Pássaros e Natureza
    "Bird": "Passaros_Natureza",
    "Bird vocalization, bird call, bird song": "Passaros_Natureza",
    "Chirp, tweet": "Passaros_Natureza",
    "Crow": "Passaros_Natureza",
    "Pigeon, dove": "Passaros_Natureza",
    "Wind": "Passaros_Natureza",
    "Rain": "Passaros_Natureza",
    "Thunder": "Passaros_Natureza",
    # Trânsito Pesado
    "Bus": "Transito_Pesado",
    "Truck": "Transito_Pesado",
    "Heavy engine (low frequency)": "Transito_Pesado",
    "Traffic noise, roadway noise": "Transito_Pesado",
    "Air brake": "Transito_Pesado",
    # Motos e Carros
    "Motorcycle": "Motos_Carros",
    "Car": "Motos_Carros",
    "Car passing by": "Motos_Carros",
    "Accelerating, revving, vroom": "Motos_Carros",
    "Engine": "Motos_Carros",
    "Motor vehicle (road)": "Motos_Carros",
    # Buzinas e Alertas
    "Vehicle horn, car horn, honking": "Buzinas_Alertas",
    "Car alarm": "Buzinas_Alertas",
    "Alarm": "Buzinas_Alertas",
    # Emergência
    "Siren": "Emergencia",
    "Ambulance (siren)": "Emergencia",
    "Police car (siren)": "Emergencia",
    "Fire engine, fire truck (siren)": "Emergencia",
    # Vozes Humanas
    "Speech": "Vozes_Humanas",
    "Conversation": "Vozes_Humanas",
    "Chatter": "Vozes_Humanas",
    "Laughter": "Vozes_Humanas",
    "Shout": "Vozes_Humanas",
    "Yell": "Vozes_Humanas",
    # Animais Domésticos
    "Dog": "Animais_Domesticos",
    "Bark": "Animais_Domesticos",
    "Cat": "Animais_Domesticos",
    "Meow": "Animais_Domesticos",
}


def map_macro_category(raw_category: str) -> str:
    return MACRO_CATEGORY_MAP.get(raw_category, "Outros")
