// A controlled test fixture for the observer and table, not a model run or a diary entry.
#include "../../../Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining/IrisPractice.h"
#include <QApplication>
#include <QFile>
#include <QTest>
#include <algorithm>
#include <array>
#include <cstdio>
#include <stdexcept>

using NMSDK::structural::ui::IrisPractice;

#define REQUIRE(test) do { if(!(test)) throw std::runtime_error(#test); } while(false)

int main(int argc,char** argv) try {
    REQUIRE(argc==2 && qputenv("QT_QPA_PLATFORM","offscreen"));
    QApplication app(argc,argv);
    REQUIRE(app.platformName()=="offscreen");
    QFile file(app.arguments().at(1));
    REQUIRE(file.open(QIODevice::ReadOnly));
    QJsonObject card;
    const auto projects=QJsonDocument::fromJson(file.readAll()).object().value("projects").toArray();
    for(const auto& item:projects)if(item.toObject().value("name")=="Iris2022")card=item.toObject();
    const auto source=card.value("recorded").toArray();
    REQUIRE(source.size()==14);
    QJsonArray stages;
    for(int i=0;i<6;++i) {
        const auto row=source.at(i).toObject();
        const auto text=row.value("bits").toString();
        REQUIRE(text.size()==150);
        QJsonArray bits;
        int fp=0,fn=0;
        for(int j=0;j<150;++j) {
            const int bit=text.at(j).digitValue();
            REQUIRE(bit==0 || bit==1);
            bits.append(bit);
            if(j>=50 && j<100)fn+=1-bit;else fp+=bit;
        }
        stages.append(QJsonObject{{"epoch",i+1},{"bits",bits},{"D",row.value("D")},{"S",row.value("S")},
                                  {"51",bits.at(50)},{"61",bits.at(60)},{"fp",fp},{"fn",fn},{"errors",fp+fn}});
    }
    const auto last=stages.last().toObject();
    const auto d=last.value("D").toArray(),s=last.value("S").toArray();
    REQUIRE(last.value("51")==1 && last.value("61")==1 && last.value("errors")==8);
    QTableWidget table(6,17);
    table.setSelectionBehavior(QAbstractItemView::SelectRows);
    table.setEditTriggers(QAbstractItemView::NoEditTriggers);
    QStringList titles;
    for(int i=0;i<17;++i)titles.append(QString::number(i));
    titles[8]="№ 51";titles[9]="№ 61";titles[10]="D";titles[11]="S";
    table.setHorizontalHeaderLabels(titles);
    const auto put=[&](int k,QString text){table.setItem(5,k,new QTableWidgetItem(text));};
    put(0,"6");put(8,"1");put(9,"1");put(10,"11 16 13 14 1");put(11,"21 27 24 25 1");
    put(12,"11 16 13 14 1");put(13,"21 27 24 25 1");put(15,"1");put(16,"1");
    table.resize(780,400);
    table.show();
    table.setFocus();
    app.processEvents();
    IrisPractice observer;
    const QString id="test-only";
    auto observe=[&](int row,int column){observer.inspect(table,row,column,id,stages);};
    QObject::connect(&table,&QTableWidget::cellClicked,&table,observe);
    QObject::connect(&table,&QTableWidget::cellActivated,&table,observe);
    auto select=[&](int col,bool keyboard){
        auto* item=table.item(5,col);
        table.setCurrentItem(item);
        table.scrollToItem(item,QAbstractItemView::PositionAtCenter);
        app.processEvents();
        if(keyboard) QTest::keyClick(&table,Qt::Key_Return);
        else QTest::mouseClick(table.viewport(),Qt::LeftButton,Qt::NoModifier,table.visualItemRect(item).center());
    };
    auto visit=[&](){for(int c:{8,9,10,11})select(c,false);};
    auto empty=[&](){REQUIRE(observer.evidence(id,stages).isEmpty());};
    auto commit=[&](){observer.boundary(id,stages,900,22,52,d,s);};
    visit();empty();
    commit();visit();empty(); // no live start
    observer.begin(card,id);visit();empty(); // no boundary
    for(auto key:{"name","protocol","target","additional","fromUnit","compatibility","limit","stages",
                  "sourceStage","action","files"}){
        auto bad=card;
        bad.insert(key,99);
        observer.begin(bad,id);commit();visit();empty();
    }
    observer.begin(card,id);
    observer.boundary(id,stages,899,22,52,d,s);visit();empty();
    observer.boundary(id,stages,900,21,52,d,s);visit();empty();
    observer.boundary(id,stages,900,22,51,d,s);visit();empty();
    observer.boundary(id,stages,900,22,52,s,d);visit();empty();
    observer.boundary("another",stages,900,22,52,d,s);visit();empty();
    commit();
    for(int c:{12,13,15,16})select(c,false);
    empty();
    table.setColumnHidden(11,true);
    for(int c:{8,9,10})select(c,false);
    table.setColumnHidden(11,false);
    select(11,false);empty();
    put(8,"0");visit();empty();
    put(8,"1");
    auto changed=stages;
    auto first=changed.at(0).toObject();
    first.insert("bits",QJsonArray{1});
    changed[0]=first;
    observer.begin(card,id);
    observer.boundary(id,changed,900,22,52,d,s);
    for(int c:{8,9,10,11}) {
        table.setCurrentCell(5,c);
        observer.inspect(table,5,c,id,changed);
    }
    REQUIRE(observer.evidence(id,changed).isEmpty());
    std::array<int,4> order={8,9,10,11};
    int cases=0;
    QSet<QString> keys;
    do{
        observer.begin(card,id);commit();empty();
        for(int k=0;k<4;++k) {
            select(order[k],cases==0 || (cases>1 && k%2));
            if(k!=3)empty();
        }
        const auto rows=observer.evidence(id,stages);
        REQUIRE(rows.size()==1 && observer.evidence("another",stages).isEmpty() && observer.evidence(id,changed).isEmpty());
        const auto row=rows.at(0).toObject();
        REQUIRE(row.size()==7 && row["topic"]=="05" && row["action"]=="iris-stage" && row["skill"]=="desktop" &&
                row["interface"]=="window" && row["runKey"].toString().size()==64 &&
                row["proofKey"].toString().size()==64 && row["completedAt"].toDouble()>0);
        keys.insert(row["runKey"].toString());
        select(order[0],true);
        REQUIRE(observer.evidence(id,stages)==rows);
        ++cases;
    }while(std::next_permutation(order.begin(),order.end()));
    REQUIRE(cases==24 && keys.size()==24);
    std::printf("PASS Qt %s, 24 table orders, keyboard, mouse, rejected incomplete or unrelated observations\n",qVersion());
    return 0;
} catch(const std::exception& e) {
    std::fprintf(stderr,"FAIL %s\n",e.what());return 2;
}
