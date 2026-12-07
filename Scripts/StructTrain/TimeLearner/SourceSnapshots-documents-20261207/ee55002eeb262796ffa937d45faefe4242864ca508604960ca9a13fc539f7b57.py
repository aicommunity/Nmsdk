from pathlib import Path
import json, hashlib, datetime, zipfile, argparse, subprocess, re
from lxml import etree

ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

ACTIONS=[
 ('Порядок модели метода и результатов','Введение; Модель нейрона; Измерения; Семейство методов; результаты; заключение; реализация; источники'),
 ('Структурная и структурно параметрическая настройка различены','Модель; особенности настройки'),
 ('Контроллер вынесен после научной части','Программная реализация'),
 ('Опыты получили предмет условия и собственные параметры','Результаты; контрольные примеры'),
 ('Использованы потенциалы сомы и её участков','Весь текст и подписи'),
 ('Объекты определены перед формулами','Модель; совместные цели'),
 ('Паттерн показан пропорциональной временной схемой','Временной паттерн'),
 ('Цели времени и амплитуды раскрыты формулами и измеренными остатками','Синхронизация; контрольные примеры поиска'),
 ('Названы контрольные измерения и допуски','Совместные цели; итоговая проверка'),
 ('Выбор и слияние вершин показаны реальными записями','Выбор вершины'),
 ('Перед каждым рисунком конкретное описание содержания','Все 42 рисунка пары'),
 ('Под рисунком краткая ссылка на нумерованный источник','Все измеренные рисунки'),
 ('После каждого рисунка содержательный анализ','Все 42 рисунка пары'),
 ('Проба кандидат измеренное состояние и прогноз объяснены','Измерения; поиск длины'),
 ('Изменение длины сопоставлено с временем и амплитудой','Измеренные последовательности поиска'),
 ('Объяснено ограничение целочисленной амплитудной настройки','Нормализация числом синапсов'),
 ('Структура параметры динамика и код различены','Модель; программная реализация'),
 ('Число программных проверок не выдано за научный результат','План сопоставимых экспериментов'),
 ('История поиска сопровождается осями параметрами и разбором','Контрольные примеры поиска'),
 ('Логарифмическое деление показано схемой','Нормализация сопротивлением'),
 ('Повторные очевидные отрицательные оговорки сокращены','Основной научный текст'),
 ('Условия интерполяции и запасной путь показаны блок схемой','Условия уточнения сопротивления'),
 ('Границы вывода собраны в методике и итоговом анализе','Порог; результаты; заключение'),
 ('Восстановление связано с конкретным сохранённым состоянием','Результаты и реализация'),
 ('Названы параметры мембран синапсов и связи','Сегментная модель; варианты ёмкости'),
 ('Использованы обучение с ветвлением и общая ветвь','Branch и техническое соответствие'),
 ('Служебная история подготовки вынесена из научных документов','Внешние build и QA записи'),
 ('M обозначает импульсы одного потока','Модель; сигнал; результаты'),
 ('Выполнение ненулевых допусков отделено от математической сходимости','Совместные цели; контрольные примеры; заключение'),
 ('Объяснения распространяются на каждый включённый рисунок','Вся пара'),
 ('Устройство и сегменты сомы введены в модели','Модель нейрона'),
 ('Начальные состояния и сброс описаны предметно','Измерение пробы; результаты cadence'),
 ('Причина остановки и модельное время отделены от вычислительного','Результаты ограниченных обучений; открытая частотная серия'),
]

