# Changelog

## Unreleased

### Documentation

- Documented the source-only release boundary: model weights, artifacts,
  templates, ignored build outputs, and the local packer are not in Git.
- Added a complete documentation index and aligned every project guide with
  model ID `bonsai2.5-27b`, artifact hashes, launcher paths, and current
  troubleshooting behavior.
- Added the full MMLU result to the benchmark summary and separated measured
  evidence from claims that still need a rerun.

### Changed

- Removed machine-specific drive letters and user-home paths from scripts,
  examples, evaluation configs, and vendored build helpers. Paths now derive
  from the repository, explicit arguments, or named environment variables.

## [1.0.0.0] - 2026-11-26

### Added

- Ternary Bonsai 2.5 27B as the default NInfer model.
- Engine-compatible PQ2_0 artifacts with full and pruned vocabularies.
- Conversion provenance, SHA-256 checksums, and pruned-artifact verification.
- Bonsai 2.5 launchers, agent profile, Claude Code switch, and benchmark entry points.

### Changed

- Default model ID is now `bonsai2.5-27b`.
- Default artifact is now `artifacts/bonsai2.5-27b-pruned.ninfer`.
- Repository identity and documentation now target Bonsai 2.5.

### Removed

- Inactive model-specific launchers and stale benchmark records from the repository.
- Dead links to model-community repositories that have not been created yet.
