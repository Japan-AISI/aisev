import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.routers import datasets, evaluations, qualitative_datasets, quantitative_datasets, ai_models, debug, migrate_sample_data, evaluation_results, scoring_dataset, custom_LLM_API

app = FastAPI()

# Configure CORS
# Only the bundled frontend is allowed by default. Override with a comma-separated
# list in CORS_ALLOW_ORIGINS if the frontend is served from a different origin.
CORS_ALLOW_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "CORS_ALLOW_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ALLOW_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(debug)
app.include_router(datasets)
app.include_router(evaluations)
app.include_router(qualitative_datasets)
app.include_router(quantitative_datasets)
app.include_router(ai_models)
app.include_router(migrate_sample_data)
app.include_router(evaluation_results.router)
app.include_router(scoring_dataset)
app.include_router(custom_LLM_API.router)
