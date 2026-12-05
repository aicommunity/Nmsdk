> Исторический документ. Архивные ссылки служат для извлечения удалённых файлов.
> Версия исходного опыта и его выводы сохраняются в описании ниже.

# Phase 3 — harness reset contract + failure_class

**Status:** done 2026-09-26

## Code

- [`repro_cold_lib.py`](https://github.com/aicommunity/Nmsdk-Bin/blob/20c044f86286f101f344d3c42b78b6558f105508/Configs/SpikeSamples/StructTrain/scripts/repro_cold_lib.py): `assert_train_cold_xml_before_nm`, `write_cold_reset_contract` → `Train/cold_reset_contract.json` (XML before NM vs expected Branch L last=0).
- [`posttune_verify.py`](https://github.com/aicommunity/Nmsdk-Bin/blob/e0036af9665e0b5250a1ef0f0944a3adca61156f/Configs/SpikeSamples/StructTrain/scripts/posttune_verify.py): `classify_failure_class`; `accept_run` no longer labels `done*_gate_FAIL` as `train_incomplete`; provenance `config_sha256_after` / `source_sha256_after` / `inputs_mutated_during_run` / `failure_class`.
- [`POST_TRAIN_VERIFY.ru.md`](../../../../Bin/Configs/SpikeSamples/StructTrain/POST_TRAIN_VERIFY.ru.md): bullets 1–3 updated.

## Not changed

Branch `ResetToUntrained` last-length=0 semantics (await owner confirmation).
