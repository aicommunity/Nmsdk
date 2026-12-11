// Passive allocation/codec benchmark. Its JSON is NOT a valid training archive.
#include "TimeLearner/NativeCompositeTrainingRecord.h"
#include <QCryptographicHash>
#include <QJsonDocument>
#include <QJsonObject>
#include <QFile>
#include <chrono>
#include <fstream>
#include <iostream>
#include <sstream>
#include <iomanip>
#include <locale>
#include <vector>
using namespace NMSDK::TimeLearner;
namespace {
const auto started=std::chrono::steady_clock::now();
void Stage(const char* stage,std::size_t trials,std::size_t frames,std::size_t bytes=0) {
 std::ifstream status("/proc/self/status");std::string line;QJsonObject memory;
 while(std::getline(status,line))if(line.starts_with("VmRSS:") || line.starts_with("VmHWM:")) {
  std::istringstream input(line);std::string key,unit;double value;input>>key>>value>>unit;
  memory[QString::fromStdString(key)]=value*1024.;
 }
 QJsonObject o{{"stage",stage},{"trials",double(trials)},{"frames",double(frames)},
  {"bytes",double(bytes)},{"seconds",std::chrono::duration<double>(std::chrono::steady_clock::now()-started).count()},
  {"memory",memory},{"scientific_train_calls",0},{"valid_training_archive",false}};
 std::cout<<QJsonDocument(o).toJson(QJsonDocument::Compact).toStdString()<<std::endl;
}
}
int main(int argc,char** argv) {
 try {
  if(argc!=3)throw std::invalid_argument("expected trial_count output_file");
  const auto count=std::stoull(argv[1]);
  if(count!=256 && count!=2048)throw std::invalid_argument("finite_declared_trials_only");
  constexpr std::size_t perTrial=30001;
  std::vector<NativeCompositeRawTrial> history;history.reserve(count);
  for(std::size_t n=0;n<count;++n) {
   NativeCompositeRawTrial raw;auto& s=raw.actual;
   s.runId="passive-memory";s.trialId=s.runId+"/"+std::to_string(n);s.sampleId="sample";
   s.patternHash="pattern";s.modelRevision=std::string(64,'a');
   s.begin=n*2.;s.end=s.begin+1.50005;s.maximumSampleGap=.000051;s.maximumSamples=perTrial;
   s.baseline={0.};s.expectedStimulusIds={"stimulus"};s.windows.push_back({"input",0,s.begin,s.end,"stimulus"});
   raw.prepared.effectiveModelRevision=s.modelRevision;raw.samples.reserve(perTrial);
   for(std::size_t i=0;i<perTrial;++i) {
    NativeProbeSample p;p.time=s.begin+i*.00005;p.stimulus=i==10?1.:0.;
    p.potentials={i*.000001+n*.000000001};p.effectiveModelRevision=s.modelRevision;
    if(i==10)p.newStimuli.push_back({"stimulus",p.time});raw.samples.push_back(p);
   }
   history.push_back(std::move(raw));
   if((n+1)%64==0)Stage("retained",n+1,(n+1)*perTrial);
  }
  auto warmCopy=history;auto secondCopy=history;
  for(std::size_t i=0;i<count;++i)if(!history[i].samples.SharesStorageWith(warmCopy[i].samples) ||
     !history[i].samples.SharesStorageWith(secondCopy[i].samples))throw std::runtime_error("history_copy_not_shared");
  Stage("two_history_copies",count,count*perTrial);
  // Mirror the production primary/base64 payload allocation pattern. Semantic
  // service state is deliberately absent; this does not qualify full export.
  std::vector<QByteArray> primary;primary.reserve(count);QJsonObject blobs;std::size_t total=0;
  for(const auto& raw:history) {
   auto bytes=EncodeCompositeRawPrimary(raw);
   if(primary.empty()) {
    std::ostringstream independent;independent.imbue(std::locale::classic());
    independent<<std::setprecision(17)<<"time,stimulus,soma0\n";
    for(std::size_t i=0;i<perTrial;++i)independent<<raw.actual.begin+i*.00005<<','<<(i==10?1.:0.)<<','<<i*.000001<<'\n';
    if(bytes!=QByteArray::fromStdString(independent.str()))throw std::runtime_error("independent_CSV_mismatch");
   }
   const auto hash=QString::fromLatin1(QCryptographicHash::hash(bytes,QCryptographicHash::Sha256).toHex());
   if(blobs.contains(hash))throw std::runtime_error("benchmark_payload_deduplicated");
   blobs[hash]=QString::fromLatin1(bytes.toBase64());total+=bytes.size();primary.push_back(std::move(bytes));
   if(primary.size()%64==0)Stage("primary_and_base64",primary.size(),primary.size()*perTrial,total);
  }
  const auto encoded=QJsonDocument(QJsonObject{{"kind","passive_raw_payload_memory_benchmark"},{"valid_training_archive",false},{"primary_blobs",blobs}}).toJson(QJsonDocument::Compact);
  Stage("JSON_encoded",count,count*perTrial,encoded.size());
  QFile file(QString::fromLocal8Bit(argv[2]));if(file.exists() || !file.open(QIODevice::WriteOnly))throw std::runtime_error("new_output_required");
  if(file.write(encoded)!=encoded.size() || !file.flush())throw std::runtime_error("payload_write_failed");file.close();
  Stage("completed",count,count*perTrial,encoded.size());return 0;
 }catch(const std::exception& e){std::cerr<<e.what()<<std::endl;return 2;}
}
