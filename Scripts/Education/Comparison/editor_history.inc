#include <gtest/gtest.h>
#include "rdk.h"
#include <QString>
#include <iomanip>
#include <locale>
#include <type_traits>
using namespace RDK;

// FORMATTER

class EditorCell : public UNet {
public:
    UProperty<MDMatrix<double>,EditorCell,ptPubParameter> D{"D",this};
    UProperty<MDMatrix<float>,EditorCell,ptPubParameter> F{"F",this};
    UProperty<MDMatrix<int>,EditorCell,ptPubParameter> I{"I",this};
};

struct Comma : std::numpunct<char> {
    char do_decimal_point() const override { return ','; }
};
struct RestoreLocale {
    std::locale saved;
    ~RestoreLocale() { std::locale::global(saved); }
};

template<class T, class Field>
void roundTrip(EditorCell& cell, Field& field, const char* name, bool invalid) {
    MDMatrix<T> original(2,2);
    if constexpr(std::is_integral_v<T>) {
        original(0,0)=2147483647; original(0,1)=-2147483647;
        original(1,0)=0; original(1,1)=17;
    } else {
        original(0,0)=T(1.e-9); original(0,1)=std::nextafter(T(.01),T(1));
        original(1,0)=T(-.12345678912345678); original(1,1)=T(1.234567890123456e14);
    }
    field=original;
    for(int pass=0;pass<3;++pass) {
        std::string text;
        cell.GetPropertyValue(name,text);
        QString raw=QString::fromLocal8Bit(NormalizeMatrixPropertyText(text).c_str());
#ifdef PRECISE_WIDGET
        if constexpr(std::is_same_v<T,double> || std::is_same_v<T,int>) {
            auto property=cell.FindProperty(name);
            ASSERT_TRUE(property);
            ASSERT_TRUE(property->GetLanguageType()==typeid(MDMatrix<T>));
            auto precise=formatNumericMatrix<T>(*property);
            ASSERT_FALSE(precise.isNull());
            raw=precise;
        }
#endif
        ASSERT_FALSE(raw.isEmpty());
        if(invalid) raw=QStringLiteral("8 9\n10 error");
        cell.SetPropertyValue(name,NormalizeMatrixPropertyText(raw.toLocal8Bit().constData()));
        ASSERT_EQ(field->GetRows(),2);
        ASSERT_EQ(field->GetCols(),2);
        for(int i=0;i<2;++i) for(int j=0;j<2;++j)
            ASSERT_EQ((*field)(i,j),original(i,j))<<pass<<" "<<i<<" "<<j<<" "<<raw.toStdString();
    }
}

#define TEST_FIELD(type,name) \
TEST(Editor, name##Point) { EditorCell cell; roundTrip<type>(cell,cell.name,#name,false); } \
TEST(Editor, name##Comma) { RestoreLocale guard; std::locale::global(std::locale(std::locale::classic(),new Comma)); \
    EditorCell cell; roundTrip<type>(cell,cell.name,#name,false); } \
TEST(Editor, name##BadLast) { EditorCell cell; roundTrip<type>(cell,cell.name,#name,true); }
TEST_FIELD(double,D)
TEST_FIELD(float,F)
TEST_FIELD(int,I)
#include "Core/Serialize/USerStorageXML.cpp"
#include "Core/Serialize/UXMLStdSerialize.cpp"
