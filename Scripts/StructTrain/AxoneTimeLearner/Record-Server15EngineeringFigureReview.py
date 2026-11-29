"""Bind a declared manual inspection of actual PNGs to immutable figure manifests.

This records the supplied human/assistant visual assessment; it does not
infer legibility from PNG dimensions, hashes or successful rendering.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--declaration',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if os.name!='nt' or socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_required')
    data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');recipe=json.loads(args.declaration.read_bytes())
    if recipe['kind']!='axone_manual_engineering_png_review' or recipe['schema_version']!=1:raise RuntimeError('manual_png_declaration_required')
    output=args.output.resolve()
    if not output.is_relative_to(data/'Reviews') or output.exists():raise RuntimeError('fresh_server_review_document_required')
    lines=['# Просмотр фактических PNG инженерных серий, 29 ноября 2026 года','',
        'Фактически открыты все 17 PNG: десять локального обучения, четыре пассивной/архивной записи и три предварительного профиля затрат. '
        'Первые 14 приняты по читаемости; три рисунка затрат требуют исправления оформления. '
        'Эта запись фиксирует результат визуального просмотра, а не автоматическое заключение по размеру или hash файла.','',
        'Источник контрольных сумм — закрытые серверные выпуски. PNG и SVG остаются на .15; в Git сохранены документ и архивные указатели. '
        'Все расчёты и построения выполнялись на .15.','',
        'Контроль: полное окно и увеличение, видимость всех входных событий, подписи осей и единиц, легенды, отсутствие обрезанных надписей, '
        'разделение отрицательного научного исхода и программного отказа. Просмотр рисунков не заменяет независимую проверку CSV.','']
    total=0;accepted=0
    for group in recipe['groups']:
        pointer=json.loads((data/'Seals'/group['id']/'pointer.archive.json').read_bytes())
        if pointer['manifest']['sha256']!=group['manifest_sha256'] or pointer['status']['analysis_complete'] is not True:raise RuntimeError('reviewed_figure_manifest_changed')
        folder=data/pointer['attempt_relative'];result=json.loads((folder/'result.json').read_bytes())
        records=[r for r in result['files'] if r.get('name',r.get('path')).endswith('.png')]
        if {r.get('name',r.get('path')) for r in records}!=set(group['pngs']):raise RuntimeError('reviewed_png_inventory_changed')
        verdict='Принято' if group['accepted'] else 'Требует исправления'
        lines+=['## '+group['title'],'',verdict+'. '+group['finding'],'',
            'Выпуск: '+group['id']+'. Manifest SHA256: '+group['manifest_sha256']+'.','',
            '| PNG | SHA256 |','|---|---|']
        for record in records:
            name=record.get('name',record.get('path'));raw=(folder/name).read_bytes();digest=hashlib.sha256(raw).hexdigest()
            if digest!=record['sha256'] or not raw.startswith(b'\x89PNG\r\n\x1a\n'):raise RuntimeError('reviewed_png_changed')
            lines.append('| '+name+' | '+digest+' |');total+=1;accepted+=int(group['accepted'])
        lines.append('')
    if (total,accepted)!=(17,14):raise RuntimeError('declared_manual_review_scope_changed')
    lines+=['Локальный положительный контроль выровнен вручную до опыта. Архивная схема не обучалась. '
        'Отрицательные исходы локального правила и отсутствие спайков сохранены в подписях. '
        'Предварительные графики стоимости прямо указывают вспомогательную перелинковку и отсутствие приёмки полной группы 13.','',
        'Два прежних отказа пассивного оформления относятся к неверному пути чтения первичных файлов. '
        'Они сохранены как выпуски 01/02, исправленный выпуск 03 получен без повторного расчёта модели.','',
        'Декларация просмотра: '+args.declaration.name+'. SHA256: '+hashlib.sha256(args.declaration.read_bytes()).hexdigest()+'.',
        'Записавшая программа SHA256: '+hashlib.sha256(Path(__file__).read_bytes()).hexdigest()+'.','']
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x',encoding='utf-8',newline='\n') as stream:stream.write('\n'.join(lines))
    print(json.dumps({'actual_pngs_reviewed':total,'accepted':accepted,'require_layout_revision':total-accepted,'model_executed':False}))


if __name__=='__main__':main()
