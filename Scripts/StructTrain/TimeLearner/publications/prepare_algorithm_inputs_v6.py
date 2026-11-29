"""Resolve the archived v6 figure bytes for a fresh external document build.

Only immutable external-object references are figure inputs. This module never
calculates a neuron, regenerates a trace or writes into the source publication.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys

REPOSITORY = Path(__file__).resolve().parents[4]
if __package__ in (None, ''):
    sys.path.insert(0, str(REPOSITORY))
sys.dont_write_bytecode = True


def digest(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024**2), b''):
            value.update(block)
    return value.hexdigest()


def read(path):
    def object_pairs(rows):
        result={}
        for key,value in rows:
            if key in result:raise ValueError('Duplicate JSON key: '+key)
            result[key]=value
        return result
    def nonfinite(value):raise ValueError('Nonfinite JSON value: '+value)
    return json.loads(Path(path).read_bytes(),object_pairs_hook=object_pairs,parse_constant=nonfinite)


def local_record(directory, record):
    if (type(record)is not dict or set(record)!={'path','bytes','sha256'}
            or type(record['path'])is not str or not record['path']
            or type(record['bytes'])is not int or record['bytes']<=0
            or type(record['sha256'])is not str or re.fullmatch('[0-9a-f]{64}',record['sha256'])is None):
        raise ValueError('Exact local source path/bytes/SHA256 record required')
    relative = Path(record['path'])
    if relative.is_absolute() or '\\' in record['path']:
        raise ValueError('Recipe sources require relative portable paths')
    requested=directory/relative
    if any(p.is_symlink() or getattr(p,'is_junction',lambda:False)() for p in (requested,*requested.parents)):
        raise ValueError('Recipe source aliases are not permitted')
    path = requested.resolve(strict=True)
    if not path.is_relative_to(REPOSITORY) or path.is_symlink() or not path.is_file():
        raise ValueError('Recipe source must be a regular file in the package')
    if path.stat().st_size != record['bytes'] or digest(path) != record['sha256']:
        raise ValueError('Recipe source changed: ' + record['path'])
    return path


def load_recipe(path):
    from Scripts.StructTrain.TimeLearner.external_archive import validate_reference
    path = Path(path).resolve(strict=True)
    recipe = read(path)
    fields={'kind','schema_version','as_of_science_utc','source_catalog','sources','figure_policy',
            'protected_publication_roots','acceptance'}
    if (type(recipe)is not dict or set(recipe)!=fields or
            recipe.get('kind') != 'timelearner_algorithm_docx_v6_recipe' or
            type(recipe.get('schema_version'))is not int or recipe['schema_version'] != 1 or
            recipe['as_of_science_utc']!='2026-11-29T07:18:00Z'):
        raise ValueError('Known v6 recipe required')
    if recipe['acceptance']!={
            'released':False,'editorial_acceptance':False,'full_scientific_acceptance':False,
            'new_render_and_visual_QA_required':True} or any(
            type(v)is not bool for v in recipe['acceptance'].values()):
        raise ValueError('A dated v6 recipe cannot grant new output acceptance')
    expected_sources={'narrative','bibliography','archive_inputs','runtime_lock','format_profile','diagram_prose',
        'CommonMethod.ru.md','MeasuredSearchExamples.ru.md','ClassicMethodAndResults.ru.md',
        'BranchMethodAndResults.ru.md','ImplementationAppendix.ru.md','branch-single-stream.dot',
        'classic-single-stream.dot','implementation-classes.dot','measured-training-cycle.dot',
        'pattern-four-pulses.dot','probe-lifecycle.dot','resistance-logarithmic-division.dot',
        'local-search.dot','resistance-refinement.dot','training-overview.dot','MeasuredSearchSources.json',
        'DiagramReview-20261128.json','Preparation-20261128.json','diagrams.json','recipe-code-provenance.json'}
    if type(recipe['sources'])is not dict or set(recipe['sources'])!=expected_sources:
        raise ValueError('Exact v6 package source keys required')
    for name in ('CommonMethod.ru.md','MeasuredSearchExamples.ru.md','ClassicMethodAndResults.ru.md',
                 'BranchMethodAndResults.ru.md','ImplementationAppendix.ru.md'):
        if recipe['sources'][name].get('path')!=name:
            raise ValueError('Declared manuscript must be the actual builder input: '+name)
    if (type(recipe['figure_policy'])is not str or not recipe['figure_policy'].strip()
            or type(recipe['protected_publication_roots'])is not list or
            any(type(v)is not str or not v for v in recipe['protected_publication_roots'])):
        raise ValueError('Explicit figure policy and protected publication roots required')
    directory = path.parent
    sources = {name: local_record(directory, row) for name, row in recipe['sources'].items()}
    provenance=read(sources['recipe-code-provenance.json'])
    if provenance.get('kind')!='timelearner_algorithm_docx_v6_code_source_provenance' or len(provenance['code_sources'])!=9:
        raise ValueError('Nine declared v6 code-source records required')
    expected_code={'build_algorithm_docx_v6.py','prepare_algorithm_inputs_v6.py','word_math.py','gost_layout.py',
        'render_algorithm_diagrams.cjs','clarify_recorded_plot_titles.py','raster_recorded_plot_titles.cjs',
        'record_algorithm_docx_acceptance.py','compare_algorithm_docx_pages.py'}
    prefix='Scripts/StructTrain/TimeLearner/publications/'
    if {row['Root_path']for row in provenance['code_sources']}!={prefix+name for name in expected_code}:
        raise ValueError('Exact nine publication code paths required')
    for row in provenance['code_sources']:
        code=(REPOSITORY/row['Root_path']).resolve(strict=True)
        if (not code.is_relative_to(Path(__file__).parent) or not code.is_file()
                or code.stat().st_size!=row['bytes'] or digest(code)!=row['sha256']):
            raise ValueError('Recipe code changed: '+row['Root_path'])
    assets = read(sources['archive_inputs'])
    asset_fields={'kind','schema_version','source_catalog','as_of_science_utc','figures','SVG_provenance',
        'archived_pair_QA_reference','archived_documents','scientific_gaps_at_archive_time','released',
        'full_scientific_acceptance','new_output_QA_inherited','source_catalog_relative','provenance_references'}
    if (type(assets)is not dict or set(assets)!=asset_fields or
            assets.get('kind') != 'timelearner_algorithm_docx_v6_archive_inputs' or
            type(assets.get('schema_version'))is not int or assets['schema_version'] != 1 or
            assets['source_catalog']!=recipe['source_catalog']or
            assets['as_of_science_utc']!=recipe['as_of_science_utc']or
            any(assets[k]is not False for k in ('released','full_scientific_acceptance','new_output_QA_inherited'))):
        raise ValueError('Known v6 external figure catalog required')
    figures = assets['figures']
    if (type(figures)is not list or any(type(row)is not dict or set(row)!={'target','reference'}or
            type(row.get('target'))is not str for row in figures)
            or len(figures) != 28 or len({row['target'] for row in figures}) != 28):
        raise ValueError('The archived v6 recipe requires its 28 distinct final PNG inputs')
    for row in figures:
        target = Path(row['target'])
        if target.is_absolute() or '..' in target.parts or '\\' in row['target'] or target.suffix != '.png':
            raise ValueError('Portable relative PNG target required')
        if target.parts[0] not in ('figures', 'new-diagrams-v2'):
            raise ValueError('Figure target outside the document input namespace')
        ref = row['reference']
        if type(ref)is not dict or set(ref)!={'kind','schema_version','archive_root','object','sha256','bytes'}:
            raise ValueError('Exact external reference keys required')
        validate_reference(ref)
        if (ref.get('kind') != 'nmsdk_structtrain_external_object' or ref.get('schema_version') != 1
                or type(ref.get('bytes')) is not int or ref['bytes'] <= 0
                or len(ref.get('sha256', '')) != 64):
            raise ValueError('An exact external object reference is required')
    expected_catalog={'path','bytes','sha256'}
    catalog=recipe['source_catalog']
    if (type(catalog)is not dict or set(catalog)!=expected_catalog or type(catalog['path'])is not str
            or type(catalog['bytes'])is not int or catalog['bytes']<=0 or type(catalog['sha256'])is not str
            or re.fullmatch('[0-9a-f]{64}',catalog['sha256'])is None or
            assets['source_catalog_relative']!='experiments/2026-11-29/TimeLearner-DOCX-v6-draft-fr1675.json' or
            catalog['path']!='/media/user/Data/Nmsdk-StructTrainExpArchive/'+assets['source_catalog_relative']):
        raise ValueError('Exact archived v6 catalog identity required')
    return path, recipe, sources, assets


def inspect_recipe(path):
    path, recipe, sources, assets = load_recipe(path)
    return dict(recipe=str(path), recipe_sha256=digest(path),
                as_of_science_utc=recipe['as_of_science_utc'], checked_package_sources=len(sources),
                reproduction_scope='dated_v6_snapshot',current_scientific_summary=False,
                checked_final_PNG_CAS_references=len(assets['figures']),
                final_PNG_references=len(assets['figures']), SVG_provenance_references=len(assets['SVG_provenance']),
                external_payloads_read=False, DOCX_built=False, render_and_visual_QA_complete=False,
                editorial_acceptance=False, full_scientific_acceptance=False, released=False)


def prepare(path, output, archive_root):
    from Scripts.StructTrain.TimeLearner.external_archive import resolve
    path, recipe, sources, assets = load_recipe(path)
    output = Path(output).absolute()
    archive_root = Path(archive_root).resolve(strict=True)
    if (output.exists() or output.is_symlink() or output.resolve(strict=False) != output
            or output.is_relative_to(REPOSITORY) or output.is_relative_to(archive_root)
            or any((parent/'.git').exists() for parent in output.parents)):
        raise ValueError('Fresh output outside Git and the immutable archive required')
    for value in recipe.get('protected_publication_roots', []):
        protected = Path(value)
        if protected.is_absolute() and output.is_relative_to(protected):
            raise ValueError('Existing publication namespace is immutable')
    # Bind the source catalog itself before resolving its exact figure objects.
    relative=Path(assets['source_catalog_relative'])
    if relative.is_absolute() or '..' in relative.parts or '\\' in assets['source_catalog_relative']:
        raise ValueError('Portable archive catalog path required')
    catalog=archive_root/relative;expected=assets['source_catalog']
    if catalog.stat().st_size!=expected['bytes'] or digest(catalog)!=expected['sha256']:
        raise ValueError('Archived v6 catalog identity changed')
    entries={row['path']:row for row in read(catalog)['objects']}
    if any(entries.get('draft/'+row['target'],{}).get('reference')!=row['reference'] for row in assets['figures']):
        raise ValueError('Figure reference not bound to the original v6 catalog')
    # Resolve and fully verify every source before the first output write.
    resolved = [(row, resolve(row['reference'], archive_root)) for row in assets['figures']]
    output.mkdir(parents=True)
    for name in ('docx', 'figures', 'new-diagrams-v2', 'qa'):
        (output/name).mkdir()
    records = []
    for row, source in resolved:
        target = output/row['target']
        shutil.copyfile(source, target)
        if target.stat().st_size != row['reference']['bytes'] or digest(target) != row['reference']['sha256']:
            raise ValueError('Materialized figure identity changed')
        records.append(dict(target=row['target'], reference=row['reference']))
    receipt = dict(kind='timelearner_algorithm_docx_v6_materialized_inputs', schema_version=1,
                   recipe_sha256=digest(path), archive_root=str(archive_root), figures=records,
                   original_publications_changed=False, new_measurements=False)
    (output/'materialized-inputs.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    return path, recipe, sources, assets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recipe', required=True)
    parser.add_argument('--output')
    parser.add_argument('--archive-root')
    parser.add_argument('--inspect-only', action='store_true')
    args = parser.parse_args()
    if args.inspect_only:
        if args.output or args.archive_root:
            parser.error('--inspect-only checks package metadata without reading or materializing figures')
        print(json.dumps(inspect_recipe(args.recipe), ensure_ascii=False, indent=2))
    else:
        if not args.output or not args.archive_root:
            parser.error('--output and --archive-root required')
        prepare(args.recipe, args.output, args.archive_root)


if __name__ == '__main__':
    main()
