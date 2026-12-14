#include "IntervalScale.h"
#include <QTemporaryDir>
#include <cstdio>

#define CHECK(expr) do { if (!(expr)) { std::fprintf(stderr, "Line %d: %s\n", __LINE__, #expr); return 1; } } while (false)

int main(int argc, char** argv)
{
    CHECK(argc==2);
    const QByteArray matrix = "<InputPattern Rows=\"2\" Type=\"MDMatrix&lt;double&gt;\" Cols=\"2\">"
                              "\r\n\t1,25e-13\t7\r\n-0.125 8</InputPattern>";
    const auto section = [](QByteArray name, QByteArray body) {
        return "<"+name+" Class=\"N"+name+"\"><Parameters>"+body+"</Parameters></"+name+">";
    };
    const QByteArray learner = section("NeuronLearner",matrix);
    const QByteArray trainer = section("NeuronTrainer",matrix);
    const QByteArray start = "\xEF\xBB\xBF<SaveProperties>\r\n<Model><Components><!--\xCA\xEE-->";
    const QByteArray end = "</Components></Model></SaveProperties>";
    const QByteArray input = start+learner+trainer+end;
    QByteArray result;
    CHECK(IntervalTuner::scaleDocument(input,2.,result));
    CHECK(result==QByteArray(input).replace("1,25e-13","2.5e-13").replace("-0.125","-0.25"));
    CHECK(IntervalTuner::scaleDocument(input,1.,result) && result==input);
    CHECK(!IntervalTuner::scaleDocument(input,0.,result));
    CHECK(!IntervalTuner::scaleDocument(start+learner+end,2.,result));
    CHECK(!IntervalTuner::scaleDocument(start+learner+trainer+trainer+end,2.,result));
    CHECK(!IntervalTuner::scaleDocument(input+"<",2.,result));
    for (const char* bad : {"1e309","2junk","1,5.2","nan","inf","1e308","","2 3"}) {
        const auto malformed = start+learner+QByteArray(trainer).replace("-0.125",bad)+end;
        CHECK(!IntervalTuner::scaleDocument(malformed,2.,result));
        CHECK(result==input);
    }
    CHECK(!IntervalTuner::scaleDocument(QByteArray(input).replace(" 8<"," bad<"),2.,result));
    CHECK(!IntervalTuner::scaleDocument(QByteArray(input).replace("Rows=\"2\"","Rows=\"-1\""),2.,result));
    CHECK(!IntervalTuner::scaleDocument(QByteArray(input).replace("1,25e-13","5e-324"),0.25,result));
    QTemporaryDir tmp("interval-scale-XXXXXX");
    CHECK(tmp.isValid());
    const QString path=tmp.filePath("Parameters_00.xml");
    QFile original(QString::fromLocal8Bit(argv[1]));
    CHECK(original.open(QIODevice::ReadOnly));
    const auto contents=original.readAll();
    const auto readBack=[&]() {
        QFile f(path);
        if (!f.open(QIODevice::ReadOnly)) return QByteArray();
        return f.readAll();
    };
    CHECK(QFile::copy(original.fileName(),path));
    CHECK(IntervalTuner::scaleFile(path,2.));
    const auto scaled=readBack();
    CHECK(scaled!=contents);
    CHECK(IntervalTuner::scaleFile(path,.5));
    QByteArray restored;
    CHECK(IntervalTuner::scaleDocument(contents,2.,restored) && restored==scaled);
    CHECK(readBack()==contents);
    QFile file(path);
    CHECK(file.open(QIODevice::WriteOnly|QIODevice::Truncate));
    const QByteArray broken=start+learner+QByteArray(trainer).replace("-0.125","7junk")+end;
    CHECK(file.write(broken)==broken.size());
    file.close();
    CHECK(!IntervalTuner::scaleFile(path,1.5));
    CHECK(readBack()==broken);
    return 0;
}
