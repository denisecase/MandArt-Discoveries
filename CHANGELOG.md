# Changelog

<!-- markdownlint-disable MD024 -->

All notable changes to this project will be documented in this file.

The format is based on **[Keep a Changelog](https://keepachangelog.com/en/1.1.0/)**
and this project adheres to **[Semantic Versioning](https://semver.org/spec/v2.0.0.html)**.

---

## [Unreleased]

### Added

- Added `mandart-render-check`, which renders every definition with
  `mandart-cli preview` into a temporary directory and reports files the
  engine rejects. The catalog test suite covers its reporting with a fake engine.
- Added `mandart-generate-previews`, which renders `previews/` images with
  `mandart-cli preview` for definitions the catalog lists without an image, and
  records engine version, dimensions, and SHA-256 in `previews/previews.json`.

### Restored

- Restored historical AAD collection: four definitions and
  their original artwork, with attribution, historical context, repaired links,
  and AAD collection metadata separate from the computed Ga01 center region.

### Changed

- Migrated human-maintained annotations to commented TOML using standard-library
  `tomllib`, preserving existing labels, contributors, and image associations.
  Added validated per-definition artistic forms with explicit human-assigned
  evidence alongside directory provenance. Assigned SuperiorShores to Seahorses
  without changing source paths, occurrence identities, or mathematical mapping.
  Generated catalogs remain JSON; updated schema, integration documentation,
  and regression coverage for the additional form evidence.
- Consolidated six byte-identical form-directory definition aliases, retaining
  Diamond3, Left1, Rectangle5, Round1, Spiral1, and Top1 with their matching
  thumbnails. Removed the byte-identical Spiral image alias and repaired four
  links. Both contributor-specific DMC1 occurrences remain intentionally.
- Removed 19 redundant auxiliary definitions and nine duplicate images in favor
  of their original form directories; repaired ten links and removed two obsolete
  explicit image associations. Retained original form-directory filenames,
  distinct artwork, and both contributor-specific DMC1 occurrences.
- Consolidated repeated examples around the original `Examplesstashed/ExamplesMail`
  source and retained contributor-root examples: removed 53 byte-identical
  definitions and 47 duplicate images, and repaired 49 link destinations.
  Preserved all distinct content and contributor-specific DMC1 occurrences.
  Explicitly associated the mailed `MandArt 2` definition with its original
  double-extension image without renaming either file.
- Removed redundant `Examplesstashed/Examples Mail.zip` after extracting and
  comparing its contents: all eight images are byte-identical to existing
  assets, and all eight definitions match existing parsed contents including
  exact numeric representations (serialization differs). All eight discoveries
  already map to Ga02; no new artwork was needed. Remaining archive entries
  were macOS metadata, and no documentation links referenced the archive.
- Repaired 90 broken local artwork references across eight documentation pages:
  redirected 87 to retained source assets and replaced three unavailable targets
  with explicit notes. Added a local asset-link regression check, including
  filename case validation for Linux CI, without suppressing Lychee errors.
- Removed 25 byte-identical PNG copies from `brucehjohnson/_`, retaining
  matching source images elsewhere. Added explicit image associations for
  the remaining `Round1` and `Top1` definitions and regenerated both catalogs.
- Retained original `frame_pix` occurrences in a second deduplication pass,
  removing 89 byte-identical definitions and 109 duplicate images. Repaired
  190 link destinations while preserving regional pages, featured artwork,
  distinct source content, and existing thumbnail associations.
- Removed 88 byte-identical definition copies in favor of unambiguous named
  collection and artistic form occurrences, and 106 redundant image copies.
  Retained all distinct definition and image contents, contributor attribution,
  and ambiguous duplicate groups for review.
- Repaired affected download and image links in source index pages while
  retaining regional presentation and source notices; regenerated both catalogs.
- Excluded documentation build output (`site/`) and cache (`.cache/`) from
  discovery scanning, with regression coverage.

---

## [1.0.0] - 2026-11-29

Initial catalog release of MandArt Discoveries,
providing the original mathematical and artistic discoveries
and supporting interactive exploration through MandArt Web.

### Added

- Python project using uv and standard src layout.
- Automated catalog generation and validation commands.
- Versioned JSON Schema for machine-readable discovery metadata.
- Comprehensive discovery catalog with mathematical definitions,
  artwork associations, and contributor attribution.
- Lightweight Gallery catalog for interactive web applications.
- Catalog diagnostics for missing, ambiguous, or inconsistent source information.
- Stable repository-relative occurrence identifiers.
- SHA-256 content hashes and duplicate occurrence relationships.
- Exact mathematical numeric representations and preservation of unknown fields.
- Human-assigned artistic forms and named collection metadata.
- Classification provenance and contributor attribution evidence.
- Explicit, configurable artwork and definition associations.
- Support for PNG and JPEG artwork.
- Independent human-assigned and computationally derived mathematical regions.
- Exact decimal coordinate mapping using the original MandArt Map.
- Explicit mathematical grid boundary ownership conventions.
- Regression tests covering 142 previously mapped discoveries across 15 regions.
- Deterministic catalog generation from current repository contents.
- Catalog-relative source URLs and explicit thumbnail associations.
- Schema validation and internal catalog consistency checks.
- Automated tests using pytest and pytest-cov.
- Code formatting and linting using Ruff.
- Static type checking using ty.
- Reusable catalog tooling documentation and web integration contract.
- Machine-readable citation metadata in CITATION.cff.
- Linked README badges and catalog resources.
- Integration links for MandArt Web and MandArt Engine Rust.

### Changed

- Clarified the mathematical coordinate system of the original MandArt Map.
- Updated documentation to include cross-platform access through MandArt Web.
- Improved navigation to discovery catalogs and related MandArt projects.

---

## Notes on Versioning and Releases

- We use **SemVer**:
  - **MAJOR** - breaking changes
  - **MINOR** - backward-compatible additions
  - **PATCH** - fixes, documentation, tooling
- Versions are driven by git tags.
- Tag `vX.Y.Z` to release.

## Release Procedure

Follow these steps when creating a new release.

### Task 1. Update release metadata

1. Update `CITATION.cff`: version and release date.
2. Update `CHANGELOG.md`: move from unreleased, add entry, update links
3. Update `pyproject.toml`: version

```powershell
uvx cffconvert --validate
```

### Task 2. Validate

```shell
# forward slash for cross-platform
./sit.ps1

# OR

uv self update
uv python install
uv lock --upgrade
uv sync
uv audit

# set up and run git hooks
uvx prek install --force
uvx prek update

git add -A
uvx prek run --all-files
# repeat if changes were made
uvx prek run --all-files

# finish automated fixes
uv run ruff format .
uv run ruff check . --fix

# validate code and documentation
uv run ty check
uv run python -m pytest
uv run python -m zensical build

# recommended automated fixes
uvx gha-tools autoupdate --pin=all --write .github/workflows
uvx zizmor@latest .github/ --fix=all
npx markdownlint-cli2 --fix

# regenerate and validate catalogs from current source contents
uv run mandart-catalog build
uv run mandart-catalog check

# render every definition with the engine (as needed)
# cargo install mandart-cli --locked
# uv run mandart-render-check

# generate previews for definitions that have no image (as needed)
# uv run mandart-generate-previews
```

### Task 3. Commit, push, tag

```shell
git add -A
git commit -m "Prepare X.Y.Z"
git push -u origin main
```

Verify actions run on GitHub. After success:

```shell
git tag vX.Y.Z -m "X.Y.Z"
git push origin vX.Y.Z
```

## Only As Needed (delete a tag)

```shell
git tag -d vX.Y.Z
git push origin :refs/tags/vX.Y.Z
```

## Links

[Unreleased]: https://github.com/denisecase/MandArt-Discoveries/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/denisecase/MandArt-Discoveries/releases/tag/v1.0.0

<!-- markdownlint-enable MD024 -->
