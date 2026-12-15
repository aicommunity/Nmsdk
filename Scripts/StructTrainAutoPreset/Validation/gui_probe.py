"""Offscreen widget regression. Run from a completed NeuroModeler Release build."""
from pathlib import Path
import re,sys
root=Path(sys.argv[1]).resolve()
source=root/'App/NeuroModeler/main.cpp'
s=source.read_text(encoding='utf-8-sig')
assert s.count('return a.exec();')==1
s=s.replace('return a.exec();',r'''
    QTimer::singleShot(1500, &a, [&] {
        std::ofstream out(std::getenv("AP_GUI_LOG"));
        auto stop=[&](int rc){out<<"exit,"<<rc<<std::endl;std::_Exit(rc);};
        PulseLibNeuronLearnerComponentControllerWidget panel(nullptr,&AppCore.application);
        UComponentGuiContext ctx{"Subject","NNeuronLearner",0};
        panel.setComponentContext(ctx);
        QCheckBox *toggle=nullptr;
        QPushButton *button=nullptr;
        for(auto c:panel.findChildren<QCheckBox*>())
            if(c->text().startsWith("Use auto preset")) toggle=c;
        for(auto b:panel.findChildren<QPushButton*>())
            if(b->text()=="Rebuild structure") button=b;
        if(!toggle || !button) stop(2);
        for(int step=0;step<4;++step) {
            const bool enabled=step!=1;
            if(step==1 || step==2) toggle->click();
            if(step>0) button->click();
            auto model=RDK::GetModelLock<RDK::UContainer>(0);
            if(!model) stop(3);
            auto learner=RDK::dynamic_pointer_cast<NMSDK::NNeuronLearner>(
                model->GetComponentL("Subject",true));
            if(!learner || learner->DendriteLength.size()!=5) stop(4);
            out<<step<<","<<toggle->isChecked()<<","<<learner->UseAutoPreset.GetData()
               <<","<<learner->DendriteLength[1]<<","<<learner->NumSynapse[1]<<std::endl;
            if(toggle->isChecked()!=enabled || learner->UseAutoPreset.GetData()!=enabled ||
               learner->DendriteLength[1]!=(enabled?7:1) || learner->NumSynapse[1]!=(enabled?6:1)) stop(5);
        }
        stop(0);
    });
    return a.exec();''')
s='#include <fstream>\n#include "GUI/Qt/PulseLibNeuronLearnerComponentControllerWidget.h"\n#include "Core/NNeuronLearner.h"\n'+s
Path('APWidget.cpp').write_text(s,encoding='utf8')
n=Path('build.ninja').read_text(encoding='utf8')
edges=[e for e in n.split('\n\n') if re.search(r'^build (?:.*NeuroModeler.dir\\main.cpp.obj|runtime\\Release\\NeuroModeler.exe): ',e,re.M)]
assert len(edges)==2
e='\n\n'.join('build '+z.split('\nbuild ')[-1].removeprefix('build ') for z in edges)
e=re.sub(r' \|\| [^\n]+','',e)
e=re.sub(r'  POST_BUILD = .*','  POST_BUILD = cd .',e)
e=e.replace('  INCLUDES = ',f'  INCLUDES = -I"{source.parent}" -I"{root}/Libraries/Nmsdk-PulseLib" ')
e=e.replace('NeuroModeler.exe','APWidget.exe').replace('main.cpp.obj','APWidget.cpp.obj').replace(str(source).replace(':','$:'),'APWidget.cpp')
assert ' APWidget.cpp' in e
Path('widget.ninja').write_text('include CMakeFiles/rules.ninja\n'+e+'\n',encoding='utf8')

