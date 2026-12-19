# FarmBridge AI Workspace

- Frontend: React 19 + Vite in `frontend/`
- Backend: FastAPI + SQLAlchemy in `backend/app/`
- Keep API routes under `/api/v1`
- Use SQLite by default and `DATABASE_URL` for PostgreSQL
- Keep AI models and integrations in isolated service modules
- Validate with `npm.cmd run build` and FastAPI startup checks
