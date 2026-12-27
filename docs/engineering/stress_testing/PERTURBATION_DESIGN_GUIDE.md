# Perturbation Design Guide

Every perturbation pair must:

- copy source profiles;
- change only the intended field family;
- preserve evidence where semantic content must remain invariant;
- record changed fields;
- calculate baseline and perturbed hashes;
- document what remains invariant.

The C08 perturbation adds evidence and C10 changes attribution; neither is a source rewrite.
