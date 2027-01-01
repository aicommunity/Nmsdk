#include <QtTest/QtTest>
#include <QDirIterator>
#include <QPluginLoader>
#include "DeploymentChecks.h"

class TestPluginLoading : public QObject
{
    Q_OBJECT

private slots:
    void testCriticalPluginsExist();
    void testNoDebugPlugins();
    void testQtVersion();

private:
    const QDir plugins{QCoreApplication::applicationDirPath() + QStringLiteral("/plugins")};
};

void TestPluginLoading::testCriticalPluginsExist()
{
    const auto required = DeploymentChecks::requiredPlugins();
    QVERIFY2(!required.isEmpty(), "Missing platform-specific deployment expectations");
    for (const QString& name : required) {
        const QFileInfo file(plugins.filePath(name));
        QVERIFY2(file.isFile() && !file.isSymLink(), qPrintable(file.filePath()));
        const auto metadata = QPluginLoader(file.absoluteFilePath()).metaData();
        QVERIFY2(!metadata.value(QStringLiteral("IID")).toString().isEmpty(),
                 qPrintable(QStringLiteral("No Qt plugin metadata in %1").arg(file.filePath())));
        qInfo() << name << metadata.value(QStringLiteral("IID")).toString();
    }
}

void TestPluginLoading::testNoDebugPlugins()
{
    QVERIFY2(plugins.exists(), qPrintable(plugins.absolutePath()));
    QDirIterator entries(plugins.absolutePath(), QDir::Files, QDirIterator::Subdirectories);
    while (entries.hasNext()) {
        const auto path = entries.next();
        if (!QLibrary::isLibrary(path))
            continue;
        const auto metadata = QPluginLoader(path).metaData();
        if (!metadata.isEmpty() && !QLibraryInfo::isDebugBuild())
            QVERIFY2(!metadata.value(QStringLiteral("debug")).toBool(), qPrintable(path));
    }
}

void TestPluginLoading::testQtVersion()
{
    const QVersionNumber qt = QLibraryInfo::version();
    qInfo() << "Headers:" << QT_VERSION_STR << "runtime:" << qt.toString();
    QCOMPARE(qt.majorVersion(), QT_VERSION_MAJOR);
    QCOMPARE(qt.minorVersion(), QT_VERSION_MINOR);
}

QTEST_GUILESS_MAIN(TestPluginLoading)
#include "test_plugin_loading.moc"
