# Prompt Archiving Protocol

## Immutable snapshots

Every future prompt must be stored separately with:

- exact system prompt;
- exact user prompt;
- exact rendered prompt;
- prompt template ID and version;
- evidence snapshot/reference;
- prompt SHA-256 hashes;
- timestamp.

## Historical limitation

Historical prompt text that is unavailable must remain marked unavailable. It must never be reconstructed from a hash and presented as original.

## Hashing

Prompt hashes use UTF-8 bytes and SHA-256. Snapshot JSON is written independently and hashed before/after future verification.
