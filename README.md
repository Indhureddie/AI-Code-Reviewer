# AI-Assisted Code Review Platform

A developer productivity platform that automates the first stage of software code review using **static code analysis (Python AST)**, **AI-powered explanations**, and **GitHub integration**.

## Status

Phase 1-5 completed:
- Python AST static analysis
- PostgreSQL review history storage
- React code review dashboard
- Google Gemini AI-powered issue explanations
- Cached AI explanations using PostgreSQL
- Automated backend tests with mocked AI responses
- GitHub repository connection
- Pull request analysis
- Changed Python file detection
- Automated code review generation
- AI explanations inside PR reviews

Next: Phase 6 - Docker deployment and production improvements

## Architecture

- **Frontend:** React (JavaScript, HTML/CSS)
- **Backend:** Python, FastAPI, Pydantic, SQLAlchemy
- **Static Analysis:** Python AST
- **Database:** PostgreSQL
- **AI Engine**: Google Gemini integration for code issue explanations, fix suggestions, and cached responses
- **Deployment:** Docker

## Project Structure

```text
AI-Code-Reviewer/
├── backend/       # FastAPI server, AST analyzer, AI engine, database models
├── frontend/      # React dashboard (Phase 3)
├── docs/          # Architecture notes and screenshots
├── .env.example   # Environment variable template
├── .gitignore     # Files excluded from Git
└── README.md      # Project documentation
```

## Roadmap

Phase 1: FastAPI backend & Python AST static code analyzer ✅  
Phase 2: PostgreSQL database & review history storage ✅  
Phase 3: React code review dashboard ✅  
Phase 4: Gemini AI explanations & improvement suggestions ✅  
Phase 5: GitHub repository & pull request integration ✅  
Phase 6: Dockerization & cloud deployment 🚧

## Completed Features

- GitHub repository connection
- Pull request analysis
- Changed Python file detection
- Automated code review generation
- AI explanations inside PR reviews