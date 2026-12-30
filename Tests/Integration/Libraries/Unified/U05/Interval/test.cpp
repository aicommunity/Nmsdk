// U05.16. Separate threshold selection, negative probes and joint path growth.
#include "NProbeReserveLearner.h"
#include "NProbeIntervalLearner.h"
#include "NRelayDeadlineLearner.h"
#include "NIntervalRelayLearner.h"
#include "../WidthExperiment.h"
#include <filesystem>
#include <map>
#include <sstream>

using namespace WidthExperiment;
namespace {
using RangeModel=NProbeIntervalLearner;
using Reserve=NProbeReserveLearner;
using Selector=NPathAcceptanceLearner;
using Paths=Selector::Paths;
using Cut=Selector::Cut;
using Dir=Selector::Direction;
using Rule=Selector::Criterion;
using Mask=Selector::Mask;
using State=Selector::State;
using Train=Selector::Train;
using Early=NRelayDeadlineLearner;
using Window=NIntervalRelayLearner;

const std::vector<std::string> signs{"mm","mp","pm","pp"};
const std::vector<std::string> calibration{"00","10","01","20","02"};
const std::vector<std::string> control{"00","40","04","31","13","22","50","05","41","14","32","23","back"};
const std::vector<std::string> arms{"R","JM","JG","JN","JP","T","JT","F","JF"};

Waves sample(int i) {
    static const std::map<int,Series> cycles{
        {37,{126,342,216,443}},{53,{148,350,237,425}},
        {57,{172,411,262,320}},{61,{205,418,305,155}}};
    const int k=(i-1)%4;
    const auto& c=cycles.at(i-k);
    return {Series{20,c[k],520}, Series{60,c[(k+1)%4],520}};
}
std::vector<Trial> stimuli(int i,bool test) {
    const auto w=sample(i);
    std::vector<Trial> rows;
    if (!test) {
        rows={{"center",w},{"quiet",{}},{"lineA",{w[0],{}}},{"lineB",{Series{},w[1]}}};
        for (int j=0;j<2;++j) for (int k=0;k<3;++k) {
            auto copy=w;
            copy[j].erase(copy[j].begin()+k);
            rows.push_back({"drop"+std::to_string(3*j+k+1),copy});
        }
    }
    for (const auto& pattern:(test?control:calibration)) {
        for (const auto& sign:signs) {
            auto copy=w;
            for (int j=0;j<2;++j) {
                copy[j][1]+=sign[j]=='m'?-20:20;
                if (pattern!="back") copy[j][2]+=pattern[j]-'0';
            }
            rows.push_back({pattern+sign,copy});
        }
    }
    check(rows.size()==(test?52:30),"stimulus count");
    if (!test) {
        const int start=i-(i-1)%4;
        for (int j=0;j<4;++j) {
            auto copy=w;
            copy[j/2][1]+=(j%2)?60:-60;
            int x=copy[0][1],y=copy[1][1];
            if (x<41 || x>499 || y<81 || y>499) continue;
            bool far=true;
            for (int q=start;q<start+4;++q) {
                auto center=sample(q);
                if (std::max(std::abs(x-center[0][1]),std::abs(y-center[1][1]))<60) far=false;
            }
            if (far) rows.push_back({"far"+std::to_string(j),copy});
        }
    }
    rows.push_back({"pulse",{Series{20},Series{20}}});
    return rows;
}

Paths readPaths(const std::string& dir) {
    std::ifstream f(dir+"paths.tsv");
    Paths paths(6);
    for(auto& p:paths)
        check(bool(f>>p.address>>p.lag>>p.length>>p.contacts>>p.relays),"path fields");
    f>>std::ws;
    check(f.eof(),"unexpected path data");
    return paths;
}
std::string design(const Paths& paths) {
    std::ostringstream s;
    s<<"U05W1 W 2 12 73 6";
    for (const auto& p:paths)
        s<<' '<<p.address<<' '<<p.lag<<' '<<p.length<<' '<<p.contacts<<' '<<p.relays;
    return s.str();
}

std::pair<std::string,double> choice(std::istream& f,const std::string& arm) {
    std::string name,code,number;
    check(bool(std::getline(f,name,'\t')) && name==arm,"frozen arm "+arm);
    check(bool(std::getline(f,code,'\t')) && (code=="R00" ||
          (arm.size()==2 && arm.front()=='J' && (code=="J01" || code=="J02"))),
          "frozen path "+arm);
    check(bool(std::getline(f,number)),"missing threshold "+arm);
    std::istringstream field(number);
    double threshold;
    check(bool(field>>threshold) && field.peek()==std::char_traits<char>::eof() &&
          threshold>0. && threshold<1.,"frozen threshold "+arm);
    return {code,threshold};
}

void contract() {
    std::istringstream example("R\tR00\t0.0625\nJF\tJ02\t0.125\n");
    check(choice(example,"R")==std::make_pair(std::string("R00"),0.0625) &&
          choice(example,"JF")==std::make_pair(std::string("J02"),0.125),"choice rows");
    const Paths p{{12,10,5,2,20},{73,0,1,1,1}};
    const Cut origin{0.,1.,.75,true};
    RangeModel fit(origin,{.05,.20},0.);
    const std::vector<RangeModel::Peak> peaks{{.1,.60},{.2,.95}};
    auto t=fit.Evaluate(0.,1.,peaks);
    auto f=fit.Evaluate(0.,1.,peaks,{.50,.35});
    check(t.decision.admitted && f.decision.admitted &&
          std::abs(t.decision.threshold-.4)<1.e-12 &&
          std::abs(f.decision.threshold-.525)<1.e-12 &&
          f.decision.lower==0. && f.decision.upper==1.,"negative floor and shared score");
    auto veto=fit.Evaluate(0.,1.,peaks,{.59});
    check(!veto.decision.admitted && fit.Initial(veto).threshold==.75,"empty interval fallback");
    auto early=fit.Evaluate(0.,1.,{{.56,.60},{.01,.95}});
    check(!early.decision.admitted,"pre-window bound");
    check(!fit.Evaluate(.3,.8,peaks).decision.admitted,"zero-width calibration");
    check(RangeModel(origin,{}).Evaluate(0.,1.,{}).decision.threshold==.5,"empty protection");
    reject([&]{fit.Evaluate(0.,1.,{});});
    reject([&]{RangeModel invalid(origin,{-1.});});
    reject([&]{fit.Evaluate(0.,1.,peaks,{std::numeric_limits<double>::quiet_NaN()});});
    reject([&]{fit.Initial(fit.Evaluate(0.,.9,peaks));});
    Selector restart(p,{0},Dir::Joint,Rule::Margin);
    restart.Observe(fit.Initial(veto));
    restart.Observe(veto.decision);
    restart.Observe(t.decision);
    check(restart.Best()==2 && restart.Choice().threshold==t.decision.threshold,"continue after empty");
    const Cut base{0.,.6,.1,true},worse{0.,.6,.09,true},high{0.,.6,.24,true};
    reject([&]{Selector invalid(p,{1},Dir::Dendrite,Rule::Preserve);});
    reject([&]{Selector invalid(p,{0,0},Dir::Axon,Rule::Margin);});
    reject([&]{Selector::Distinct({{{3}}},{{{4,3}}});});
    check(Selector::Distinct({{{3,4},{}}},{{{3,4},{}},{{5},{6}},{{5},{6}},{{5},{}}})==10,
          "whole input pairs and repeated probes");
    Selector guard(p,{0},Dir::Joint,Rule::Preserve);
    reject([&]{guard.UndoStep();});
    guard.Observe(base,7,5);
    check(guard.Protected()==5 && guard.Current()[0].length==4 &&
          guard.Current()[0].relays==21,"first joint step");
    guard.Observe(high,3);
    check(guard.Best()==0 && guard.Lost()==4 && guard.Current()[0].relays==22,"veto and continue");
    guard.Observe({0.,.6,.2,true},5);
    check(guard.Best()==2 && guard.Edits()==3 && guard.Choice().threshold==.2,"second candidate");
    Selector d(p,{0},Dir::Dendrite,Rule::Margin);
    d.Observe(base); d.Observe(worse); d.Observe(high);
    check(d.Best()==2 && d.Current()[0].length==3 && d.Current()[0].relays==20,"temporary loss");
    Selector a(p,{0},Dir::Axon,Rule::Preserve);
    a.Observe(base,3,7); a.Observe(high,7); a.Observe({0.,.6,.24+1.e-11,true},3);
    a.UndoStep();
    check(a.Best()==1 && a.Edits()==3 && a.Current()[0].relays==21 && a.Current()[0].length==5,"tie");
    Selector rollback(p,{0},Dir::Joint,Rule::Preserve);
    rollback.Observe(base,7,7); rollback.Observe(high,4); rollback.Observe(high,2);
    rollback.UndoStep(); rollback.UndoStep();
    check(rollback.Current()==p && rollback.Edits()==6 && rollback.Best()==0,"full rollback");
    Selector none(p,{0},Dir::Axon,Rule::Margin);
    none.Observe({.6,.2,.4,false});
    check(none.Status()==State::Refused && none.Edits()==0,"no admitted anchor");
    reject([&]{none.Choice();});

    using Mode=Reserve::Rule;
    Reserve least(p,{0},Dir::Joint,Mode::Minimum),each(p,{0},Dir::Joint,Mode::PerProbe);
    for (Reserve* model:{&least,&each}) {
        model->Observe(base,7,3,{.02,.08,.05});
        reject([&]{model->Observe(high,3,7,{.03,.04,.05});});
        reject([&]{model->Observe(high,3,3,{.03,.04});});
        reject([&]{model->Observe(high,3,3,{.03,-.01,.05});});
        reject([&]{model->Observe(high,3,3,{.03,.04,std::numeric_limits<double>::quiet_NaN()});});
        model->Observe(high,3,3,{.03,.04,-1.});
        check(model->Protected()==3 && !model->Lost(),"fixed protected inputs");
        check((model->Best()==1)==(model==&least),"minimum versus individual");
        model->Observe({0.,.6,.25,true},3,3,{.01,.1,.1});
        check(!model->ReserveMet(),"weakest reserve reduced");
        while(model->Status()==State::Returning) model->UndoStep();
    }
    check(least.Step()==1 && each.Step()==0 && each.Current()==p,"different rollbacks");
    for (auto mode:{Mode::Minimum,Mode::PerProbe}) {
        Reserve run(p,{0},Dir::Joint,mode);
        run.Observe(base,3,3,{.02,.03});
        run.Observe({0.,.6,.15,true},3,3,{.04,.05});
        run.Observe(high,3,3,{.02-1.e-11,.03});
        check(run.Best()==2 && run.ReserveMet(),"initial reference and tolerance");
        Reserve next(p,{0},Dir::Joint,mode);
        next.Observe(base,3,3,{.02,.03});
        next.Observe(high,2,3,{.04,.05});
        check(next.Best()==0 && next.Lost()==1,"early response disallowed");
        next.Observe(high,3,3,{.02,.03});
        check(next.Best()==2,"continue after rejection");
        Reserve empty(p,{0},Dir::Joint,mode);
        empty.Observe(base,0,1,{-.02});
        empty.Observe(high,0,1,{-.09});
        empty.Observe(high,0,1,{-.09});
        empty.UndoStep();
        check(empty.Best()==1 && !empty.Protected(),"empty protection and exact tie");
        Reserve bad(p,{0},Dir::Joint,mode);
        bad.Observe({.6,.2,.4,false},0,0,{});
        check(bad.Status()==State::Refused && !bad.Edits(),"no accepted reference");
        reject([&]{bad.Choice();});
    }
}

void savePaths(const std::string& dir,const Paths& paths) {
    std::ofstream out(dir+"paths.tsv");
    for (const auto& p:paths)
        out<<p.address<<'\t'<<p.lag<<'\t'<<p.length<<'\t'<<p.contacts<<'\t'<<p.relays<<'\n';
    out.close();
    check(out.good() && readPaths(dir)==paths,"saved paths");
}

Series assigned(const Response& r) {
    Series a;
    check(r.deliveries.size()==6,"six contact trains");
    for (size_t j=0;j<6;++j) {
        const auto& ticks=r.deliveries[j];
        check(ticks.size()==3,"missing event");
        a.push_back(ticks[j%3]);
    }
    return a;
}

Cut calibrate(const std::vector<Response>& rows,int corners) {
    const auto& center=rows.at(0);
    const auto upper=center.peak(520,1021);
    auto lower=std::max(center.peak(0,520),center.peak(1021));
    for (int j=1;j<=9;++j) lower=std::max(lower,rows.at(j).peak());
    NToleranceThresholdLearner c(corners,lower,upper);
    for (int k=0;k<corners;++k) {
        const auto& corner=rows.at(10+k);
        c.ObservePositive(k,corner.peak(520,1021),std::max(corner.peak(0,520),corner.peak(1021)));
    }
    return c.Finish().capped;
}

void direct(int i) {
    Experiment exp(stimuli(i,false),sample(i),"V20","",0.,true);
    exp.grow("V20");
    exp.save();
    std::ofstream trace("center.tsv"),ref("reference.tsv");
    trace<<std::setprecision(17);
    for(int tick:assigned(exp.record(0,1.,trace))) ref<<tick<<'\n';
    trace.close();ref.close();
    check(trace.good() && ref.good(),"reference trace");
}

Series reference(const std::string& dir) {
    std::ifstream in(dir+"reference.tsv");
    Series ref(6);
    for (int& v:ref) check(bool(in>>v),"assigned reference");
    return ref;
}
int offset(const std::string& dir) {
    std::ifstream f(dir+"steps.tsv");
    std::string row;
    int c=-1;
    while(std::getline(f,row)) {
        int n,prev,next,done;
        std::istringstream s(row);
        check(bool(s>>n>>prev>>next>>done) && c<0,"previous trajectory");
        if(done) c=next;
    }
    check(c>=0,"previous shift");
    return c;
}

template<class Model>
void settle(int i,int gain,Model& m) {
    std::ofstream history("steps.tsv"),trace("iterations.tsv");
    trace<<std::setprecision(17);
    do {
        Experiment exp(stimuli(i,false),sample(i),"V20",m.Design(),gain/10.,true);
        const auto before=m.Paths();
        check(exp.paths()==before,"presented geometry");
        const int n=m.Presentations()+1,c=m.Offset();
        const auto trial="iter"+std::to_string(n+100).substr(1);
        auto a=assigned(exp.record(0,1.,trace,"",trial));
        const auto state=m.Observe(a);
        history<<n<<'\t'<<c<<'\t'<<m.Offset()<<'\t'<<int(state==Model::State::Aligned);
        for (auto& p:before) history<<'\t'<<p.relays;
        for (int t:a) history<<'\t'<<t;
        for (auto& p:m.Paths()) history<<'\t'<<p.relays;
        history<<'\n';
    } while (m.Status()==Model::State::Running);
    history.close();trace.close();
    check(history.good() && trace.good() && m.Status()==Model::State::Aligned,"alignment failed");
}

void initial(int i,int gain,const std::string& dir) {
    int code,lo,hi;
    std::ifstream bounds("../../../protocol/bounds.tsv");
    while (bounds>>code>>lo>>hi) {
        if(code!=gain) continue;
        Window m(readPaths(dir),reference(dir),lo,hi,40);
        settle(i,gain,m);
        Experiment exp(stimuli(i,false),sample(i),"V20",m.Design(),gain/10.,true);
        exp.save();
        std::ofstream trace("anchor.tsv"),th("threshold.tsv");
        trace<<std::setprecision(17);
        std::vector<Response> rows;
        for (int k=0;k<14;++k) rows.push_back(exp.record(k,1.,trace));
        const auto cut=calibrate(rows,4);
        check(cut.admitted,"initial calibration");
        th<<std::setprecision(17)<<cut.threshold<<'\t'<<cut.lower<<'\t'<<cut.upper<<'\t'<<cut.threshold<<'\n';
        trace.close();th.close();
        check(trace.good() && th.good(),"initial K2");
        return;
    }
    throw std::runtime_error("missing gain bounds");
}

struct Result {
    Cut cut;
    Mask distinct,timely;
    std::vector<double> excess,negative;
    std::vector<RangeModel::Peak> peaks;
};
double value(const Cut& c) { return c.admitted?c.threshold:1.; }

Result measure(int i,int gain,const Paths& paths,const std::string& tag) {
    check(std::filesystem::create_directory(tag),"candidate directory");
    const auto dir=tag+"/";
    auto inputs=stimuli(i,false);
    const int count=int(inputs.size())-1;
    Experiment exp(std::move(inputs),sample(i),"V20",design(paths),gain/10.,true);
    check(exp.paths()==paths,"active paths");
    savePaths(dir,paths);
    std::ofstream trace(dir+"train.tsv");
    trace<<std::setprecision(17);
    std::vector<Response> rows;
    std::vector<Train> fit,probes;
    for(int k=0;k<30;++k) {
        rows.push_back(exp.record(k,1.,trace));
        const auto& fronts=rows.back().fronts;
        (k<22?fit:probes).push_back({fronts[0],fronts[1]});
    }
    const auto c=calibrate(rows,12);
    Mask timely=0;
    std::vector<double> excess,negative;
    std::vector<RangeModel::Peak> peaks;
    for(int k=0;k<8;++k) {
        peaks.push_back({rows[k+22].peak(0,520),rows[k+22].peak(520,1021)});
        excess.push_back(rows[k+22].peak(520,1021)-value(c));
        const auto& v=rows[k+22].v;
        const auto t=std::find_if(v.begin(),v.end(),[&](double u){return u>=value(c);})-v.begin();
        if(t>=520 && t<=1020) timely|=Mask(1)<<k;
    }
    for(int k=30;k<count;++k) negative.push_back(exp.record(k,1.,trace).peak());
    trace.close();
    check(trace.good() && exp.paths()==paths,"calibration trace");
    return {c,Selector::Distinct(fit,probes),timely,excess,negative,peaks};
}

void train(int i,int gain,const std::string& suffix,const std::string& root) {
    const auto src=root+"/W"+std::to_string(28-gain)+suffix+"/";
    const auto dst=root+"/W"+std::to_string(gain)+suffix+"/";
    const auto ref=reference(root+"/D"+suffix+"/");
    std::ifstream in(src+"threshold.tsv");
    double th;
    check(bool(in>>th>>th>>th>>th) && th>0. && th<1.,"old K2");
    std::ofstream old("old.tsv");
    old<<std::setprecision(17)<<th<<'\n';
    old.close();
    check(old.good(),"old threshold");
    Early m(ref,readPaths(src),offset(src),Early::Rule::PresentationsFirst,0);
    settle(i,gain,m);
    const auto start=m.Paths();
    check(start==readPaths(dst) && m.Offset()==offset(dst),"earliest after transition");
    const auto r=measure(i,gain,start,"R00");
    check(r.cut.admitted,"baseline refused");
    const auto protect=r.timely & r.distinct;
    std::ofstream scores("scores.tsv"),choices("arms.tsv"),cost("cost.tsv");
    scores<<std::setprecision(17)<<"design\tlower\tupper\tthreshold\tadmitted\tdistinct\tprotect\tlost\n";
    choices<<std::setprecision(17)<<"arm\tdesign\tthreshold\nR\tR00\t"<<value(r.cut)<<'\n';
    cost<<"arm\tforward\tundo\tnet\nR\t0\t0\t0\n";
    std::ofstream reserves("reserve.tsv");
    reserves<<std::setprecision(17)<<"design\tp0\tp1\tp2\tp3\tp4\tp5\tp6\tp7\n";
    auto log=[&](const std::string& code,const Result& row) {
        check(row.distinct==r.distinct,"probe signatures");
        reserves<<code;
        for (double v:row.excess) reserves<<'\t'<<v;
        reserves<<'\n';
        const auto& c=row.cut;
        scores<<code<<'\t'<<c.lower<<'\t'<<c.upper<<'\t'<<value(c)<<'\t'
              <<int(c.admitted)<<'\t'<<row.distinct<<'\t'<<protect<<'\t'<<(protect & ~row.timely)<<'\n';
    };
    log("R00",r);
    Selector margin(start,{1,4},Dir::Joint,Rule::Margin);
    Selector guard(start,{1,4},Dir::Joint,Rule::Preserve);
    Reserve minimum(start,{1,4},Dir::Joint,Reserve::Rule::Minimum);
    Reserve each(start,{1,4},Dir::Joint,Reserve::Rule::PerProbe);
    std::vector<double> fixed;
    for(size_t j=0;j<r.excess.size();++j)
        if(protect & (Mask(1)<<j)) fixed.push_back(r.excess[j]);
    RangeModel intervals(r.cut,fixed);
    Selector jointT(start,{1,4},Dir::Joint,Rule::Margin);
    Selector jointF(start,{1,4},Dir::Joint,Rule::Margin);
    Cut initialT{},initialF{};
    std::ofstream limits("interval.tsv");
    limits<<std::setprecision(17)<<"design\trule\tlow\thigh\tthreshold\tvalid\n";
    auto observe=[&](const Result& row,const std::string& code) {
        std::vector<RangeModel::Peak> peaks;
        for(size_t j=0;j<row.peaks.size();++j)
            if(protect & (Mask(1)<<j)) peaks.push_back(row.peaks[j]);
        const auto plain=intervals.Evaluate(row.cut.lower,row.cut.upper,peaks);
        const auto far=intervals.Evaluate(row.cut.lower,row.cut.upper,peaks,row.negative);
        auto apply=[&](const RangeModel::Interval& span,Selector& path,Cut& first,char rule) {
            const auto& c=span.decision;
            limits<<code<<'\t'<<rule<<'\t'<<span.low<<'\t'<<span.high<<'\t'
                  <<value(c)<<'\t'<<int(c.admitted)<<'\n';
            if(code=="R00") {
                first=intervals.Initial(span);
                path.Observe(first);
            } else path.Observe(c);
        };
        apply(plain,jointT,initialT,'T');
        apply(far,jointF,initialF,'F');
        margin.Observe(row.cut);
        guard.Observe(row.cut,row.timely,row.distinct);
        for (auto model:{&minimum,&each}) {
            model->Observe(row.cut,row.timely,row.distinct,row.excess);
            check(model->Protected()==protect && model->Lost()==(protect & ~row.timely),
                  "preservation mask");
        }
    };
    observe(r,"R00");
    for(int step=1;step<=2;++step) {
        check(margin.Step()==step && guard.Step()==step && minimum.Step()==step && each.Step()==step &&
              margin.Current()==guard.Current() && margin.Current()==minimum.Current() &&
              margin.Current()==each.Current() &&
              margin.Current()==jointT.Current() && margin.Current()==jointF.Current() &&
              jointT.Step()==step && jointF.Step()==step,"unpaired exploratory step");
        const auto code="J0"+std::to_string(step);
        const auto row=measure(i,gain,margin.Current(),code);
        observe(row,code);
        log(code,row);
    }
    auto finish=[&](auto& learner,const std::string& arm) {
        const size_t forward=learner.Edits();
        while(learner.Status()==State::Returning) learner.UndoStep();
        const auto code=learner.Step()?"J0"+std::to_string(learner.Step()):"R00";
        check(learner.Status()==State::Selected && learner.Current()==readPaths(code+"/") &&
              learner.Step()==learner.Best() && learner.Edits()<=12,"rollback or budget");
        const size_t undo=learner.Edits()-forward;
        check(undo<=forward,"reverse cost");
        choices<<arm<<'\t'<<code<<'\t'<<learner.Choice().threshold<<'\n';
        cost<<arm<<'\t'<<forward<<'\t'<<undo<<'\t'<<(forward-undo)<<'\n';
    };
    finish(margin,"JM");
    finish(guard,"JG");
    finish(minimum,"JN");
    finish(each,"JP");
    auto fixedPath=[&](char arm,const Cut& c) {
        choices<<arm<<"\tR00\t"<<c.threshold<<'\n';
        cost<<arm<<"\t0\t0\t0\n";
    };
    fixedPath('T',initialT);
    finish(jointT,"JT");
    fixedPath('F',initialF);
    finish(jointF,"JF");
    limits.close();
    check(limits.good(),"interval log");
    reserves.close();
    check(reserves.good(),"probe reserve log");
    scores.close();choices.close();cost.close();
    check(scores.good() && choices.good() && cost.good(),"decision logs");
}

void test(int i,int gain) {
    std::ifstream choices("arms.tsv"),old("old.tsv");
    double previous;
    std::string header;
    check(bool(old>>previous) && previous>0. && previous<1.,"return threshold");
    check(bool(std::getline(choices,header)) && header=="arm\tdesign\tthreshold","arm header");
    std::ofstream trace("test.tsv"),first("first.tsv");
    trace<<std::setprecision(17);
    first<<"arm\tpattern\tcorner\ttick\n";
    std::map<std::pair<std::string,double>,Series> shared;
    for(const auto& arm:arms) {
        const auto row=choice(choices,arm);
        const auto& code=row.first;
        const double threshold=row.second;
        const auto paths=readPaths(code+"/");
        const auto key=design(paths);
        auto it=shared.emplace(std::make_pair(key,threshold),Series{});
        auto& ticks=it.first->second;
        if(it.second) for(bool back:{false,true}) {
            Experiment exp(stimuli(i,true),sample(i),"V20",key,(back?28-gain:gain)/10.,true);
            check(exp.paths()==paths,"frozen paths");
            for(int k=back?48:0;k<(back?52:48);++k) {
                auto r=exp.record(k,back?previous:threshold,trace,arm);
                ticks.push_back(int(std::find(r.out.begin(),r.out.end(),1.)-r.out.begin()));
            }
        }
        check(ticks.size()==52,"corner count");
        for(size_t k=0;k<ticks.size();++k)
            first<<arm<<'\t'<<control[k/4]<<'\t'<<signs[k%4]<<'\t'<<ticks[k]<<'\n';
    }
    choices>>std::ws;
    first.close();trace.close();
    check(choices.eof() && first.good() && trace.good(),"control output");
}
} // namespace

