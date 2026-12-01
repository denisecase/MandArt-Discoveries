#Requires -Version 7.0

<#
============================================================
sit.ps1 (ALL-PY-SRC-REPOS + CUSTOM)
============================================================
Updated: 2026-11-30 + CUSTOM CATALOG UPDATE and MORE

This is a PowerShell script for managing
the development environment of the project.

PowerShell (pwsh) is available for all major operating systems
and is a popular terminal for developers.

To get situated, run this script in your PowerShell terminal:

.\sit.ps1

#>

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
# Check native exit codes explicitly, allowing the first hook pass to fix files.
$PSNativeCommandUseErrorActionPreference = $false

# set up or update Python environment
uv self update
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uv python install
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uv lock --upgrade
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uv sync
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uv audit
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# set up and run git hooks
uvx prek install --force
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uvx prek update
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
git add -A
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uvx prek run --all-files
# repeat if changes were made
uvx prek run --all-files
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# run common chores
uv run ruff format .
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uv run ruff check . --fix
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uv run ty check
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uv run python -m pytest
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uv run zensical build
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# recommended automated fixes
uvx gha-tools autoupdate --pin=all --write .github/workflows
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uvx zizmor@latest .github/ --fix=all
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
npx markdownlint-cli2 --fix
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# regenerate and validate catalogs from current source contents
uv run mandart-catalog build
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uv run mandart-catalog check
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# render every definition with the engine
cargo install mandart-cli --locked
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# uv run mandart-render-check
# if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

# generate previews for definitions that have no image
# uv run mandart-generate-previews
# if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "Validation completed successfully." -ForegroundColor Green
Write-Host "Review any warnings and generated changes before committing."
