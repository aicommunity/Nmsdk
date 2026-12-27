"""Run after probe.py --layout. Each case uses a private project and preferences."""
from pathlib import Path
import os,sys,shutil,subprocess,json

qt=Path(os.environ.get("QT_ROOT","C:/Qt/5.15.2/msvc2019_64"))
root=Path(__file__).resolve().parents[2]
build=Path(sys.argv[1]).resolve()
runtime=build/'runtime/Release'
out=build/sys.argv[2]
cases=sys.argv[3:] or ['1366-728-100','1280-680-150']
if cases==['diagrams']:
    cases=[f'1366-728-{scale}-native-diagram' for scale in (100,125,150,175,200)]
    cases+=['1280-680-150-native-diagram-dark']
if cases==['matrix']:
    cases=[size+'-native'+mode for size in ('1366-728-100','1280-680-150')
           for mode in ('','-normal-en','-compact-dark')]
    cases+=['1366-728-100','1280-680-150','1920-1040-100-en','1536-824-125-dark',
            '2048-1112-125','1707-920-150-en','2560-1400-150','1920-1040-200-dark',
            '1093-574-125','911-472-150-big','1097-577-175-dark-en']
    cases+=['1366-728-100-native-mixed-short','1280-680-100-native-short-shared-compact-monitor','1366-728-100-native-short-shared-old',
            '1280-680-150-native-short-shared-reset','1280-680-100-native-short-shared-default',
            '1280-680-100-native-short-invalid']
for name in ['default.qss','dark.qss']:
    assert (root/'Rdk/GUI/Qt/Styles'/name).read_text(encoding="utf-8")==(
        root/'Bin/Styles'/name).read_text(encoding="utf-8"),name
failures=[]
for spec in cases:
    w,h,scale,*options=spec.split('-')
    folder=out/spec
    model=folder/('MC03Learner' if 'diagram' in options else 'Learner')
    if not model.exists():shutil.copytree(root/'Bin/Configs/StructuralTraining'/model.name,model)
    if 'old' in options:
        (model/'settings.qt').write_text('[UGEngineControllWidget]\ntheme=Modern Light\ngeometry=invalid\n',encoding='utf8')
    ini=out/'shared.ini' if 'shared' in options else folder/'user.ini'
    if 'invalid' in options:
        ini.write_text('[Ui]\nv1\\Density=888\nv1\\Plots=-11\nv1\\Windows\\Designer\\geometry=bad\n')
    env=dict(os.environ,LAYOUT_INI=str(ini),LAYOUT_TRACE=str(root/"Docs/GUI/Usability/Learner.csv"),NMSDK_TRAINING_LANGUAGE="en" if "en" in options else "ru",PATH=os.pathsep.join(map(str,[runtime,root/"Bin/Platform/Win",qt/"bin",os.environ["PATH"]])),
             QT_PLUGIN_PATH=str(qt/"plugins"),QT_QPA_FONTDIR="C:/Windows/Fonts",
             QT_SCALE_FACTOR=str(int(scale)/100),QT_QPA_PLATFORM="windows" if "native" in options else "offscreen",
             LAYOUT_OUT=str(folder),LAYOUT_W=w,LAYOUT_H=h,LAYOUT_OPTIONS=" ".join(options))
    if "host" in options:
        # Keep the application startup policy. Here the number in the case
        # name is an expected value, not a scale factor to force on Qt.
        assert "native" in options, spec
        for key in ("LAYOUT_FIXED_SCALE", "QT_SCALE_FACTOR", "QT_AUTO_SCREEN_SCALE_FACTOR",
                    "QT_SCREEN_SCALE_FACTORS", "QT_ENABLE_HIGHDPI_SCALING"):
            env.pop(key, None)
    elif "mixed" not in options:
        env["LAYOUT_FIXED_SCALE"]="1"
        env["QT_AUTO_SCREEN_SCALE_FACTOR"]="0"
    with (folder/'driver.log').open('wb') as log:
        subprocess.run([runtime/os.getenv('LAYOUT_EXE','GuiLayoutAudit.exe'),'--scenario','designer','--config',model/'project.ini'],cwd=folder,
            stdout=log,stderr=log,env=env,check=True,timeout=240)
    result=json.loads((folder/'metrics.json').read_text())
    def verify():
        if 'diagram' in options:
            assert abs(result['dpr']-int(scale)/100)<0.02, result
            assert result['nodes'] and result['links'] and len(result['diagram'])==3
            assert all(x['equal'] for x in result['diagram']),result
            return
        if 'old' in options or 'reset' in options:
            assert result['initialMode']==2 and result['initialPlot']==3,(spec,'did not restore compact / monitor')
        if 'default' in options or 'invalid' in options:
            assert result['initialMode']==0 and result['initialPlot']==0,(spec,'bad defaults')
        if 'stable' not in result:return
        assert result['stable'],(spec,'geometry drift')
        if 'normal' in options:assert not result['compact']
        if 'compact' in options:assert result['compact']
        if 'short' in options:
            print(spec,result['mode'],result['compact'],flush=True)
            return
        assert all(result[k] for k in ('export','expand','distinctAxis','dense2','dense3')),spec
        assert not result['dense1']
        assert result["reopen"] and result["inspectorClosed"] and result["closeButton"],"inspector"
        assert result["narrowWidth"]==580 and result["narrowHeight"]==450,"oversized grid"
        assert result["samples"]==1200
        if 'native' in options:assert result["loadedVector"],'InputPattern'
        if 'dark' in options:assert result["theme"]=="Modern Dark"
        if 'auto' in options:assert result['mode']==0
        assert abs(result["dpr"]-int(scale)/100)<0.02,"scale mismatch"
        for plot in result['plots']:
            x,y=map(int,plot['grid'].split('x'))
            assert plot['count']==x*y and 0<plot['percent']<100,plot
        for key in ('buttons','inspector','link','quick','links','picker','matrix','wizard',
                    'description','dockWidgetChannels','dockWidgetLoger'):
            if key not in result:continue
            for button in result[key]:
                if not button.get('reachable',True) or button['overlap'] or min(button['dx'],button['dy'])<0:
                    failures.append([spec,key,button])
    try:verify()
    except AssertionError as error:failures.append([spec,str(error)])
    if 'short' in options or 'diagram' in options:continue
    print(spec,result['width'],result['height'],[round(i['percent'],1) for i in result['plots']],flush=True)

(out/'failures.json').write_text(json.dumps(failures,indent=2,ensure_ascii=False),encoding='utf8')
if failures:
    print(failures[:3])
    raise SystemExit(1)
