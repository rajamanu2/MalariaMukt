from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "NCVBDC National Malaria Elimination Platform"
    environment: str = "development"
    database_url: str = "sqlite:///./malaria_ncvbdc.db"
    gemini_api_key: str = ""
    public_base_url: str = "http://189.31.80.224"
    abdm_base_url: str = "https://dev.abdm.gov.in"
    abdm_client_id: str = ""
    abdm_client_secret: str = ""
    abdm_hip_id: str = "IN-AP-ASR-HIP-001"
    abdm_hiu_id: str = "IN-AP-ASR-HIU-001"
    ihip_api_url: str = ""
    ihip_api_token: str = ""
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
