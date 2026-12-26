# Coding Standards

> Only record conventions that linters, formatters, and typecheckers cannot enforce.

## Architecture & Module Boundaries

- Prefer deep modules (small interface, substantial hidden implementation) at explicit seams.
- Apply **Subtract Before You Add**: simplify or reuse existing seams before introducing new abstractions.

## Testing

- Test observable behavior at public seams, not internal implementation details.
- Mock only external system boundaries.
