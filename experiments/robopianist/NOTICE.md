# RoboPianist baseline provenance

This directory preserves a reproducible entry point to the authors' environment and DroQ/SAC training implementation; it does not claim that their method or Shadow Hand design is ours.

- Environment: https://github.com/google-research/robopianist/tree/0d9736c64eba5faafdf214ed7d38d648ffbd5c7f
- Training code: https://github.com/kevinzakka/robopianist-rl/tree/f3b62a91910eceef6d7133b876407e4c962dccbe
- Paper: Kevin Zakka et al., **RoboPianist: Dexterous Piano Playing with Deep Reinforcement Learning**, CoRL 2023; https://arxiv.org/abs/2304.04150.
- The upstream environment and RL code are Apache-2.0. Preserve their notices when fetching/adapting them; the license text is included in LICENSE.
- run.py applies explicit adaptations to the pinned train.py in memory and saves the generated source with each real run. Changed behavior: independent dataclass config defaults (Python 3.11+ compatibility); custom MIDI input; separate evaluation timestep; retained evaluation videos; local scalar logs; periodic/final agent checkpoints. It does not alter sac.py or the task reward implementation.
- The baseline inherits current pinned code behavior, including GELU and the current environment rewards. It is not a byte-identical reconstruction of the 2023 experiments.
- Models, soundfonts and MIDI have their own source/license records; the code license does not describe those assets. No song files or upstream repositories are redistributed here.
- The new runner/tests/configuration in this directory are distributed under the accompanying Apache-2.0 license.

```bibtex
@inproceedings{robopianist2023,
  author = {Zakka, Kevin and Wu, Philipp and Smith, Laura and Gileadi, Nimrod and Howell, Taylor and Peng, Xue Bin and Singh, Sumeet and Tassa, Yuval and Florence, Pete and Zeng, Andy and Abbeel, Pieter},
  title = {RoboPianist: Dexterous Piano Playing with Deep Reinforcement Learning},
  booktitle = {Conference on Robot Learning (CoRL)},
  year = {2023}
}
```
