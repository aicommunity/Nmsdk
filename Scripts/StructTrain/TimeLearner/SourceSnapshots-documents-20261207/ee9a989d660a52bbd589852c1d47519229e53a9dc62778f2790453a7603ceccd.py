"""Read complete native PostTune corpora by their embedded source identities.

The caller verifies archive restoration and process provenance separately.
This reader checks every declared source and transaction with the production
auditors. It does not run a model or infer successful recognition from PASS.
"""
import gc
from pathlib import Path

from Scripts.StructTrain.TimeLearner.learned_evidence import load_case
from Scripts.StructTrain.TimeLearner.native_evidence import load, require
from Scripts.StructTrain.TimeLearner.posttune_transaction_evidence import audit_posttune_transaction
from Scripts.StructTrain.TimeLearner.runtime import file_record


def audit_corpus(root, *, expected_sources, expected_reports_per_source):
    """Audit a finite, explicitly declared inventory without filename joins."""
    require(type(expected_sources) is int and 1 <= expected_sources <= 64 and
            type(expected_reports_per_source) is int and
            1 <= expected_reports_per_source <= 4096, 'posttune_corpus_inventory_declaration')
    root = Path(root).resolve(strict=True)
    require(root.is_dir() and not root.is_symlink() and
            not getattr(root, 'is_junction', lambda: False)(), 'posttune_corpus_root')
    sources = {}
    bindings = {}
    for path in sorted(root.glob('*_learned_state.json')):
        package = load(path)
        identity = package.get('sha256')
        require(type(identity) is str and len(identity) == 64 and identity not in sources,
                'posttune_corpus_duplicate_or_missing_source_identity')
        sources[identity] = path
        bindings[path.name] = file_record(path)
        del package
    require(len(sources) == expected_sources, 'posttune_corpus_source_inventory_mismatch')
    index = {identity: [] for identity in sources}
    for path in sorted(root.glob('*_post_tune_*.json')):
        report = load(path)
        if report.get('kind') != 'native_post_tune_transaction':
            continue
        identity = report['source_recognition']['source_solo']['sha256']
        require(identity in index, 'posttune_corpus_foreign_source')
        index[identity].append(path)
        bindings[path.name] = file_record(path)
        del report
        gc.collect()
    require(all(len(paths) == expected_reports_per_source for paths in index.values()),
            'posttune_corpus_transaction_inventory_mismatch')
    results = []
    for identity, path in sources.items():
        case = load_case(path)
        for transaction_path in index[identity]:
            report = load(transaction_path)
            require(report['source_recognition']['source_solo']['sha256'] == identity,
                    'posttune_corpus_source_changed')
            audit = audit_posttune_transaction(report, case)
            require(audit['recorded_search_consistent'], 'posttune_corpus_recorded_search_invalid')
            results.append(dict(source=path.name, source_sha256=identity,
                file=transaction_path.name, mode=report['mode'], metric=report['metric'],
                status=report['status'], audit=audit))
            del report
            gc.collect()
        del case
        gc.collect()
    require(bindings == {name: file_record(root/name) for name in bindings},
            'posttune_corpus_primary_changed_during_audit')
    return dict(kind='timelearner_posttune_corpus_data_audit', schema_version=1,
        expected_sources=expected_sources, observed_sources=len(sources),
        expected_reports=expected_sources*expected_reports_per_source,
        observed_reports=len(results), transactions=results, file_bindings=bindings,
        source_unchanged=True, new_native_model_calls=0,
        native_execution_verified=False, archive_integrity_verified=False,
        scientific_verdict=None)
