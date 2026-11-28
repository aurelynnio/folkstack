$ErrorActionPreference = "Stop"
$agRoot = "$env:USERPROFILE\.gemini\antigravity"
$skillTarget = "$agRoot\skills"
$workflowTarget = "$agRoot\global_workflows"

# IMPORTANT: Never modify, create, or overwrite $agRoot\mcp_config.json.
# Existing ElevenLabs MCP and Godot MCP integrations must remain untouched.

New-Item -ItemType Directory -Force -Path $skillTarget, $workflowTarget | Out-Null

# Clean up legacy draft junctions if present
foreach ($legacy in @("folk-mode", "puzzle-architect", "setup-folkstack")) {
    $legacyPath = Join-Path $skillTarget $legacy
    if (Test-Path $legacyPath) {
        cmd /c rmdir "$legacyPath"
        Write-Host "[CLEAN] Removed legacy link: $legacy"
    }
}

# 1. Link folkstack via Directory Junction (safe to re-run)
$sourceSkill = (Resolve-Path ".\skills\folkstack").Path
$destSkill = Join-Path $skillTarget "folkstack"
if (Test-Path $destSkill) {
    cmd /c rmdir "$destSkill"
}
cmd /c mklink /J "$destSkill" "$sourceSkill" | Out-Null
Write-Host "[OK] Linked skill: folkstack -> $destSkill"

# 2. Create the /folkstack slash workflow in global_workflows
$workflowContent = @'
---
description: Activate the folkstack solo-dev production OS for 2D Point-and-Click Vietnamese folk-horror games in Godot 4.
---

Use the `folkstack` skill (`skills/folkstack/SKILL.md`). Follow its 3-Tier Lazy-Loading Router strictly:
- Load ONLY the matched playbook, at most 1 active `roles/*.md` hat per step, and ONLY triggered `principles/*.md`.
- Enforce every deterministic gate with `uv run <skill_dir>/scripts/check.py <subcommand>` (3-Strike Circuit Breaker).
- Normalize all final art and audio in `PB-05` with `uv run <skill_dir>/scripts/asset_ops.py <subcommand>` (never ship raw AI outputs).
- Pause at every `HUMAN_GATE` for explicit sign-off.
- At the end of T1/T2 runs, list ONLY the `principles/*.md` files you actually opened and how each changed a decision.
'@

$workflowFile = Join-Path $workflowTarget "folkstack.md"
[System.IO.File]::WriteAllText($workflowFile, $workflowContent, [System.Text.UTF8Encoding]::new($false))
Write-Host "[OK] Created workflow: /folkstack -> $workflowFile"
