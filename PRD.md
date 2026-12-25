# Hackathon Time-Sync: PRD

## Problem
Hackathon / college project team la members oda free time, task status, deadline ellam oru place la illa.
Coordinate panna WhatsApp group la 20-30 messages, 20-30 minutes waste aagudhu.
Deadline nerukkam varumpodhu "indha task yaar panradhu?" nu confusion varum.

## Target User
- Hackathon team (2-5 members)
- College project group
- MVP demo user: solo developer (2 browser windows vechu test pannalam)

## Goal
Team coordination time 20-30 min -> 5 min.

## MVP Features (Must Have)
1. Signup / Login (JWT auth)
2. Team create + invite link (Week 1 la simple version: invite code copy-paste)
3. Availability grid: user oda free slots mark pannalam
4. Overlap view: ellarum free aana time highlight aagum
5. Live task board: Todo / Doing / Done, real-time sync (WebSocket)
6. Countdown timer: hackathon end time varaikkum

## Not In Scope (idhai thottu maata koodaadhu)
- Chat / messaging
- Video call
- Mobile app (web only)
- AI features (core real-time mudinja piragu thaan)
- Payments
- Email notifications (MVP scope-la illa; Creator-only push alerts via ntfy (v2) add aagirukku)

## Success Metrics
- Real-time: oru window la change pannaa, innoru window la 1 second ku mela aagaadhu
- Connection drop aana, frontend auto-reconnect aagum
- Self-test: before/after coordination time note pannanum

## Stack
- Frontend: React + Vite
- Backend: FastAPI (Python)
- Real-time: WebSocket
- Database: SQLite (dev), PostgreSQL (deploy)
- Auth: JWT
- Deploy: Render / Railway (free tier)

## Data Model (5 tables)
- users: id, name, email, password_hash
- teams: id, name, hackathon_end_time, invite_code
- team_members: team_id, user_id
- availability: id, user_id, team_id, date, start_time, end_time
- tasks: id, team_id, title, status, assigned_to
