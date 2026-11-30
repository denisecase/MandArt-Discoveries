# Discovery catalog integration contract

Schema **2.0.0**, generated from current repository contents. Normative schema:
[`schemas/catalog.schema.json`](../schemas/catalog.schema.json).
See [catalog tooling](catalog-tooling.md) for root-level commands and mapping policy.

## Documents

`generated/catalog/catalog.json` is a versioned object:

```text
schema_version, generator_version
source
  repository, url_resolution, asset_manifest_sha256
  map {path, sha256, method}
  annotations_sha256, notice_paths[]
counts
  definitions, images, pairs, missing_images, images_without_definition
  unique_definition_contents, unique_image_contents
  mapped_definitions, mapped_regions, jpeg_named_png, legacy_entries
assets[]
  id, path, filename, kind, sha256, byte_size, url, media_type, annotations
discoveries[]
  id, definition_asset_id, name, definition_sha256, definition_url
  definition_tree, numeric_parameters, format_keys, parse_status
  annotations, location, thumbnail
duplicate_content_groups[]
  kind, sha256, occurrence_ids[]
```

`diagnostics.json` is `{schema_version, counts, diagnostics}`. Each diagnostic is
`{code, paths: string[], detail}`. Counts and diagnostics describe current inputs;
they may change whenever sources are edited or corrected.

`legacy-catalog.json` is the lightweight Gallery export. The filename is retained,
but it is generated afresh rather than copied from a historical web catalog:

```json
[
  {
    "name": "Frame19",
    "mandart_url": "../../brucehjohnson/MAPPED/Db01/Frame19.mandart",
    "png_path": "../../brucehjohnson/MAPPED/Db01/Frame19.png"
  }
]
```

There is one Gallery entry for each parseable definition occurrence, in source-path
order. Repeated names and contents are allowed. `png_path` is null when unresolved.
Invalid definitions remain in the enhanced catalog and diagnostics, but not the
lightweight openable Gallery export. No entry count or historical ordering is fixed.

## URLs and hashes

Resolve all relative asset URLs against the fetched catalog's URL:

```javascript
const response = await fetch(catalogUrl);
const catalog = await response.json();
const assetUrl = new URL(catalog.discoveries[0].definition_url, response.url).href;
```

URLs use `../../` because generated documents reside in `generated/catalog/`.
The served source tree must retain that relationship. The same relative URL works
in a local static server, a deployed repository tree, or a published Git revision
when its matching generated catalog is hosted there. Do not resolve against the
application page or encode these already encoded URLs again.

Paths are exact, case-sensitive POSIX repository paths. UTF-8 percent encoding
escapes spaces, Unicode, `#`, `?`, and literal `%`; a literal `%20` in a filename
becomes `%2520` in the URL. IDs are `MandArt-Discoveries:` followed by that encoded
path without `../../`. Content edits retain IDs; renames intentionally change IDs.
Embedded definition UUIDs, filenames alone, and hashes are not occurrence IDs.

`sha256` and `definition_sha256` hash current source bytes exactly, without newline
or JSON normalization. There is no frozen repository hash or commit field.
`source.asset_manifest_sha256` hashes the serialized ordered path/hash manifest.
For published Git blob URLs, generate against Git blob bytes (an ordinary Git
archive/export), not CRLF-converted working files. Alternatively build and serve
the exact working tree together. A local change is not represented as already
published at an unrelated commit. The tool does not check remote HTTP availability.

## Classification and attribution

```text
annotations
  forms[], collections[], organization_labels[]
    each {label, basis, source_path}
  source_organization[]
  contributor: null | {id, name, evidence, basis}
  assigned_region, assigned_source_label, assigned_region_evidence
```

