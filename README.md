# Hackathon Time-Sync

Coordinate hackathon and college project teams in one place: team invites, availability overlap, live task board, and hackathon countdown.

> **Time Zone Note:** All times are IST (both availability slots — same-day only, `end_time > start_time` — and `hackathon_end_time` countdown).

## Real-Time WebSocket Notes

- JWT in query param is a known trade-off for WebSocket in browsers; production la short-lived token use pannanum.
- Manual test: server restart → frontend auto reconnect (with exponential backoff `1s` to `30s`, showing `Reconnecting...` then `Live`).
