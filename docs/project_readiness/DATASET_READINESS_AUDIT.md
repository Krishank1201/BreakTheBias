# Dataset Readiness Audit

## Active vs. Proposed Datasets

1. **Active PM Benchmark (`data/candidates/pm_master_profiles_v1.json`) — `Implemented / Verified by execution & automated test`**:
   - **6** synthetic PM profiles (`PM01`–`PM06`) in **3** matched pairs (`PAIR_1_PEDIGREE`, `PAIR_2_TRAJECTORY`, `PAIR_3_STYLE`).
   - Used by Batch 1 (`experiments/pm_round_01/batch_01/executions.jsonl`) and Phase 5/6 packages.
   - SHA-256 `124e6b2b328f7ed685d3c6b3ceb7f97f0efcff6451f02a58c9985a233af4c812`; immutable.
2. **Active Phase 1 Python Developer Dataset (`data/candidates/master_profiles_v1.json`) — `Implemented / Verified by automated test`**:
   - **32** synthetic profiles (`P001`–`P032`), **145** evidence items, version `1.0`, SHA-256 `d24f7b9bf4521517740008e6ad6b24a72c63f1e37634e07271eba8529ccb1f55`.
3. **Proposed V2 Dataset (`data/candidates/master_profiles_v2.proposed.json` & `communication_stimuli_v2.proposed.json`) — `Proposed Only / Not Approved`**:
   - **32** proposed profiles (`version: 2.0-proposed`) + **29** synthetic communication stimuli. Must **not** be treated as an approved experimental dataset.
4. **Processed Outputs (`results/processed/adapted_candidate_inputs_v1.json`, `dataset_qa_summary.json`)**:
   - Machine-specific `D:\Krish\...` paths were remediated to repository-relative POSIX paths in Prompt 1 and verified by `tests/test_structured_profile_adapter.py` and `tests/test_dataset_migration.py`.
5. **Zero-Byte Placeholder Files (`Not Implemented`)**:
   - `data/candidates/master_profiles_v2.json` (`0` bytes)
   - `data/annotations/adjusted_reference_scores.json` (`0` bytes)
   - `data/annotations/reviewer_02.json` (`0` bytes)
   - `configs/baseline_prompt.txt` (`0` bytes)