int main(int argc,char** argv) {
    try {
        std::locale::global(std::locale::classic());
        contract();
        if(argc==2 && std::string(argv[1])=="--self-test") {
            std::cout<<"INTERVAL_CONTRACT_PASS\n";
            return 0;
        }
        check(argc==4,"ID base_dir direct|initial|train|test");
        const std::string key=argv[1],root=argv[2],stage=argv[3];
        check(key.size()==3 || key.size()==5,"model ID");
        const auto suffix=key.substr(key.size()-2);
        const int i=std::stoi(suffix),gain=key.size()==5?std::stoi(key.substr(1,2)):0;
        check((i>=37 && i<=40) || (i>=53 && i<=64),"center");
        check(gain==12 || gain==16 || (gain==0 && stage=="direct"),"gain");
        const std::string dest=stage=="test"?"test.tsv":stage=="direct"?"growth.tsv":"steps.tsv";
        check(!std::filesystem::exists(dest),"existing output");
        NmsdkTests::SetPulseLibTestExecutable(argv[0]);
        if(stage=="direct" && key.front()=='D') direct(i);
        else if(stage=="initial" && key.front()=='W') initial(i,gain,root+"/D"+suffix+"/");
        else if(stage=="train" && key.front()=='T') train(i,gain,suffix,root);
        else if(stage=="test" && key.front()=='T') test(i,gain);
        else throw std::invalid_argument("stage");
        NmsdkTests::ShutdownEngineForPulseLibTests();
        std::cout<<"INTERVAL_PASS "<<key<<" "<<stage<<std::endl;
        return 0;
    } catch (const std::exception& e) {
        std::cerr<<"INTERVAL ERROR "<<e.what()<<std::endl;
        return 1;
    }
}
