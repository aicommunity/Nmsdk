#include "FileRecording.h"
#include <QJsonDocument>
#include <iostream>
#include <random>
int main(int argc,char** argv){
 using namespace RDK::Recording;if(argc!=3)return 2;
 FileRecording file(QString::fromUtf8(argv[1]),{{"synthetic_scoped_SMB_fault",true}});
 auto& s=file.Session();TraceSchema schema;
 for(int i=0;i<17;++i)schema.channels.append(QJsonObject{{"name",QString::number(i)},{"source","synthetic_fault_fixture"},{"units","raw"}});
 const auto id=s.RegisterStream(schema);s.BeginTrial(id,{{"trial_id","closed-before-fault"}});
 s.AppendSample(id,-0.,std::vector<double>(17,-0.));s.AppendSample(id,.1,std::vector<double>(17,1.));
 s.EndObservation(id,{{"complete",true},{"valid",true},{"reason","fixture_closed"}});file.Flush();
 if(s.Status().invalid)return 3;std::cout<<"READY"<<std::endl;std::string command;std::getline(std::cin,command);if(command!="GO")return 4;
 std::string error;try{
 s.BeginTrial(id,{{"trial_id","after-fault-arm"}});std::mt19937_64 random(39173);std::vector<double> values(17);
 for(unsigned row=0;row<20000&&!s.Status().invalid;++row){for(auto& x:values)x=double(random()>>11)*0x1p-53;s.AppendSample(id,.2+row*.0005,values);}
 if(!s.Status().invalid)s.EndObservation(id,{{"complete",true},{"valid",true},{"reason","fixture_closed"}});
 file.Close({{"execution","completed"}});
 }catch(const std::exception& e){error=e.what();}
 const auto status=s.Status();const bool fail=std::string(argv[2])!="slow"&&std::string(argv[2])!="baseline";
 if(fail?(!status.invalid||error.empty()):(status.invalid||!status.closed||!error.empty()))return 5;
 std::cout<<QJsonDocument(QJsonObject{{"invalid",status.invalid},{"closed",status.closed},{"samples",double(status.samples)},{"observations",double(status.observations)},{"error",QString::fromStdString(error)}}).toJson(QJsonDocument::Compact).constData()<<std::endl;
 return 0;
}
