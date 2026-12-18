from pathlib import Path
import json

root=Path(__file__).resolve().parents[2]
catalog=json.loads((root/'Bin/Configs/NeuronLab/catalog.json').read_bytes())
summary=['# Каталог нейронных экспериментов','', '## Научные статьи','',
    'Аннотации составлены для лаборатории. Привязка к рисунку указывает на предмет сравнения. Полнота воспроизведения зависит от конкретной конфигурации.','']
topics={a['id']:a for a in catalog['articles']}
for paper in catalog['publications']:
    summary += ['### '+paper['title'],'',paper['abstract'],'',paper['citation'],'',
                '['+(paper['related'] or 'Публикация')+']('+paper['url']+')','']
    for id,relation in paper['experiments'].items():
        topic=topics[id]
        summary.append(f"- {relation} · [{topic['title']}]({topic['url']}) · "+', '.join(topic['models']))
    summary.append('')
summary+=['## Темы','']
for entry in catalog['articles']:
    summary += [f"### [{entry['title']}]({entry['url']})",'',entry['text'],'',', '.join(entry['models'])+' · '+'–'.join(map(str,entry['window']))+' мс. '+entry['task'],'']
summary+=['## Штатные конфигурации','', 'Архив означает ранее записанные результаты NeuroModeler. Звёздочка отмечает рабочую реконструкцию. В столбце Simulink указан идентификатор отдельной записи с переменным шагом.','',
'| № | Эксперимент | Конфигурация | Гц | Такты | Каналы | Источник | Simulink |', '|---:|---|---|---:|---:|---:|---|---|']
for e in catalog['projects']:
    title=e['name']+(' *' if e['reconstruction'] else '')
    parent=Path(e['path']).parent.as_posix()
    series=e['companion'].get('series','')
    summary.append(f"| {e['number']} | {e['title']} | [{title}](../../../Bin/Configs/SpikeSamples/NM-Neurons/{parent}/README.md) | {e['hz']} | {e['ticks']} | {len(e['columns'])} | "+('Архив' if e['kind']=='archive' else 'Новый контроль')+f' | {series} |')

def publish():
    (root/'Docs/GUI/NeuronLab/Catalog.ru.md').write_text('\n'.join(summary)+'\n',encoding='utf8')

if __name__=='__main__':publish()
