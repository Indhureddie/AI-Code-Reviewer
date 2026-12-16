from fastapi import APIRouter
from pydantic import BaseModel

from app.analyzer.code_analyzer import analyze_code


router = APIRouter()


class CodeRequest(BaseModel):
    code: str


@router.post("/review")
def review_code(request: CodeRequest):

    result = analyze_code(request.code)

    return {
        "issues": result,
        "total_issues": len(result)
    }