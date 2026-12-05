#include "AxoneMainEvaluationHost.h"
TEST(AxoneMainHostAdmission,AllowsArchiveAuthority){
    EXPECT_TRUE(NmsdkTests::AxoneMainEvaluationHostAllowed(QStringLiteral("AQUA3060")));
}
TEST(AxoneMainHostAdmission,AllowsMinipc){
    EXPECT_TRUE(NmsdkTests::AxoneMainEvaluationHostAllowed(QStringLiteral("MINIPC")));
}
TEST(AxoneMainHostAdmission,AllowsRyzenPeer){
    EXPECT_TRUE(NmsdkTests::AxoneMainEvaluationHostAllowed(QStringLiteral("RYZEN7-5825U")));
}
TEST(AxoneMainHostAdmission,RejectsUndeclaredNode){
    EXPECT_FALSE(NmsdkTests::AxoneMainEvaluationHostAllowed(QStringLiteral("OTHER")));
}
TEST(AxoneMainHostAdmission,RejectsEmptyHost){
    EXPECT_FALSE(NmsdkTests::AxoneMainEvaluationHostAllowed(QString()));
}
TEST(AxoneMainHostAdmission,RejectsForeignPrefixOrSuffix){
    EXPECT_FALSE(NmsdkTests::AxoneMainEvaluationHostAllowed(QStringLiteral("OTHER-MINIPC")));
    EXPECT_FALSE(NmsdkTests::AxoneMainEvaluationHostAllowed(QStringLiteral("AQUA3060.OTHER")));
}
TEST(AxoneMainHostAdmission,EnvironmentCannotReplaceActualHost){
    const auto actual=NmsdkTests::AxoneMainEvaluationOperatingSystemHost();
    struct Restore {
        const QByteArray old=qgetenv("COMPUTERNAME");
        const bool present=qEnvironmentVariableIsSet("COMPUTERNAME");
        ~Restore(){if(present)qputenv("COMPUTERNAME",old);else qunsetenv("COMPUTERNAME");}
    } restore;
    ASSERT_TRUE(qputenv("COMPUTERNAME",QByteArray("UNDECLARED_ENVIRONMENT_HOST")));
    EXPECT_EQ(NmsdkTests::AxoneMainEvaluationOperatingSystemHost(),actual);
    EXPECT_FALSE(NmsdkTests::AxoneMainEvaluationHostAllowed(QString::fromLocal8Bit(qgetenv("COMPUTERNAME"))));
}
TEST(AxoneMainHostAdmission,ActualProcessRunsOnDeclaredOperatingSystemHost){
    EXPECT_TRUE(NmsdkTests::AxoneMainEvaluationHostAllowed(NmsdkTests::AxoneMainEvaluationOperatingSystemHost()));
    EXPECT_NO_THROW(NmsdkTests::RequireAxoneMainEvaluationHost());
}
