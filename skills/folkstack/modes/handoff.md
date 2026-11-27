# Mode: Handoff (`modes/handoff.md`)

Trigger: Completing a major stage, finishing a single room, or hitting context bloat.

## Output Cap (`<= 20` lines total)
Output a crisp summary for the next fresh chat session:
- **Playbook & Step:** Current playbook and last completed step.
- **Last Passed Gate:** Exact `check.py` command and exit status.
- **Changed Files:** Modified paths in this session.
- **Canon/Lore Delta:** Any new series thread to note in `lessons/series-canon.md`.
- **Next Action:** Exact next step, active `roles/*.md` hat, and `[GATE]` to run.
- **Prompt:** Ask the user to start a fresh chat with this handoff.
