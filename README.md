# Hackathon Time-Sync

Coordinate hackathon and college project teams in one place: team invites, availability overlap, live task board, and hackathon countdown.

> **Time Zone Note:** All availability dates and times are in **IST** (same-day slots only; `end_time > start_time`).

## Real-Time WebSocket Notes

- JWT in query param is a known trade-off for WebSocket in browsers; production la short-lived token use pannanum.
- Manual test: server restart → frontend auto reconnect (with exponential backoff `1s` to `30s`, showing `Reconnecting...` then `Live`).
