from fastapi import FastAPI
from scalar_fastapi import get_scalar_api_reference
from app.api.routes import router

app = FastAPI(
    title="AI Log Analyzer",
    description="An agentic log analysis system powered by OpenAI. Upload a log file and get AI-powered insights across 6 automated steps.",
    version="1.0.0",
    docs_url=None,  # disable default swagger
)

app.include_router(router)


@app.get("/", include_in_schema=False)
def root():
    return {"message": "AI Log Analyzer API", "docs": "/docs"}


@app.get("/docs", include_in_schema=False)
def scalar_docs():
    return get_scalar_api_reference(
        openapi_url="/openapi.json",
        title="AI Log Analyzer",
    )
