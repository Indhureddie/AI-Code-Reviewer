from fastapi import FastAPI

from app.routes.review import router


app = FastAPI(
    title="AI Code Reviewer API",
    description="AI-powered code review platform backend",
    version="1.0.0"
)


app.include_router(router)


@app.get("/")
def home():
    return {
        "message": "AI Code Reviewer API is running"
    }