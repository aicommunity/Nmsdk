
TEST(XmlPrecision, SignedAndUnsigned64)
{
    USerStorageXML xml;
    ASSERT_TRUE(xml.Create("Property"));
    long long i=0;
    unsigned long long u=0;
    xml.SetNodeText("-9223372036854775808");
    USimpleFromStorage(xml,i);
    EXPECT_EQ(i, std::numeric_limits<long long>::min());
    xml.SetNodeText("18446744073709551615");
    USimpleFromStorage(xml,u);
    EXPECT_EQ(u, std::numeric_limits<unsigned long long>::max());
}

TEST(XmlPrecision, UnsignedDirect)
{
    USerStorageXML xml;
    ASSERT_TRUE(xml.Load("<Model><U>4294967295</U></Model>", "Model"));
    EXPECT_EQ(xml.ReadUnsigned("U",42u),4294967295u);
    EXPECT_EQ(xml.ReadUnsigned("U",0,42u),4294967295u);
    EXPECT_EQ(xml.ReadUnsigned(0,42u),4294967295u);
}

TEST(XmlPrecision, CursorMutation)
{
    USerStorageXML xml;
    ASSERT_TRUE(xml.Load("<M><A id=\"1\" k=\"2\">x</A><A id=\"3\">y</A></M>", "M"));
    ASSERT_TRUE(xml.SelectNode("A",0));
    EXPECT_EQ(xml.GetNodeAttribute("id"),"1");
    EXPECT_EQ(xml.GetNodeText(),"x");
    xml.SetNodeAttribute("k","4");
    EXPECT_EQ(xml.GetNodeAttribute("k"),"4");
    xml.SetNodeText("z");
    EXPECT_EQ(xml.GetNodeText(),"z");
    xml.SelectUp();
    ASSERT_TRUE(xml.SelectNode("A",1));
    EXPECT_EQ(xml.GetNodeAttribute("id"),"3");
    EXPECT_EQ(xml.GetNodeText(),"y");
}

TEST(XmlPrecision, FixedVector)
{
    USerStorageXML xml;
    ASSERT_TRUE(xml.Create("Value"));
    MVector<double,2> v,w;
    v.Data[0][0]=1.2345678901234567;
    v.Data[1][0]=-1.2345678901234567e-21;
    xml << v;
    xml >> w;
    EXPECT_EQ(w.Data[0][0],v.Data[0][0]);
    EXPECT_EQ(w.Data[1][0],v.Data[1][0]);
}

TEST(XmlPrecision, DynamicVector)
{
    USerStorageXML xml;
    ASSERT_TRUE(xml.Create("Value"));
    MDVector<double> v(2),w;
    v(0)=1.2345678901234567;
    v(1)=-1.2345678901234567e-21;
    xml << v;
    xml >> w;
    ASSERT_EQ(w.GetRows(),2);
    EXPECT_EQ(w(0),v(0));
    EXPECT_EQ(w(1),v(1));
}

TEST(XmlPrecision, FixedMatrix)
{
    USerStorageXML xml;
    ASSERT_TRUE(xml.Create("Value"));
    MMatrix<double,1,2> v,w;
    v.Data[0][0]=1.2345678901234567;
    v.Data[0][1]=-1.2345678901234567e-21;
    xml << v;
    xml >> w;
    EXPECT_EQ(w.Data[0][0],v.Data[0][0]);
    EXPECT_EQ(w.Data[0][1],v.Data[0][1]);
}

TEST(XmlPrecision, DynamicMatrix)
{
    USerStorageXML xml;
    ASSERT_TRUE(xml.Create("Value"));
    MDMatrix<double> v,w;
    v.Assign(1,2,1.2345678901234567);
    v(0,1)=-1.2345678901234567e-21;
    xml << v;
    xml >> w;
    ASSERT_EQ(w.GetCols(),2);
    EXPECT_EQ(w(0,0),v(0,0));
    EXPECT_EQ(w(0,1),v(0,1));
}

TEST(XmlPrecision, RussianDecimal)
{
    struct NumericLocale {
        std::string name=std::setlocale(LC_NUMERIC,nullptr);
        ~NumericLocale(){std::setlocale(LC_NUMERIC,name.c_str());}
    } initial;
    ASSERT_NE(std::setlocale(LC_NUMERIC,"Russian_Russia.1251"),nullptr);
    ASSERT_STREQ(std::localeconv()->decimal_point,",");
    USerStorageXML xml;
    ASSERT_TRUE(xml.Load("<Cell><TauM>0.01</TauM><Cm>1.0e-9</Cm></Cell>", "Cell"));
    EXPECT_EQ(xml.ReadFloat("TauM",-1.),0.01);
    EXPECT_EQ(xml.ReadFloat("Cm",-1.),1e-9);
    EXPECT_STREQ(std::localeconv()->decimal_point,",");
}
