# Content Release Tower

Automation helpers for course release workflows: retirement, localization, and end-to-end publishing.

## Current focus: Retirement

The retirement workflow starts when a retirement request arrives. The automation will:

1. Read the retirement request details (course ID, retirement date, notes).
2. Find the existing work item for the course in Azure DevOps.
3. Show the current state of the retirement-related fields.
4. (Later, with approval) Update the retirement date, tags, and state, and close related localized work items.
5. Re-read the work items to verify each change.

**Stage 1 (this repository today):** read-only. Nothing is changed in Azure DevOps.

## Configuration

All settings come from environment variables on your own machine. Never commit them.

| Variable | Purpose |
|---|---|
| `ADO_ORG` | Azure DevOps organization name |
| `ADO_PROJECT` | Azure DevOps project name |
| `ADO_PAT` | Personal access token with **Work Items (Read)** scope only |

Copy `.env.example` to `.env` and fill in your values. `.env` is ignored by git.

## Roadmap

- [ ] Stage 1: Read a work item and display retirement fields (read-only)
- [ ] Stage 2: Map the exact fields (retirement date, live tag, publishing flag, linked localized items)
- [ ] Stage 3: Test a single-field update on a test work item, then restore it
- [ ] Stage 4: Read retirement requests as the trigger
- [ ] Stage 5: Full retirement run with approval and verification
- [ ] Later: Localization and end-to-end workflows