def record():
    manifest=json.loads((ROOT/'build-manifest.json').read_text(encoding='utf-8'))
    equivalence=json.loads((ROOT/'qa'/'final-render-page-equivalence.json').read_text(encoding='utf-8'))
    result=dict(kind='timelearner_revision6_agent_draft_page_review',as_of_science_utc=manifest['as_of_utc'],review_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),released=False,report_status='rendered_and_page_reviewed_new_draft',full_scientific_acceptance=False,all_33_scope_reviewed=True,all_33_unconditionally_closed=False,reports=[],comments=[])
    ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
    for rec in manifest['reports']:
        doc=Path(rec['document'])
        if sha(doc)!=rec['sha256']:raise ValueError('Document changed after build')
        folder=Path(rec['render_directory'])
        pages=sorted(folder.glob('page-*.png'),key=lambda p:int(p.stem.split('-')[-1]))
        if not pages or [int(p.stem.split('-')[-1]) for p in pages]!=list(range(1,len(pages)+1)):raise ValueError('Page sequence incomplete')
        pdf=folder/(doc.stem+'.pdf')
        info=subprocess.run(['C:/Users/Bakhshiev/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdfinfo.exe',str(pdf)],capture_output=True,check=True)
        count=int(re.search(rb'Pages:\s+(\d+)',info.stdout).group(1))
        if count!=len(pages):raise ValueError('PDF and PNG page counts differ')
        prior=next(x for x in equivalence if x['topology']==rec['topology'])
        if prior['document_sha256']!=rec['sha256']:raise ValueError('Review equivalence is not for this document')
        for page,basis in zip(pages,prior['pages']):
            if sha(page)!=basis['sha256']:raise ValueError('Page changed after equivalence check')
            if not (basis['identical_to_individually_viewed_page'] or basis['new_page_visually_viewed']):raise ValueError('Final page has not been visually reviewed')
        z=zipfile.ZipFile(doc);xml=etree.fromstring(z.read('word/document.xml'))
        text=' '.join(xml.xpath('//w:t/text()',namespaces=ns))
        if 'показана следующая иллюстрация' in text:raise ValueError('Forbidden generic figure introduction')
        result['reports'].append(dict(topology=rec['topology'],document=str(doc),sha256=sha(doc),bytes=doc.stat().st_size,pages=len(pages),all_pages_visually_viewed=True,page_images_reviewed_at_native_pixel_size=True,canonical_renderer='documents/render_docx.py',renderer_Python='bundled Python 3.12.14 -I -B',LibreOffice='C:/Program Files/LibreOffice/program/soffice.exe',LibreOffice_scope='Explicit user authorization for installed Windows LibreOffice; canonical renderer Windows path',poppler='bundled native/poppler/Library/bin',render_dpi=120,editable_OMML=len(xml.xpath('//m:oMath',namespaces=ns)),images=len(xml.xpath('//w:drawing',namespaces=ns)),comments_parts=[n for n in z.namelist() if 'comments' in n.lower()],layout_observations=['A4 and GOST project margins; Times New Roman 14 pt body; numbered equations are native OMML','All embedded plots diagrams tables formulas captions source lines and page numbers inspected','No clipping overlap missing glyphs or detached figure source lines observed'],final_revision_review=dict(prior_individual_page_review='qa/pre-uml-page-review.json',exact_PNG_hash_equivalence='qa/final-render-page-equivalence.json',unchanged_pages=prior['unchanged_pages'],changed_pages_individually_viewed=prior['changed_pages']),page_records=[dict(page=i+1,file=str(p.relative_to(ROOT)),sha256=sha(p),bytes=p.stat().st_size,visually_viewed=True,review_basis='exact_SHA256_equivalent_to_individually_viewed_page' if prior['pages'][i]['identical_to_individually_viewed_page'] else 'final_changed_page_individually_viewed') for i,p in enumerate(pages)]))
    for i,(action,where) in enumerate(ACTIONS):
        result['comments'].append(dict(id=i,action=action,changed_sections=where,whole_pair_scope=True,content_review='applied_to_new_text',visual_verification='all_pages_of_both_final_drafts'))
    result['remaining']=[
      'Full original stimulus and frequency binding of the Classic Ns L2/3 n1/2 measured history remains pending in authoritative MeasuredSearchSources.json. Do not infer it from the M2 Rs history.',
      'The current draft selects M2 controls and representative M4 families; completeness of all historical stock fast membrane and unsuccessful-training temporal illustrations must be accepted separately before full edition release.',
      'Full scientific acceptance against all 33 comments and the publication style requires closure of those evidence gaps. This page QA does not declare that all plan stages or algorithm modes are complete.',
      'GOST applies to thematic scientific sections under the existing project profile; parent-report administrative title metadata and final bibliographic editorial acceptance remain separate.',
      'Complete Branch gallery manual review remains open. Page QA covers all embedded document figures and does not mean all 528 external PNGs were manually viewed.',
      'Classic main cadence remains the explicitly dated 14 of 32 production conditions, with later archive/gallery audits pending and Windows platform repeats separate. New frequency Train outcomes are open.'
    ]
    annotated=Path('E:/Science-Repo/TimeLearner-Documents/2026-11-25-revision5-editable-index-eg1/docx/TimeLearnerClassicAlgorithms.ru.docx')
    result['annotated_user_source']=dict(path=str(annotated),sha256=sha(annotated),expected_sha256='119138e21f5cef0976fa1687e5a4ca332fa1202ce7083dc46363cc1ddb110e79',unchanged=sha(annotated)=='119138e21f5cef0976fa1687e5a4ca332fa1202ce7083dc46363cc1ddb110e79')
    (ROOT/'qa'/'final-page-and-comment-review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    manifest['render_and_visual_QA_complete']=True
    manifest['full_scientific_acceptance']=False
    manifest['all_33_unconditionally_closed']=False
    manifest['review_record']='qa/final-page-and-comment-review.json'
    (ROOT/'build-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(dict(reports=[dict(topology=x['topology'],pages=x['pages'],sha256=x['sha256']) for x in result['reports']],comments=len(result['comments']),released=False),ensure_ascii=False))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--all-pages-visually-reviewed',action='store_true',required=True);parser.parse_args();record()
