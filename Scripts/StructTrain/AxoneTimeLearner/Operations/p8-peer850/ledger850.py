"""Trace 18 declared attempts to 18 Bin inputs and 16 closed archives. No model or scoring."""
from pathlib import Path
import csv,sys,traceback,hashlib,json
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer850-source-01')
sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
P=support.read(OWN/'protocol.json')
need=support.need
need(P['kind']=='axone_P8_ledger850' and P['node']=='AQUA3060' and
     not any(v for k,v in P.items() if k.endswith('_allowed')),'report_only')
ctx=support.PeerControl(850,Path(__file__),P,source_files=4)
D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OUT=D/'Reviews/p8-ledger850-scientific-01'


def worker():
    v=dict(complete=False,models_executed=False,full_goal_complete=False)
    try:
        own,_=ctx.declaration()
        refs=[];proof={}
        def pinned(path,sha):
            ref=support.ref(path)
            need(ref['sha256']==sha,'digest')
            refs.append(ref)
            return support.read(path,4*1024**2)
        def load(ref):return pinned(ref['path'],ref['sha256'])
        for tag,(o,h) in P['sha256_owner_verification'].items():
            base=support.C/f'p8-peer{tag}-aqua3060-01'
            need(support.natural(pinned(base/'owner.json',o)),'owner')
            proof[tag]=pinned(base/'verification.json',h)
            need(proof[tag]['complete'],'reading')
        b=load(proof['770']['results'])
        registry={x['attempt_id']:x for x in b['registry'] if x['required_in_original17']}
        queued=b['queued_Test200']['attempt_id']
        extra=load(proof['845']['binding'])['cases'][queued]
        need(len(registry)==17 and queued not in registry and extra['span_ms']==200 and
             extra['native_identity']==proof['845']['watcher634']['actual_Native'],'distinct_start')
        registry[queued]=dict(span_ms=200,family='Test200',case_id=extra['case_id'],
            execution_node=extra['execution_node'],native_identity=extra['native_identity'],
            source_configuration=extra['admission']['generated_config_workspace_path'])
        source=proof['836']['manifest'];base=Path(source['path']).parent
        tables={}
        for name,record in load(source)['files'].items():
            ref=support.ref(base/name)
            need(record=={k:ref[k] for k in ('bytes','sha256')},'old_release')
            refs.append(ref)
            if name in ('Tables/managed.csv','Tables/teacher.csv','Tables/test.csv','Tables/activity.csv'):
                with (base/name).open(encoding='utf-8-sig',newline='') as stream:
                    tables[Path(name).stem]=list(csv.reader(stream))
        need(len(tables)==4 and len(tables['test'])==2 and tables['test'][1][0]=='25','only_complete_test')
        jobs=[['attempt','ms','family','node','native_pid','creation_filetime','status','proof','configuration','canonical_sha256','blob_sha256']]
        actors=[['attempt','role','pid','creation_filetime','job','limit_s','wall_s','execution','exit','validity','closed','pointer_sha256']]
        ranges=[['attempt','phase','first','last','status','proof']]
        tests=[['ms','phase','complete_windows','windows_4_each','windows_5_each','windows_6_each','silent','single','multiple']]
        r2=[['order','receiver','train_total','joint_total','cal_total','measured_state','edits','certificate_current_if_reported','cal_state','threshold','tree_sha256']]
        tables.update(jobs=jobs,actors=actors,ranges=ranges,partial_test=tests,two_receivers=r2)
        partial={}
        for pair in proof['829']['pairs']:
            for run in pair['runs']:partial[run['attempt']]=('829',run['coverage'])
        for run in proof['841']['runs']:
            k=run['attempt']
            a,=[q for q in proof['842']['cases'] if q['attempt']==k]
            t=a['train'];ph=run['coverage']['phases']
            need(t['windows']==128 and t['learning_presentations']==120 and a['output_spikes']==0
                 and a['delay_grids']==[[40]*4] and ph['Cal']['byte_verified']==15,'activity')
            tables['activity'].append([25,registry[k]['method'],k,t['windows'],t['state'],t['delay_edits'],15,'partial_bytes_only'])
            partial[k]=('841+842',ph)
        for q in proof['848']['cases']:
            k=q['attempt'];ph=q['coverage']['phases']
            need(q['quantity_settled'] and not q['whole_case_accepted'],'negative')
            partial[k]=('848',ph)
            for phase,d in q['diagnostics'].items():
                a={tuple(x['counts']):x['windows'] for x in d['terminal_counts']}
                counts=[a.get((i,)*4,0) for i in (4,5,6)]
                n=ph[phase]['byte_verified'];out=d['output_multiplicity']
                need(sum(counts)==n==sum(out.values()),'diagnostic_count')
                tests.append([registry[k]['span_ms'],phase,n,*([*counts,out.get('0',0),out.get('1',0),
                    n-out.get('0',0)-out.get('1',0)] if n else [None]*6)])
        for k,(tag,phases) in partial.items():
            for phase,ph in phases.items():
                start=0
                for lo,hi,state in ph['ranges_inclusive']:
                    need(start==lo<=hi,'contiguous')
                    ranges.append([k,phase,lo,hi,state,tag])
                    start=hi+1
                need(start==ph['maximum'],'all_slots')
        full={k:'770' for k,z in registry.items() if z['family']=='activity50' and z['full_reading_complete']}
        for method,c in proof['844']['cases'].items():
            k=Path(c['archive_pointer']['path']).parent.name
            need(c['data_semantics_complete'] and c['closed_case_accounted'] and
                 P['pointers'][k]==c['archive_pointer']['sha256'],'R2')
            full[k]='844'
            x=load(c['full_reading']);tr=x['training'];cal=x['calibration']
            need(x['case_id']==registry[k]['case_id'] and x['complete'] and not x['independent_Test_performed'],'scope')
            for z in tr['receiver_outcomes']:
                rid=z['receiver_id']
                y,=[a for a in cal['recipient_outcomes'] if a['receiver_id']==rid]
                r2.append([method,rid,tr['windows'],x['fresh_joint']['windows'],cal['windows'],z['state'],
                    z['delay_edits'],z.get('certificate_current'),y['state'],y['threshold'],cal['tree_sha256']])
        need(len(partial)==12 and len(full)==4 and len(r2)==5 and len({row[-1] for row in r2[1:]})==1
             and set(partial)|set(full)==set(P['pointers']) and len(P['pointers'])==16,'population')
        for k,z in registry.items():
            config=z['source_configuration']
            raw=ctx.blob(ctx.receiver/'Bin',own['bin_commit'],config)
            sha=hashlib.sha256(json.dumps(json.loads(raw),sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
            need(k==queued or sha==z['configuration_sha256'],'canonical_config')
            identity=z['native_identity']
            status='closure_pending';tag='845' if k==queued else '770'
            if k in P['pointers']:
                digest=P['pointers'][k]
                p=pinned(D/'Seals'/k/'pointer.archive.json',digest)
                need(p['attempt_relative']=='NativeChecks/'+k and p['manifest_relative']=='Seals/'+k+'/manifest.json'
                     and p['status']['execution_node']==z['execution_node'] and p['status']['complete']==(k in full),'pointer')
                m=pinned(D/p['manifest_relative'],p['manifest']['sha256'])
                need(m['status']==p['status'] and len(m['files'])==p['file_count'],'inventory')
                def member(n):return pinned(D/p['attempt_relative']/n,m['files'][n]['sha256'])
                bind,=[s for s in m['files'] if s.endswith('-binding.json') and '/' not in s]
                rows=member(bind)['cases']
                row,=[a for a in (rows.values() if isinstance(rows,dict) else rows) if a['attempt_id']==k]
                need(row['case_id']==z['case_id'] and row['admission']['generated_config_workspace_path']==config,'config_link')
                for role,sub in [('owner','owned-job'),('native','native-gate/process')]:
                    i=member(sub+'/owned-process.json');req=member(sub+'/request.json');res=member(sub+'/result.json')
                    def same(other):return all(str(i[t])==str(other[t]) for t in ('pid','creation_filetime','job_name'))
                    need(same(row[role+'_identity']) and req['job_name']==i['job_name']==res['job_name'] and
                         res['all_processes_closed'] and not res['descendants_terminated'],'actual_closed')
                    if role=='owner':need(res==member('owner.json'),'same_owner')
                    else:need(same(identity),'startup')
                    need(res['returncode']==(0 if k in full else (1460 if role=='native' else 1)),'exit')
                    actors.append([k,role,i['pid'],i['creation_filetime'],i['job_name'],req['maximum_wall_seconds'],
                        res['wall_seconds'],res['execution'],res['returncode'],res['validity'],True,digest])
                status,tag=('full_read',full[k]) if k in full else ('partial_timeout',partial[k][0])
            else:need(z['family'] in ('Test200','frozen480'),'remaining')
            jobs.append([k,z['span_ms'],z['family'],z['execution_node'],identity['pid'],identity['creation_filetime'],
                status,tag,config,sha,hashlib.sha256(raw).hexdigest()])
        need(len(actors)==33 and len({x[8] for x in jobs[1:]})==18,'all_attempts')
        OUT.mkdir(exist_ok=False)
        (OUT/'Tables').mkdir()
        for name,table in tables.items():
            header,*rows=table
            need(all(len(x)==len(header) for x in rows),'width')
            with (OUT/f'Tables/{name}.csv').open('x',encoding='utf-8-sig',newline='') as stream:
                writer=csv.writer(stream)
                writer.writerow(header)
                writer.writerows(rows)
        support.save(OUT/'Sources.json',dict(records=refs,root=own['root_commit'],bin=own['bin_commit']))
        (OUT/'Report.ru.md').write_text("""# Какие данные удалось получить по 18 запускам

Срез 13 декабря 2026 г. Четыре из 17 исходных запусков завершились штатно.
Двенадцать достигли лимита времени. Для проверки на 480 мс и дополнительно
поставленной в очередь проверки на 200 мс подтверждён запуск. Их результаты
в этот срез не входят.

## Синхронизация и распознавание

При управляемом поиске на 25, 100, 200 и 480 мс удалось совместить нужные
фронты в пределах допуска. На 50 мс уже при первом предъявлении на каждом
окончании наблюдалось пять импульсов вместо четырёх. Сопоставление фронтов
по их номерам при этом теряет смысл. В варианте с учителем на остальных
длительностях размах уменьшился относительно контроля в последнем общем
из выбранных окон. Из частичных наблюдений нельзя установить сходимость.

В паре с обратной связью от получателя на 25 мс оба запуска сохранили
по 128 окон обучения и по одному окну совместной проверки. Ни в одном
из них получатель не ответил. На 50 мс оба запуска завершились штатно,
но уже первое наблюдение оказалось непригодным для обучения.

На 50 мс в 246 полных проверочных окнах ответов не зарегистрировано.
На 100 мс в 257 окнах зарегистрирован один одиночный ответ. В обеих сериях
отсутствуют полные исторические окна и повтор после холодной загрузки.
Оценка распознавания доступна только для ранее завершённой проверки на 25 мс.
Там получен один целевой ответ и два ложных при 256 фоновых предъявлениях.

## Как читать таблицы

* [Реестр](Tables/jobs.csv) содержит 17 исходных строк и отдельную строку
  200 мс. [Процессы](Tables/actors.csv) содержат по две записи на каждый
  закрытый запуск. SHA256 конфигурации рассчитан для канонического JSON
  и отдельно для байтов файла из Git.
* [Покрытие](Tables/ranges.csv) перечисляет интервалы номеров с нуля
  включительно для 12 неполных запусков. Проверка целостности окна
  сама по себе не подтверждает чтение всех его величин.
* [Управляемый поиск](Tables/managed.csv) и [учитель](Tables/teacher.csv)
  приведены в тактах по 0,05 мс. Остаточная ошибка указана в секундах.
  Разности задержек для учителя вычислены относительно контроля без
  пластичности в том же окне. Исходные задержки у методов различались.
* [Обратная связь от получателя](Tables/activity.csv) различает полную
  калибровку и число целых сохранённых окон частичной калибровки.
* [Два получателя](Tables/two_receivers.csv) показывают общие числа окон
  каждой серии для обоих получателей. Эти числа не складываются по строкам.
  При чередовании обновлений прежнее подтверждение первого получателя
  утратило актуальность после изменения общей ревизии. Итоговые деревья
  совпали. Входы этой пары отличались от основной серии с одним получателем.
* [Полная проверка](Tables/test.csv) и [наблюдения в неполных проверках](Tables/partial_test.csv)
  разделены. Пустое поле означает отсутствие оценки или наблюдения.
  Дополнительные события на окончаниях не равнозначны повторным ответам
  получателя. В 503 полностью прочитанных проверочных окнах на 50 и 100 мс
  повторных ответов не было.

Это промежуточный разбор. Он не включает новые запуски моделей.
""",encoding='utf-8')
        members={p.relative_to(OUT).as_posix():support.record(p) for p in OUT.rglob('*') if p.is_file()}
        need(len(members)==11 and sum(x['bytes'] for x in members.values())<=P['maximum_output_bytes'] and
             all(support.ref(r['path'])==r for r in refs),'complete_release')
        ctx.declaration()
        v.update(complete=True,rows={k:len(table)-1 for k,table in tables.items()},
            manifest=support.save(OUT/'manifest.json',dict(files=members,post_hoc=True,
            destination=r'E:\OneDrive\Science\AI\AIMI\Doktorat-AxoneTimeLearner\2026-12-13-P8-ledger850')))
    except Exception:v['error']=traceback.format_exc()
    v['finished']=True;support.save(ctx.out/'verification.json',v)
    return 0 if v['complete'] else 1


if __name__=='__main__':
    raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
