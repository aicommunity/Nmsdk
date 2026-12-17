#pragma once
#include "../../../Libraries/Nmsdk-PulseLib/Core/StructuralTrainingSession.h"
#include <QJsonArray>
#include <QJsonObject>
#include <QJsonDocument>
#include <QFile>
#include <QElapsedTimer>
#include <stdexcept>
#include <iostream>

namespace structural_test
{
using namespace NMSDK::structural;
inline void expect(bool ok,const char* reason)
{
    if(!ok) throw std::runtime_error(reason);
}

inline QJsonArray ints(const std::vector<int>& v)
{
    QJsonArray a;
    for(auto x:v) a.append(x);
    return a;
}
inline QJsonArray values(const Values& v)
{
    QJsonArray a;
    for(auto x:v) a.append(x);
    return a;
}
inline void runToEnd(StructuralTrainingSession& s)
{
    while(s.phase()==Phase::Training || s.phase()==Phase::Checking) s.tick();
    expect(s.phase()==Phase::Complete,"model time limit");
}
inline int probe()
{
    QFile out(qEnvironmentVariable("NMSDK_STRUCTURAL_PROBE"));
    if(!out.open(QIODevice::WriteOnly)) return 11;
    auto log=[&](QJsonObject o) {
        out.write(QJsonDocument(o).toJson(QJsonDocument::Compact)+"\n");
        out.flush();
    };
    try
    {
        auto name=qEnvironmentVariable("NMSDK_SUBJECT","Subject").toStdString();
        StructuralTrainingSession session(0,name);
        if (qEnvironmentVariableIsSet("NMSDK_RESTORE_XML"))
        {
            QFile f(qEnvironmentVariable("NMSDK_RESTORE_XML"));
            expect(f.open(QIODevice::ReadOnly),"read snapshot");
            session.restore(f.readAll().toStdString());
        }
        if(qEnvironmentVariableIsSet("NMSDK_NATIVE_PROTOCOL")){
            int protocol=qEnvironmentVariableIntValue("NMSDK_NATIVE_PROTOCOL");
            const bool pair=protocol==2 || protocol==4;
            session.beginHistorical(protocol,protocol==4?1480.:protocol==5?129.:pair?1456.:101.);
            int answers=0,steps=0;
            while(session.phase()==Phase::Training || session.phase()==Phase::Checking){
                auto event=session.tickHistorical();
                if(event.answer<0 && !event.trained)continue;
                if(event.answer>=0)++answers;
                if(event.trained)++steps;
                log({{"event",event.trained?"train":"answer"},{"epoch",event.epoch},
                     {"answer",event.answer},{"time",session.elapsed()},
                     {"D",ints(event.structure.lengths)},{"S",ints(event.structure.synapses)}});
                if(answers==150*(pair?14:1))break;
            }
            expect(answers==150*(pair?14:1),"Partial epoch");
            if(protocol<=2)expect(steps==(protocol==2?70:0),"Unexpected iteration count");
            else expect(steps>(pair?70:0),"Missing primary training");
            log({{"event","passed"},{"answers",answers},{"iterations",steps}});
            return 0;
        }
        auto view=session.inspect();
        auto config=view.config;
        auto& rows=view.dataset.rows;
        auto initial=session.save();
        log({{"event","initial"},{"prototypes",int(rows.size())},{"inputs",int(rows.at(0).seconds.size())},
             {"links",view.excitatoryLinks},{"inhibitory",view.inhibitoryLinks},{"training",view.training},{"step",config.step},{"threshold",config.threshold},
             {"output",config.outputThreshold},{"resistance",config.resistance},
             {"added",config.addedResistance},{"D",ints(view.structures.at(0).lengths)}});
        auto run=qEnvironmentVariable("NMSDK_PROTOCOL","train");
        auto topology=[&](const SessionView& v){
            if(v.kind!=ModelKind::Multiclass) return;
            int classes=0;
            for(auto& row:v.dataset.rows) classes=std::max(classes,std::stoi(row.label));
            expect(v.excitatoryLinks==int(v.dataset.rows.size()),"incorrect OR inputs");
            expect(v.inhibitoryLinks==(v.config.lateral?classes*(classes-1):0),"incorrect inhibition");
        };
        if(run=="inspect") {topology(view); return 0;}
        if(run=="compatibility"){
            expect(config.compatibility==0 && view.kind==ModelKind::Learner,"legacy XML default");
            for(int mode:{0,2,1,0}){
                TrainingRequest req;
                req.examples=rows;
                req.config=config;
                req.config.compatibility=mode;
                session.begin(req);
                runToEnd(session);
                auto& result=session.result();
                auto g=result.finalStructure;
                log({{"event","profile"},{"mode",mode},{"D",ints(g.lengths)},{"S",ints(g.synapses)},
                    {"steps",int(result.history.size())},{"time",result.seconds}});
                expect(g.lengths==(mode?std::vector<int>{6,11,9,10,1}:std::vector<int>{6,12,9,11,1}),"Iris 51 lengths");
                expect(g.synapses==(mode?std::vector<int>{13,21,18,20,1}:std::vector<int>{13,22,18,21,1}),"Iris 51 synapses");
                expect(result.history.size()==(mode?22:25),"Iris 51 iterations");
                for(int pass=0;pass<3;++pass){
                    session.restore(session.save());
                    auto restored=session.inspect();
                    expect(restored.config.compatibility==mode && !restored.training,"persisted learner profile");
                    expect(restored.structures.front().sameGraph(g),"graph round trip");
                    expect(restored.dataset.rows.front().seconds==rows.front().seconds,"original delays retained");
                    session.present(rows.front(),config.threshold,.6,"verify");
                    runToEnd(session);
                    expect(!session.response().decision().empty(),"recognize primary pattern");
                }
            }
            log({{"event","passed"}});
            return 0;
        }
        if(run=="layout")
        {
            for(int classes:{2,3,10,2})
            {
                TrainingRequest req;
                req.config=config;
                for(int i=0;i<classes;++i)
                {
                    auto row=rows.at(0);
                    row.label=row.id=std::to_string(i+1);
                    row.seconds[0]+=.001*i;
                    req.examples.push_back(row);
                }
                req.config.lateral=classes!=3;
                session.begin(req);
                auto v=session.inspect();
                log({{"classes",classes},{"links",v.excitatoryLinks},{"inhibitory",v.inhibitoryLinks}});
                topology(v);
                session.stop();
            }
            session.restore(initial);
            topology(session.inspect());
            log({{"event","passed"}});
            return 0;
        }
        TrainingRequest request;
        request.config=config;
        request.examples=rows;
        if(run=="preset" || run=="only") {request.initial=Initial::Analytical;request.config.preset=true;}
        if(run=="only") request.train=false;
        if(run=="replay") expect(!view.training,"replay requires trained model");
        else
        {
            QElapsedTimer timer;
            timer.start();
            session.begin(request);
            runToEnd(session);
            auto& data=session.result();
            auto g=data.finalStructure;
            log({{"event","trained"},{"seconds",data.seconds},{"wall_ms",double(timer.elapsed())},
                {"steps",int(data.history.size())},{"effective",data.effective},{"counts",ints(data.counts)},
                {"D",ints(g.lengths)},{"S",ints(g.synapses)},{"D0",ints(data.initial.lengths)},{"S0",ints(data.initial.synapses)}});
            if(request.train) expect(!data.history.empty(),"no training iterations");
            else expect(data.history.empty(),"unexpected training");
        }
        auto trained=session.save();
        auto dump=[&](QString tag,const std::string& contents){
            if(!qEnvironmentVariableIsSet("NMSDK_DUMP_XML")) return;
            QFile xml(qEnvironmentVariable("NMSDK_DUMP_XML")+tag+".xml");
            expect(xml.open(QIODevice::WriteOnly),"write snapshot");
            xml.write(QByteArray::fromStdString(contents));
        };
        dump("trained",trained);
        topology(session.inspect());
        auto structures=session.inspect().structures;
        auto check=[&](const SpikePattern& row,QString event,double threshold) {
            session.present(row,threshold,.6,event.toStdString());
            runToEnd(session);
            const auto& r=session.response();
            QJsonArray train,classes,peaks;
            for(auto& o:r.prototypes) train.append(values(o.rises));
            for(auto& o:r.outputs) {classes.append(values(o.rises));peaks.append(o.peak);}
            log({{"event",event},{"id",QString::fromStdString(row.id)},{"class",QString::fromStdString(row.label)},
                {"seconds",r.seconds},{"threshold",threshold},{"native",ints(r.decision())},
                {"first",ints(r.decision(Rule::First))},{"count",ints(r.decision(Rule::MostSpikes))},
                {"potential",ints(r.decision(Rule::Potential))},{"peaks",peaks},{"outputs",classes},{"prototypes",train}});
            return classes;
        };
        auto match=check(rows.front(),"first",config.threshold);
        QJsonArray alternate;
        if(rows.size()>1)
            alternate=check(rows.back(),"alternate",config.threshold);
        if(run=="restore" || run=="matrix" || run=="subset" || run=="replay")
        {
            session.restore(trained);
            auto restored=session.inspect();
            dump("restored",session.save());
            topology(restored);
            expect(!restored.training && restored.structures.size()==structures.size(),"restore status");
            for(size_t i=0;i<structures.size();++i)
                if(!restored.structures[i].sameGraph(structures[i]))
                {
                    auto& a=structures[i];
                    auto& b=restored.structures[i];
                    log({{"index",int(i)},{"beforeD",ints(a.lengths)},{"afterD",ints(b.lengths)},{"beforeS",ints(a.synapses)},{"afterS",ints(b.synapses)},
                         {"afterStep",restored.config.addedResistance},{"membrane",a.membrane==b.membrane}});
                    for(int j=0;j<int(a.transmission.size());++j)
                        if(a.transmission[j]!=b.transmission.at(j))
                            log({{"branch",j},{"before",values(a.transmission[j])},{"after",values(b.transmission[j])}});
                    expect(false,"reload graph changed");
                }
            expect(match==check(rows.front(),"reload",config.threshold),"reload output changed");
            if(rows.size()>1)
                expect(alternate==check(rows.back(),"alternate-reload",config.threshold),"alternate output changed");
            if(view.kind==ModelKind::Spike && rows.size()>1)
                expect(match!=alternate,"frozen input after replay");
        }
        if(run=="matrix" || run=="holdout")
        {
            if(run=="holdout")
            {
                double selected=qEnvironmentVariable("NMSDK_SELECTED_THRESHOLD").toDouble();
                expect(selected>0,"invalid calibration choice");
                config.threshold=selected;
                session.applyThreshold(selected,config.outputThreshold);
                log({{"event","selected"},{"threshold",selected}});
            }
            if(run=="matrix") for(size_t i=1;i<rows.size();++i) check(rows[i],"train",config.threshold);
            QFile panel(qEnvironmentVariable("NMSDK_PANEL"));
            if(panel.open(QIODevice::ReadOnly))
            {
                auto dataset=QJsonDocument::fromJson(panel.readAll()).object()["dataset"].toArray();
                for(auto item:dataset)
                {
                    auto j=item.toObject();
                    if(run=="holdout" && j["stage"]!="panel") continue;
                    SpikePattern pattern;
                    pattern.id=j["id"].toVariant().toString().toStdString();
                    pattern.label=j["class"].toVariant().toString().toStdString();
                    for(auto t:j["pattern"].toArray()) pattern.seconds.push_back(t.toDouble());
                    check(pattern,j["stage"].toString("panel"),config.threshold);
                    if (j["stage"]=="calibration")
                        for(double v:{.008,.010,.012,.014,.016})
                            check(pattern,"sweep",v);
                }
            }
        }
        if(run=="subset" || (run=="matrix" && rows.size()==13))
        {
            request.selectedRows={0};
            request.examples[0].seconds[0]+=.001;
            session.begin(request);
            runToEnd(session);
            auto changed=session.inspect();
            for(size_t i=1;i<structures.size();++i)
                expect(changed.structures[i].sameGraph(structures[i]),"unselected graph changed");
            log({{"event","replaced"},{"seconds",session.result().seconds}});
            structures=changed.structures;
            request.selectedRows.clear();
            for(int i=0;i<int(rows.size());++i)
                if(rows.at(i).label=="2") request.selectedRows.push_back(i);
            session.begin(request);
            runToEnd(session);
            changed=session.inspect();
            for(size_t i=0;i<structures.size();++i)
                if(rows[i].label!="2") expect(changed.structures[i].sameGraph(structures[i]),"unselected class changed");
            log({{"event","class"},{"seconds",session.result().seconds}});
        }
        if(run=="second2" || run=="second3")
        {
            auto second=rows.front();
            second.id="second";
            second.seconds.at(0)+=.003;
            request.examples.push_back(second);
            request.initial=Initial::Existing;
            request.additional=run=="second2"?2:3;
            session.begin(request);
            runToEnd(session);
            log({{"event","continued"},{"seconds",session.result().seconds}});
            check(rows.front(),"prior",config.threshold);
            check(second,"next",config.threshold);
        }
        if(run=="restore")
        {
            session.restore(initial);
            expect(session.inspect().training==view.training,"undo state");
        }
        log({{"event","passed"}});
        return 0;
    }
    catch (const std::exception& e){log({{"error",QString::fromUtf8(e.what())}});return 12;}
    catch (...){log({{"error","RDK"}});return 13;}
}
}
