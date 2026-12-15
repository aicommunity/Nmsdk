"""Collect verified MC01–MC10 console trials without mixing training, calibration and evaluation."""
import argparse, csv, hashlib, json, shutil
from collections import Counter
from holdout import scores,select as select_threshold
from pathlib import Path
from projects import root,demo

parser=argparse.ArgumentParser()
parser.add_argument("build",type=Path)
parser.add_argument("--partial",action="store_true")
parser.add_argument("--overlay",type=Path,help="Directory with complete replacement trials")
args=parser.parse_args()
source=args.build/"structural"
out=root/"Reports/StructuralTraining" if not args.partial else source/"preview"
out.mkdir(exist_ok=True,parents=True)
raw=out/"trials"
raw.mkdir(exist_ok=True)
summary=[]
calibration=[]
holdout=[]
comparisons=[]
alltests={}
selective=[]
decisions=[]
missing=[]

def collect(case):
    name=case+".jsonl"
    path=source/name
    if args.overlay and (args.overlay/name).exists():
        path=args.overlay/name
    rows=[json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
    if not rows or rows[-1].get("event")!="passed":
        missing.append(case)
        return []
    shutil.copyfile(path,raw/name)
    panel=path.with_suffix(".panel.json")
    if panel.exists() and name.endswith(("-matrix.jsonl","-holdout.jsonl")):
        shutil.copyfile(panel,raw/panel.name)
    return rows

def metrics(trials,rule="native"):
    outcomes=Counter()
    for r in trials:
        pred=r[rule]
        if rule=="potential" and max(r["peaks"])<=0:
            pred=[]
        outcomes["silent" if not pred else "multiple" if len(pred)>1 else "correct" if pred==[int(r["class"])-1] else "wrong"]+=1
    return dict(n=len(trials),**{k:outcomes[k] for k in ("correct","wrong","silent","multiple")})

def save(name,entries):
    if not entries:return
    with (out/name).open("w",encoding="utf-8-sig",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=entries[0],lineterminator="\n")
        writer.writeheader()
        writer.writerows(entries)

for backend in ["Learner","Trainer"]:
    for number in ["MC01","MC02","MC03","MC04","MC05","MC06","Spike"]:
        name=number+backend
        items=collect(name+"-matrix")
        if not items: continue
        def event(key):
            return next(r for r in items if r["event"]==key)
        def select(*keys):
            return [r for r in items if r["event"] in keys]
        t=event("trained")
        count=t["counts"]
        expected={"MC01":[1,1,1],"MC02":[4,4,4],"MC04":[10,10,10],"Spike":[1,1,1]}
        assert count==expected.get(number,[3,7,3]),name
        assert sum(count)==items[0]["prototypes"]==len(select("first","train")),name
        assert items[0]["inputs"]==5 and items[0]["step"]==.0005
        assert len(select("panel"))=={"MC03":29,"MC04":25}.get(number,30),name
        panel=json.loads((raw/(name+"-matrix.panel.json")).read_text(encoding="utf8"))["dataset"]
        examples=json.loads((demo/name/"patterns.json").read_text(encoding="utf8"))["dataset"]
        seen={tuple(r["pattern"]) for r in examples if r["split"]==0}
        for sample in panel:
            key=tuple(sample["pattern"])
            assert key not in seen,(name,sample["id"])
            seen.add(key)
        expected_inputs=[(str(r["id"]),str(r["class"]),r["stage"]) for r in panel]
        measured=[(r["id"],r["class"],r["event"]) for r in select("panel","calibration","other")]
        assert expected_inputs==measured,name
        for r in select("panel","train","other","calibration","first"):
            assert r["threshold"]==.0115 and r["seconds"]==.6 and len(r["outputs"])==3,name
            assert len(r["prototypes"])==sum(count) and r["native"]==[i for i,a in enumerate(r["outputs"]) if a],name
        assert event("first")["outputs"]==event("reload")["outputs"]
        if number=="MC03":
            paired=collect(name+"-holdout")
            if paired:
                chosen=select_threshold(items)
                baseline=select("panel")
                observed=[r for r in paired if r["event"]=="panel"]
                assert all(row["threshold"]==chosen for row in observed)
                assert [r["id"] for r in baseline]==[r["id"] for r in observed]
                frozen=json.loads((raw/(name+"-holdout.panel.json")).read_text(encoding="utf8"))["dataset"]
                assert frozen==[r for r in panel if r["stage"]=="panel"]
                assert len(baseline)==29 and all(r["id"]!="143" for r in observed)
                assert paired[2]["outputs"]==items[2]["outputs"]
                for key in ["counts","D","S","seconds","steps"]:
                    assert items[1][key]==paired[1][key]
                for group,tests in [("fixed",baseline),("calibrated",observed)]:
                    tp=sum(int(r["class"])-1 in r["native"] for r in tests)
                    fp=sum(len(r["native"]) for r in tests)-tp
                    ba=.5*(tp/len(tests)+1-fp/(2*len(tests)))
                    holdout.append(dict(backend=backend,condition=group,threshold=tests[0]["threshold"],
                                        **metrics(tests),ba=round(ba,5)))
            assert len(select("other"))==97
            assert len(select("calibration"))==9 and len(select("sweep"))==45
            assert not ({x['id'] for x in select("panel","other")}&{x['id'] for x in select("calibration")})
            for score in scores(items):
                v=score["threshold"]
                rows=[x for x in select("calibration","sweep") if x["threshold"]==v]
                assert len(rows)==9
                calibration.append(dict(backend=backend,**score,**metrics(rows)))
        if number in ("MC03","MC05","MC06"):
            assert event("replaced")["seconds"]>0 and event("class")["seconds"]>0
            selective.append(dict(backend=backend,case=number,loaded=sum(count),first_match=True,
                                  prototype_seconds=event("replaced")["seconds"],frozen_after_prototype=sum(count)-1,
                                  class_seconds=event("class")["seconds"],frozen_after_class=sum(count)-count[1]))
        test=select("panel")
        alltests[name]={r["id"]:r for r in test}
        summary.append(dict(case=number,backend=backend,counts="/".join(map(str,count)),seconds=t["seconds"],
            steps=t["steps"],first_effective=t["effective"],**metrics(test)))
        for key,trials in [("train",select("first","train")),("panel",test),("held_out",select("other","panel"))]:
            if key=="held_out" and number!="MC03":continue
            for rule in ("native","first","count","potential"):
                decisions.append(dict(case=number,backend=backend,split=key,rule=rule,**metrics(trials,rule)))
    left,right=alltests.get("MC05"+backend),alltests.get("MC06"+backend)
    if left and right:
        assert left.keys()==right.keys()
        reference=alltests.get("MC03"+backend,{})
        assert all(r["outputs"]==right[i]["outputs"] for i,r in reference.items()),backend
        comparisons.append(dict(backend=backend,paired=len(left),
            changed=sum(left[i]["native"]!=right[i]["native"] for i in left),
            changed_spikes=sum(left[i]["outputs"]!=right[i]["outputs"] for i in left)))
for case in ("Learner-restore","Trainer-restore","Learner-only","Learner-preset","Learner-second2","Learner-second3","MC01Learner-layout","MC01Trainer-layout"):
    items=collect(case)
    if items and case.endswith("-layout"):
        assert [(r["classes"],r["links"],r["inhibitory"]) for r in items[1:-1]]==[
            (2,2,2),(3,3,0),(10,10,90),(2,2,2)]
save("summary.csv",summary)
save("decisions.csv",decisions)
save("calibration.csv",calibration)
save("holdout.csv",holdout)
save("inhibition.csv",comparisons)
save("selective.csv",selective)
print("completed",len(summary),"missing",missing)
if missing and not args.partial:raise SystemExit(1)
lines=["# Контрольная серия MC01–MC10","","[Методика и выводы](Analysis.ru.md) · [Руководство](../../Docs/GUI/StructuralTraining/README.ru.md)","","## Нативные решения на панели Iris","",
       "Верным считается единственный ожидаемый класс. «Ошибка» означает единственный неверный класс. При нескольких выходах выбор победителя не подменяет исходное решение. N — число разных предъявлений после исключения пересечений с обучением. Время дано по модельным часам. Итерации сети учитывают общие границы предъявлений. Эффективные шаги в CSV относятся к первому прототипу.","",
       "| Опыт | Нейрон | Прототипы | Время, с | Итерации | N | Верно | Ошибка | Тишина | Несколько |",
       "|---|---|---|---:|---:|---:|---:|---:|---:|---:|"]
for r in summary:
    lines.append("| {case} | {backend} | {counts} | {seconds} | {steps} | {n} | {correct} | {wrong} | {silent} | {multiple} |".format(**r))
lines+=["","## Парная проверка торможения",""]
for c in comparisons:
    lines.append("- {backend} — состав ответивших классов изменился на {changed} из {paired} совпадающих входов MC05 и MC06.".format(**c))
lines+=["","## MC07–MC09. Повторное открытие и выборочное обучение","",
    "В MC07 сверяются все графы после загрузки и ответ на первый пример. В MC08 переобучается первый прототип после сдвига входа на 1 мс. В MC09 заново обучается второй класс. В обоих случаях физические структуры за пределами выбранной группы должны совпасть. Время дано в модельных секундах.","",
    "| Опыт | Нейрон | MC07, графов | MC08, с | Без изменения | MC09, с | Без изменения |",
    "|---|---|---:|---:|---:|---:|---:|"]
for r in selective:
    lines.append("| {case} | {backend} | {loaded} | {prototype_seconds} | {frozen_after_prototype} | {class_seconds} | {frozen_after_class} |".format(**r))
lines+=["","## MC10. Девять калибровочных входов MC03","",
        "Сетка проверена на выходных импульсах сети при одном и том же пороге ИЛИ. Эти девять входов исключены из проверки. Основная панель выше измерена при фиксированном пороге 0,0115 В. Результаты сетки не переносятся на неё задним числом.","",
        "| Нейрон | Порог, В | Верно | Ошибка | Тишина | Несколько |",
        "|---|---:|---:|---:|---:|---:|"]
for c in calibration:
    lines.append("| {backend} | {threshold} | {correct} | {wrong} | {silent} | {multiple} |".format(**c))
lines+=["","### Независимая проверка после выбора порога","",
    "Критерий подбора — максимум сбалансированной точности по отдельным выходам на девяти калибровочных примерах. В случае равенства приоритет имеет меньшее число ложных срабатываний, затем больший порог. После выбора заново обучена сеть при тех же исходных параметрах. Проверены D и S первого прототипа, число итераций, модельное время и выходы контрольного примера. Номер 143 исключён, поскольку совпадает с калибровочным № 102 после кодирования. Оставшиеся 29 паттернов предъявлены при двух значениях порога. BA по выходам и доля правильных однозначных ответов сети являются разными метриками.","",
    "| Нейрон | Режим | Порог, В | N | Верно | Ошибка | Тишина | Несколько | BA |",
    "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
for c in holdout:
    lines.append("| {backend} | {condition} | {threshold} | {n} | {correct} | {wrong} | {silent} | {multiple} | {ba} |".format(**c))
lines+=["","В [таблице решений](decisions.csv) отдельно приведены реакции на обучающие входы, на панель и на все отложенные объекты MC03. Панель входит в отложенные объекты. Нулевые максимумы всех выходов трактуются как тишина. Индексы выходов в JSONL начинаются с нуля, номера классов с единицы. В ранних трассах поле potential при нулевых максимумах перечисляло все выходы. При расчёте таблицы это учтено.",""]
(out/"MC.ru.md").write_text("\n".join(lines),encoding="utf-8")
# Keep checksums stable across Windows and LF checkouts.
for file in [out/name for name in ("gui.json","pca.json","pca.txt","domain.txt","MC.ru.md")]:
    if file.is_file():
        data=file.read_bytes()
        if b"\r\n" in data:file.write_bytes(data.replace(b"\r\n",b"\n"))
hashes={p.relative_to(out).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(out.rglob("*")) if p.is_file() and p.name!="sha256.json"}
(out/"sha256.json").write_bytes((json.dumps(hashes,indent=2)+"\n").encode())