Forms include Diamonds, Dragons, Lefts, Rectangles, Rounds, Seahorses, Spirals,
Swirls, and Tops. Named collections and configuration can evolve. Labels record
`original-directory` evidence; source organization retains every ancestor path.
Explicit per-definition forms from `config/annotations.toml` use
`basis: "human-assigned-configuration"` and `source_path: "config/annotations.toml"`.
The current schema permits either basis for forms; collections and organization
labels retain directory-only evidence. Consumers must use the updated schema and
must not assume every form came from a directory. A label may have both evidence
sources: deduplicate labels for filtering/display while preserving provenance.
Configuration assignments apply only to the specified occurrence and do not alter
identity, URLs, contributor attribution, thumbnails, or computed regions.
Contributor metadata retains attribution and evidence. Null contributor means
unclassified provenance, not a claim of anonymous authorship. Do not infer
attribution or copy labels merely because bytes match another occurrence.
Keep Bruce H. Johnson's attribution and source notices visible; the web software
license must not be silently applied to artwork.

## Mathematical data

```text
location: null | object
  method, assigned_region, assigned_source_label, computed_region
  exponent, exponent_basis, hemisphere, status, agrees
```

Assigned regions retain source folder provenance. Computed regions use
`mandart-map-decimal-v1` and exact Decimal arithmetic, independently of human forms
or collection labels. For example, the Diamonds form is not the computed Kb02
region, even when both describe one occurrence. `agrees` is null when no assignment
comparison applies. Disagreements are reported, not silently repaired or blocked.

Geometry follows original MandArtMap.png; boundary ownership is an explicit
implementation convention documented in [catalog tooling](catalog-tooling.md).
Only exponent 2 is mapped; absent `mandPowerReal` is labeled `legacy-default-2`.
Statuses are `mapped`, `outside-extent`, `unsupported-exponent`,
`invalid-parameters`, or `excluded-source-folder`.
Hemisphere is `upper`, `lower`,
`axis`, or null. `DbError2_90268339044`
is not a standard assigned region.

Every `numeric_parameters` value is the exact
original JSON numeric token string,
including exponent spelling, trailing zeroes, and negative zero. `definition_tree`
recursively preserves unknown fields with unambiguous typed nodes:

```text
{type: "number", value: original number token string}
{type: "string", value: string}
{type: "boolean", value: boolean}
{type: "null", value: null}
{type: "array", value: node[]}
{type: "object", value: mapping of original field names to nodes}
```

Do not use JavaScript Number to round-trip exact definitions.
Approximate display
coordinates are acceptable for drawing;
retain exact values and fetch original
bytes for engine input or download.
Parse errors keep the asset URL and hash,
with null parsed tree/location and a diagnostic.

## Images and Gallery behavior

```text
thumbnail
  status, image_id, url, candidate_ids[], evidence
```

Statuses are `same-directory-stem`, `explicit`, `ambiguous`, `missing`, and
`invalid-explicit`.
A unique same-directory exact-stem image is a path-based
association, not visual verification.
Maintainer-specified `image_associations`
in config override matching and retain the configuration path as evidence.
Missing explicit targets are diagnosed without silently selecting a replacement.

Use explicit URLs.
Never construct `${name}.png`, select the first ambiguous
candidate, or rename images in the consumer.
PNG/JPEG type is determined from
actual bytes; extension mismatches are diagnostics,
not conversions.
Images without definitions remain assets
and may be resources or collection illustrations.

Unclassified entries stay visible; missing thumbnails get a neutral placeholder
while preserving the definition action. Gallery grouping by definition SHA-256 is
optional presentation behavior:
retain every member ID, path, association,
attribution, and per-occurrence classification.
Do not silently merge labels.

## Migration from 1.0.0

- Python configuration and commands now live at the repository root; implementation
  is `src/mandart_catalog`, tests are `tests`, metadata is `config` and `schemas`.
- Historical source/legacy baselines and their special update rules are removed.
- `baseline_commit`, `legacy_baseline_sha256`, and `repository_sha256` are removed.
- `source.url_resolution` is `relative-to-catalog`; URLs no longer pin an old commit.
- The lightweight export reflects current parseable occurrences and explicit images.
- Consumers must handle repeated names, null thumbnails, and normal changing counts.
- Generated artifacts still validate structurally and internally; Git manages history.
