# RULES

Ellaa AI prompt-um idha follow pannanum. Prompt la "RULES.md, BUILD_GUIDE.md follow pannu" nu sollunga.

## General
- Stack maatha koodaadhu (React + Vite, FastAPI, SQLite, WebSocket)
- Scope creep kudaadhu: PRD.md la "Not In Scope" la irukka onnum add panna koodaadhu
- Phase finish aagaama next phase ku pogaadhu
- Oru prompt = oru feature
- Code generate aana, adha purinjha mattum accept pannunga

## Backend (FastAPI)
- Folder structure:
  - `app/main.py` : app entry
  - `app/routes/` : API routes (auth, teams, availability, tasks)
  - `app/models/` : SQLAlchemy models
  - `app/schemas/` : Pydantic schemas
  - `app/ws/` : WebSocket manager
- Passwords: bcrypt hash mattum store pannunga, plain text kudaadhu
- Every protected route ku JWT check
- Errors: clear message return pannunga (e.g. "Team not found")

## Frontend (React + Vite)
- Folder structure:
  - `src/components/` : reusable UI
  - `src/pages/` : Login, Signup, Dashboard, TeamView
  - `src/api/` : all API calls ONE file la (api.js)
  - `src/hooks/` : useWebSocket hook
- API URL ellam env variable la (`.env`), hardcode pannaadhu
- Loading and error state ellaa screen layum irukkanum

## Naming
- Python: snake_case
- JavaScript / React: camelCase, components PascalCase
- Database tables: plural (users, teams)

## Comments
- Code comments English la
- Complex logic (overlap calculation, WebSocket broadcast) ku comment kandippa

## Git
- Ovvoru working feature ku oru commit
- Commit message format: `feat: ...`, `fix: ...`, `docs: ...`
- Broken code ah commit pannaadhu

## Testing
- Backend: FastAPI `/docs` page la endpoint test pannunga
- Real-time: 2 browser windows vechu test pannunga
- Every phase la oru mini checklist run pannunga
