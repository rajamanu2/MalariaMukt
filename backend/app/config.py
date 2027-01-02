from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "NCVBDC National Malaria Elimination Platform"
    environment: str = "development"
    database_url: str = "sqlite:///./malaria_ncvbdc.db"
    gemini_api_key: str = ""
    gemini_api_keys: str = ""
    use_vertex_ai: str = ""
    gemini_live_model: str = "gemini-2.5-flash-native-audio-latest"
    gemini_voice_model: str = "gemini-3.5-flash-lite"
    gemini_voice_name: str = "Aoede"
    gemini_max_concurrency: int = 50
    gemini_rate_limit_rpm: int = 60
    bhashini_user_id: str = ""
    bhashini_ulca_api_key: str = ""
    bhashini_inference_api_key: str = ""
    bhashini_pipeline_id: str = "64392f96daac500b55c543cd"
    public_base_url: str = "http://189.31.80.224"
    abdm_base_url: str = "https://dev.abdm.gov.in"
    abdm_client_id: str = ""
    abdm_client_secret: str = ""
    abdm_hip_id: str = "IN-AP-ASR-HIP-001"
    abdm_hiu_id: str = "IN-AP-ASR-HIU-001"
    ihip_api_url: str = ""
    ihip_api_token: str = ""
    auth_token_secret: str = "ncvbdc-asr-malaria-mukt-2026-hmac-secret"
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ]
    # North-Eastern states where AS-SP is replaced by ACT-AL per ICMR/NCVBDC
    ne_states: tuple[str, ...] = (
        "Arunachal Pradesh",
        "Assam",
        "Manipur",
        "Meghalaya",
        "Mizoram",
        "Nagaland",
        "Sikkim",
        "Tripura",
    )

    class Config:
        env_file = ".env"


settings = Settings()
