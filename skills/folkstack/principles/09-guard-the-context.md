# 09: Guard The Context

**Trigger:** Reading large trees, finishing a room, or hitting context bloat.

- Follow the 3-Tier Lazy-Loading Router: load only the active playbook, at most 1 `roles/*.md` hat, and the single target room or puzzle slice.
- After completing a major stage or a single room, output a `<= 20`-line summary via `modes/handoff.md` and prompt for a fresh chat.
