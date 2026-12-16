from fastapi import APIRouter
from pydantic import BaseModel

from app.analyzer.code_analyzer import analyze_code


router = APIRouter()


class CodeRequest(BaseModel):
    code: str


@router.post("/review")
def review_code(request: CodeRequest):

    result = analyze_code(request.code)

    total_issues = len(result)

    # Calculate quality score
    score = 100 - (total_issues * 10)

    if score < 0:
        score = 0


    return {
        "quality_score": score,
        "issues": result,
        "total_issues": total_issues
    }