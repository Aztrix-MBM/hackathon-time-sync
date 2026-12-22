# BUILD GUIDE

Phase order maatha koodaadhu. Ovvoru phase ku "Done when" condition pass aanaa thaan next phase.

## Phase 0: Docs (Day 1)
Done when: PRD.md, RULES.md, BUILD_GUIDE.md ready, git init panni first commit pannadhu.

## Phase 1: Foundation (Week 1)
Tasks:
- Backend: FastAPI setup, SQLite connect, users + teams tables
- Backend: signup, login (JWT), create team, get team, invite code
- Frontend: React + Vite setup, Login page, Signup page, Create team page
- Frontend: API calls `src/api/api.js` la

Done when:
- Signup panni login aagalaam
- Login aana team create pannalaam
- Invite code copy panna mudiyum

## Phase 2: Availability (Week 2)
Tasks:
- availability table + CRUD API
- Overlap calculation logic (backend la)
- Availability grid UI (date + time slots)
- Overlap view UI (ellarum free aana slots highlight)

Done when:
- 2 users free slots mark pannaa, overlap screen la correct ah theriyum

## Phase 3: Real-time Sync (Week 3) [MOST IMPORTANT]
Tasks:
- WebSocket endpoint: `/ws/team/{team_id}`
- Availability update aana, team la irukka ellaa connected clients ku broadcast
- Task change aana, same broadcast
- Frontend: `useWebSocket` hook
- Reconnect logic: connection drop aana auto retry (exponential backoff)

Done when:
- Oru window la change pannaa, innoru window la 1 second ku ulla update aagum
- Server restart panna, frontend auto-reconnect aagum

## Phase 4: Task Board + Countdown (Week 4)
Tasks:
- tasks table + CRUD API
- Kanban board: Todo / Doing / Done columns
- Task move aana real-time broadcast
- Countdown timer: hackathon_end_time ku remaining time show

Done when:
- Task move pannaa ellaa windows la udane update aagum
- Countdown correct ah odum

## Phase 5: Deploy + Docs (Week 5)
Tasks:
- Backend deploy (Render / Railway)
- Frontend deploy
- README.md: problem, features, architecture diagram, setup steps
- 2-minute demo video record

Done when:
- Public link work aagum
- README la architecture diagram irukku
- Demo video ready

## Test Checklist (every phase end la run pannunga)
- [ ] Signup / login work aagudhu
- [ ] Wrong password la proper error varudhu
- [ ] Team create + invite code work aagudhu
- [ ] Availability add / edit / delete work aagudhu
- [ ] Overlap correct ah varudhu
- [ ] 2 windows la real-time update theriyudhu
- [ ] Server restart la reconnect aagudhu
- [ ] Task move la ellaa windows la update aagudhu
- [ ] Countdown correct ah odudhu
- [ ] Mobile screen la layout break aagaadhu
