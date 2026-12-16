"""Independent calibration and preservation of two original cable experiments."""
from worker import *
import zipfile
base=Path(sys.argv[2])
exe=Path(sys.argv[1])
names=['CableNeuronMulti_Lengths','CableNeuronParametersTest']
def changed(src,um):
    out={}
    for file in ['Model_00.xml','Parameters_00.xml']:
        raw=(src/file).read_bytes()
        if src.name==names[0]:
            raw,n=re.subn(rb'(<dx [^>]+>)[^<]+',lambda m:m[1]+str(um/1e6).encode(),raw)
            assert n==10
        else:
            raw,n=re.subn(rb'(<CableMembraneResistance [^>]+>)0<',rb'\g<1>60000000<',raw)
            assert n==3
        out[file]=raw
    return out
if '--apply' in sys.argv:
    assert (base/'grid.json').exists()
    for name in names:
        src=samples/'CableModel'/name
        for file,data in changed(src,100).items():
            assert (src/file).read_bytes()==(base/name/'original/model'/file).read_bytes()
            (src/file).write_bytes(data)
        f=src/'README.md'
        text=f.read_text(encoding='utf-8-sig')
        note=('Для всех десяти длин взят одинаковый пространственный шаг 100 мкм. При исходном шаге 1 мм кабели 400 и 800 мкм были короче шага. При сопоставлении учитывайте положение последнего внутреннего узла и дискретизацию времени. Для проверки чувствительности повторите расчёт при 50 и 25 мкм.' if name==names[0] else
        'В отключённых CableNeuron2, CableNeuron4 и CableNeuron5 сопротивление мембраны CableMembraneResistance установлено равным 60 МОм по аналогии с соседними каналами. Эти каналы оставлены выключенными. Отсутствие отклика выключенной клетки не является результатом эксперимента.')
        f.write_text(text.split('\n')[0]+'\n\n**Рабочая редакция лаборатории.** '+note+' Это новые условия. Оригиналы и протокол сравнения сохранены в исследовательском архиве Nmsdk, Docs/GUI/NeuronLab.\n'+'\n'.join(text.split('\n')[1:]),encoding='utf8')
    sys.exit(0)
base.mkdir(parents=True)
summary=[]
for name in reversed(names):
    src=samples/'CableModel'/name
    prev={}
    for um in ([0,100,50,25] if name==names[0] else [0,100]):
        dest=base/name/(str(um) if um else 'original')
        folder=dest/'model'
        copy(src,folder)
        if um:
            for file,data in changed(src,um).items():(folder/file).write_bytes(data)
        info,data=run(exe,folder,dest/'record',60)
        signals={}
        for key,v in data.items():
            if key.endswith('.Soma1.ExcChannel.Output') and 'CableNeuron' in key:
                assert np.isfinite(v).all()
                signals[key]=dict(min=float(v.min()),max=float(v.max()),peak=int(v.argmax()),change=float(np.max(abs(prev[key]-v))) if key in prev else None)
                prev[key]=v.copy()
        summary.append(dict(project=name,variant=(f'{um} um' if name==names[0] else '60 MOhm') if um else 'original',ms=info['cpu_ms'],signals=signals))
        print(name,um,info['cpu_ms'],len(signals),flush=True)
(base/'grid.json').write_text(json.dumps(summary,indent=2))
with zipfile.ZipFile(base/'original.zip','w',zipfile.ZIP_DEFLATED) as z:
    for name in names:
        for f in (base/name/'original').rglob('*'):
            if f.is_file() and ('record' in f.parts or f.suffix.lower() in ('.ini','.md','.rtf','.xml')):z.write(f,f.relative_to(base))
