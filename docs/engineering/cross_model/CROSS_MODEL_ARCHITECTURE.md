# Cross-Model Architecture

The cross-model subsystem is offline and preparatory.

## Components

- credential-free model registry;
- standardized evaluation request;
- normalized PM output parser;
- paired comparison provenance;
- comparison/failure-classification engine;
- read-only dashboard integration.

No adapter calls a provider. Live execution requires separate future authorization and must not change `execution_authorized=false`.
