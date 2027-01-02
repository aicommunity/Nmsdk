#include <QtTest/QtTest>
#include <QApplication>
#include "DeploymentChecks.h"

// This process checks Qt initialization in a deployed tree. A separate
// end-to-end trial must open a project with NeuroModeler itself.
class TestAppStartup : public QObject
{
    Q_OBJECT

private slots:
    void testQApplicationCreation();
    void testPluginPathsAvailable();
    void testAppExecutableExists();
};

void TestAppStartup::testQApplicationCreation()
{
    // QTEST_MAIN has already constructed the one QApplication for this process.
    QVERIFY(qobject_cast<QApplication*>(QCoreApplication::instance()));
    QVERIFY(!QCoreApplication::libraryPaths().isEmpty());
    qInfo() << "Qt" << QLibraryInfo::version().toString() << "platform" << QApplication::platformName();
}

void TestAppStartup::testPluginPathsAvailable()
{
    const auto platform = QApplication::platformName();
    const auto relative = DeploymentChecks::platformPlugin(platform);
    QVERIFY2(!relative.isEmpty(),
             qPrintable(QStringLiteral("Expected a native desktop plugin, got %1").arg(platform)));
    const QDir plugins(QCoreApplication::applicationDirPath() + QStringLiteral("/plugins"));
    const QFileInfo plugin(plugins.filePath(relative));
    QVERIFY2(plugin.isFile(), qPrintable(plugin.filePath()));
    QVERIFY2(DeploymentChecks::moduleLoaded(plugin),
             qPrintable(QStringLiteral("Qt did not load %1").arg(plugin.absoluteFilePath())));
    qInfo() << "Platform module:" << plugin.absoluteFilePath();
}

void TestAppStartup::testAppExecutableExists()
{
    const QFileInfo program(QDir(QCoreApplication::applicationDirPath()),
                            DeploymentChecks::programName());
    QVERIFY2(program.isFile() && program.isExecutable(), qPrintable(program.filePath()));
    qInfo() << program.absoluteFilePath() << program.size() << "bytes";
}

QTEST_MAIN(TestAppStartup)
#include "test_app_startup.moc"
