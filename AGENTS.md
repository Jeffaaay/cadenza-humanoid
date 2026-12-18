# Project 89

Limit public documentation, metadata, examples and commit messages to Project 89 and its technical work. Keep internal creative notes outside the repository.

## Active direction — 2026-12-12

Project 89 studies piano performance with OpenArm and custom dexterous hands. Keep the current repository name until an explicit remote rename.

Maintain P0–P5 in README.md, evaluation in BASELINES.md, hardware interfaces in BUILD.md and source pins in upstreams.lock.json. Pick-and-place, folding and fault-injection research are historical or optional follow-up, not prerequisites for the new piano goal. Lower body remains deferred.

## Evidence and engineering contracts

- Preserve existing CAD, material/FEA data, negative results and offline inference artifacts. No source/document update constitutes a physical assembly or trained result.
- Original J4/J6 same-shape PLA failed the recorded stiffness screen. An idealized closed section, rigid-body simulation or shell preview does not validate a manufactured structure.
- Keep geometry/material experiments separate; changing the research task does not authorize silent CAD redesign, altered result hashes, procurement or hardware actuation.
- Custom hands need explicit actuator, joint, fingertip, wrist, mass/inertia, limit, timing and sensor contracts. Equal action dimensions do not establish compatibility with Shadow Hand or OpenArm policies.
- Shell mass, collision clearance, cooling and view changes require remeasurement; distinguish structural components from cosmetic covers.
- Record source revisions, configuration, song hash, seeds, failed/interrupted runs and evaluation denominators. Mark unmeasured quantities as unknown.
- Motor current or model torque is not a measured fingertip force; encoder kinematics is not independent absolute position validation.
- Do not change baseline metrics or data exclusions after seeing final test results.

## RoboPianist baseline

Use experiments/robopianist as the single executable entry. It includes source pins, baseline versus smoke profiles, a dry-run-first launcher, local records, retained videos/checkpoint hooks and host tests.

Source pins are not a validated dependency lock. Distinguish static/host tests, MuJoCo simulation, RL training and real robot results. The full-length evaluation score has not been frozen. Do not claim this current-code baseline is byte-identical to the 2023 paper: discount, activation, physics timestep and missing-fingering reward differ.

The adapter preserves sac.py and task rewards while fixing train/eval timestep mixing, dataclass default compatibility and output retention. Record adaptations in NOTICE and run snapshots. Checkpoints do not include replay/environment state and are not exact training-resume snapshots.

## Documentation and publication

- Paper interpretation belongs in Jeffaaay/robotics-research-notes/robopianist; runnable project configuration stays here. Avoid duplicate plans and copied upstream repositories.
- Preserve OpenArm and RoboPianist attribution and licenses. The project is an integration/custom-hand/shell and experimentation effort, not authorship of their mechanisms or algorithms.
- Keep project files few and useful. Store large datasets, media, environments and raw upstream assets outside this repository; record sources and hashes.
- Public updates must not reproduce private email/chat links, delivery details or purchase records. Use public technical requirements and evidence summaries; do not republish private history by copying an old document wholesale.
- Follow the user's existing authorization for routine repository work; source/docs changes alone do not authorize purchases, manufacturing or motor activation.
