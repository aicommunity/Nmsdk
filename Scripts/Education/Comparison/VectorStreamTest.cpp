#include <gtest/gtest.h>
#include <rdk.h>
#include <iomanip>
#include <locale>
#include <sstream>
#include <limits>

namespace {
using RDK::MVector;
struct Comma : std::numpunct<char> {
    char do_decimal_point() const override { return ','; }
};

TEST(VectorLocale, DecimalPointDistinctFromSeparator) {
    const std::locale locale(std::locale::classic(),new Comma);
    std::stringstream s;
    s.imbue(locale);
    MVector<double,3> a(1.25,2.5,-3.75),b(-1.);
    s<<a;
    EXPECT_EQ(s.str(),"{1.25,2.5,-3.75}");
    EXPECT_EQ(s.getloc(),locale);
    s>>b;
    ASSERT_FALSE(s.fail());
    EXPECT_EQ(s.getloc(),locale);
    for(int i=0;i<3;++i) EXPECT_EQ(a(i),b(i));
}
TEST(VectorLocale, FailedExtractionWithExceptions) {
    std::istringstream s("{1.25,2e-8,3e999}");
    s.exceptions(std::ios_base::failbit);
    MVector<double,3> a(-1.);
    EXPECT_THROW(s>>a,std::ios_base::failure);
    for(int i=0;i<3;++i) EXPECT_EQ(a(i),-1.);
}
#ifndef VECTOR_THREE_ONLY
template<unsigned Size> void checkSize() {
    MVector<double,Size> a,b;
    for(unsigned i=0;i<Size;++i) a(i)=((i&1)?-1.:1.)/(i+3.);
    std::stringstream stream;
    stream<<std::setprecision(std::numeric_limits<double>::max_digits10)<<a<<" end";
    stream>>b;
    ASSERT_FALSE(stream.fail());
    EXPECT_EQ(stream.peek(),' ');
    for(unsigned i=0;i<Size;++i) EXPECT_EQ(a(i),b(i));
}
TEST(VectorDimensions, RoundTrip) {
    checkSize<1>(); checkSize<2>(); checkSize<3>(); checkSize<4>(); checkSize<6>();
}
TEST(VectorDimensions, RejectLateError) {
    for(const char *text: {"{1,2,3}","{1,2,3,4e999}","{1,2,3,4x}","{1,2,3,4,5}"}) {
        std::istringstream s(text);
        MVector<double,4> v(-9.);
        s>>v;
        EXPECT_TRUE(s.fail());
        for(int i=0;i<4;++i) EXPECT_EQ(v(i),-9.);
    }
}
TEST(VectorDimensions, UnsignedDomain) {
    for(const char *text: {"{1,-2}","{1,4294967296}"}) {
        MVector<unsigned,2> v(8u);
        std::istringstream s(text);
        s>>v;
        EXPECT_TRUE(s.fail());
        for(int i=0;i<2;++i) EXPECT_EQ(v(i),8u);
    }
}
TEST(VectorDimensions, NumericBytes) {
    MVector<unsigned char,2> a,b;
    a(0)=0; a(1)=255;
    std::stringstream s;
    s<<a;
    EXPECT_EQ(s.str(),"{0,255}");
    s>>b;
    ASSERT_FALSE(s.fail());
    EXPECT_EQ(b(0),0);EXPECT_EQ(b(1),255);
}
#endif
}
