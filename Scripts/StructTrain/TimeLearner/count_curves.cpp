// Counts are restricted to the construction of the initial PacketFit proposal.
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <iostream>
#include <map>
#include <string>
#include <vector>
#include <cstdio>
struct CountWork {long long calls=0,ticks=0,sections=0;};
static std::map<std::string,CountWork> work;
void account(const char* type,long long ticks,long long nodes=0) {
    auto& x=work[type];
    ++x.calls;
    x.ticks+=ticks;
    x.sections+=ticks*nodes;
}
#include "PacketFit.h"
int main() {
    using namespace NMSDK::TimeLearner;
    ShortPacket::Packet t;
    std::string name;
    int family;
    while(std::cin>>name>>family) {
        for(int& i:t)ShortPacket::check(bool(std::cin>>i),"ticks");
        ShortPacket::check(ShortPacket::valid(t),"target");
        work.clear();
        bool axon=name.at(0)=='A';
        QJsonObject data,details;
        try {
            data["fit"]=family ? PacketFit::trainBaseline(axon,t,family) :
                PacketFit::train(axon?"stem":"branch",t,nullptr,true);
        } catch(const std::invalid_argument& e) {data["error"]=e.what();}
        for(const auto& [label,r]:work)
            details[QString::fromStdString(label)]=QJsonArray{qint64(r.calls),qint64(r.ticks),qint64(r.sections)};
        data["counts"]=details;
        data["method"]=QString::fromStdString(name);
        std::cout<<QJsonDocument(data).toJson(QJsonDocument::Compact).toStdString()<<"\n";
    }
}