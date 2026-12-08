# Project outcome model

`scripts/project_outcome_model.py` asks which recorded traits of past contested projects go with a confirmed block rather than a confirmed advance. It is the renewables counterpart of `outcome_model.py` in pricephillips/data-centers. Price asked on 2026-12-08 for the renewables model to be built out with the data center one as the template. The code is this repository's own. The outputs use the data center model's format: the metrics keys `n`, `n_blocked`, `roc_auc` (with `p50`), `brier_skill` and `ece`, and the prediction columns `project_id`, `label_blocked` and `oof_pred_blocked`.

## What is fixed in advance

`config/project_outcome_registration.json` was committed before the first fit. At that time only the label counts had been looked at. It fixes the following:

- The label: `blocked_confirmed` against `advanced_confirmed`. Other outcomes are left out.
- The eleven inputs: the technology, the capacity, the year, a named group with a source, and four county traits.
- The estimator: logistic regression on standardized inputs.
- The validation: 5-fold cross-validation repeated 10 times, plus a check with whole states held out.
- The gate. Its floors are those of the data center outcome model: at least 100 projects and 30 blocked, a median AUC of 0.70, a Brier skill of 0.05 and an ECE of at most 0.10.

Litigation, state siting law and the county Headwind score are left out, because each can come after the decision. A later change is a dated amendment in that file.

## First result (2026-12-08)

The model holds. On 197 decided projects (99 blocked, 98 advanced), the median AUC is 0.56, and 0.53 with whole states held out. It has no Brier skill over the base rate, and the ECE is 0.10. The registered inputs do not tell a blocked project from an advanced one much better than chance. This fits the Headwind Model's project part, which ranks interconnection requests at an AUC of 0.546 (`docs/model_program.md`). The full table is in `data/model/project_outcome_report.md`.

The monthly model workflow (`model-inputs.yml`) refits the model, so the result follows new confirmed outcomes.

## What it is not

The model describes decided cases a source reported. It is not a forecast for any pending project, and it says nothing about cause. Its output is never multiplied into a cost. It stays internal, and nothing from it reaches a page or a client.
