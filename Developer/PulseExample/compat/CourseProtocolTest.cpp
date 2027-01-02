#include "CourseProtocol.h"
#include <cstdio>

using namespace NMSDK::portal::course;
#define CHECK(test) do { if (!(test)) { std::fprintf(stderr,"Failed at %d: %s\n",__LINE__,#test); return 1; } } while(false)

int main() {
    const QString engine(64,'a');
    const QString key="8ed95c25-a039-433c-9187-67bb87d6b0f3";
    const auto requestBody=request(key,"31","151",engine);
    const auto read=request(key,"31","151",engine,true);
    const auto check=[&](const QJsonObject& body){return validate(body,"31","151",engine);};
    CHECK(example().size()==5);
    CHECK(check(requestBody).isEmpty() && check(read).isEmpty());
    auto wrong=requestBody;
    for (const auto& k : requestBody.keys()) {
        auto missing=requestBody;
        missing.remove(k);
        CHECK(!check(missing).isEmpty());
    }
    for (const auto* name : {"path","arguments","commandLine","program","files","code","snapshot"}) {
        auto extra=requestBody;
        extra.insert(name,"ignored");
        CHECK(!check(extra).isEmpty());
    }
    for (const auto& k : requestBody["parameters"].toObject().keys()) {
        auto params=requestBody["parameters"].toObject();
        params[k]=params[k].toDouble()+1;
        wrong["parameters"]=params;
        CHECK(!check(wrong).isEmpty());
        params[k]=QString::number(requestBody["parameters"].toObject()[k].toDouble());
        wrong["parameters"]=params;
        CHECK(!check(wrong).isEmpty());
    }
    wrong=requestBody;
    for (const auto& version : QJsonArray{0,2,"1",true}) {
        wrong["version"]=version;
        CHECK(check(wrong)=="unsupported_version");
        CHECK(!validResponse(wrong,refusal(key,"unsupported_version")));
    }
    wrong=requestBody;
    wrong["command"]="00000000-0000-0000-0000-000000000000";
    CHECK(check(wrong)=="invalid_request");
    wrong=requestBody;
    wrong["action"]="unrelated";
    CHECK(check(wrong)=="invalid_request");
    wrong=requestBody;
    wrong["projectSha256"]=QString(64,'c');
    CHECK(check(wrong)=="project_changed");
    CHECK(!validResponse(request(key,"31","0",engine),refusal(key,"wrong_recipient")));
    CHECK(!validResponse(request(key,"1","2","xx"),refusal(key,"engine_changed")));
    CHECK(validate(requestBody,"32","151",engine)=="wrong_recipient");
    CHECK(validate(requestBody,"31","152",engine)=="wrong_recipient");
    CHECK(validate(requestBody,"31","151",QString(64,'b'))=="engine_changed");
    QByteArray text;
    for (int i=0;i<24;++i)
        text+=QByteArray::number(i)+" "+QByteArray::number(i/1000.)+
            ((i>=2 && i<=4) || (i>=10 && i<=12) || (i>=18 && i<=20) ? " 0.75\n" : " 0\n");
    const auto samples=parse(text);
    CHECK(samples.size()==24);
    const auto result=success(requestBody,samples,"Linux","6.8.1");
    CHECK(validResponse(requestBody,result) && validResponse(read,result));
    wrong=result;
    wrong["version"]=2;
    CHECK(!validResponse(requestBody,wrong));
    CHECK(!validResponse(requestBody,success(requestBody,samples,"Windows","5.14.2")));
    CHECK(!validResponse(requestBody,success(requestBody,samples,"Linux","7.0.0")));
    CHECK(!validResponse(requestBody,success(requestBody,samples,"unknown","5.15.2")));
    for (int i=0;i<24;++i) {
        auto rows=samples;
        rows.removeAt(i);
        CHECK(!validResponse(requestBody,success(requestBody,rows,"Windows","5.15.2")));
        for (int field=0;field<3;++field) {
            rows=samples;
            auto sample=rows.at(i).toArray();
            sample[field]=sample.at(field).toDouble()+1;
            rows[i]=sample;
            CHECK(!validResponse(requestBody,success(requestBody,rows,"Linux","6.8.1")));
        }
    }
    CHECK(parse(text+"24 0.024 0\n").isEmpty());
    CHECK(parse(QByteArray(text).replace("2 0.002 0.75","2 0.001 0.75")).isEmpty());
    CHECK(parse(QByteArray(text).replace("2 0.002 0.75","2 0.002 nan")).isEmpty());
    auto missing=refusal(key,"missing_component");
    CHECK(validResponse(requestBody,missing));
    missing.remove("missing");
    CHECK(!validResponse(requestBody,missing));
    std::puts("CoursePulse protocol and all sample mutations passed");
    return 0;
}
