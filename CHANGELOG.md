# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Breaking Changes
- **Removed CharField fallback**: Unknown type annotations now always raise `TypedModelError` instead of silently falling back to `CharField(max_length=255)`
- **Removed STRICT_MODE**: Simplified validation by making strict behavior the only behavior
- **Undefined relationship targets**: A quoted name that isn't defined when the class is created is now passed to Django as a lazy reference, so a target that never gets defined is reported by `manage.py check` instead of raising `TypedModelError`. An undefined name without quotes raises `TypedModelError`
- **No silent fallback**: All type annotations must be supported types or use explicit field assignment

### Added
- Phase 1: Comprehensive validation system for typed model definitions
- TypedModelError exception class with detailed error context
- Annotation/helper compatibility validation
- Relationship field target validation
- Missing annotation detection
- Default value type validation
- Forward reference resolution and error handling
- Clear, actionable error messages for all validation failures

### Changed
- Enhanced error reporting throughout the library
- Improved forward reference handling in relationship fields
- Simplified codebase by removing mode switching logic

### Fixed
- Fields no longer disappear on Python 3.14 when an annotation refers to a name that isn't defined yet
- Self-references, `app_label.Model` references, and `from __future__ import annotations` are supported
- `Meta` is inherited from abstract parents
- Mutable defaults are no longer shared between instances
- Plain default values are validated against the annotation
- `int` is accepted as a default for `float` and `Decimal` fields
- `null=False` on a relationship helper with a `| None` annotation raises an error
- Docstrings are read from the correct class when a file has multiple classes with the same name
- Better handling of edge cases in type annotation processing
- More robust validation of field default values

## [Previous Versions]

### Initial Release
- Core type annotation to Django field conversion
- Support for common Django field types
- Relationship field auto-inference
- Nullable field handling from Union types
- Language server support via dataclass_transform
