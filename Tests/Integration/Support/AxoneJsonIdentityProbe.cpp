// Standalone Qt-only check of the exact ownership helper used by P6.
// This file is not a neuron test and never constructs a model.
#include "AxoneJsonIdentitySnapshot.h"
#include <QString>
#include <iostream>
#include <stdexcept>

namespace {
const QString tree(64, QLatin1Char('a'));
const QString receiver(64, QLatin1Char('b'));
QJsonObject Identity() {
    return {{QStringLiteral("tree_sha256"), tree}, {QStringLiteral("receiver_sha256"), receiver}};
}
void Need(bool value, const char* reason) { if (!value) throw std::runtime_error(reason); }
NmsdkTests::AxoneJsonIdentitySnapshot Detached() {
    const auto local=Identity();
    return NmsdkTests::AxoneJsonIdentitySnapshot(local);
}
}

int main() {
    try {
        static_assert(std::is_same_v<decltype(Identity()[QStringLiteral("tree_sha256")]), QJsonValueRef>);
        static_assert(std::is_same_v<decltype(Identity().value(QStringLiteral("tree_sha256"))), QJsonValue>);
        const NmsdkTests::AxoneJsonIdentitySnapshot temporary(Identity());
        Need(temporary.treeHash==tree && temporary.receiverHash==receiver,"temporary_snapshot_values");
        auto original=Identity();const NmsdkTests::AxoneJsonIdentitySnapshot copied(original);
        original[QStringLiteral("tree_sha256")]=QStringLiteral("changed");original=QJsonObject{};
        Need(copied.treeHash==tree && copied.identity.value(QStringLiteral("tree_sha256"))==tree,"source_mutation_changed_snapshot");
        const auto detached=Detached();
        Need(detached.treeHash==tree && detached.receiverHash==receiver,"destroyed_owner_changed_snapshot");
        for(int i=0;i<4096;++i) {
            const QJsonObject scratch{{QStringLiteral("tree_sha256"),QString(64,QLatin1Char('x'))},
                                      {QStringLiteral("receiver_sha256"),i}};
            Need(scratch.value(QStringLiteral("receiver_sha256")).toInt()==i,"scratch_value");
        }
        Need(detached.treeHash==tree && copied.receiverHash==receiver,"json_allocation_reused_snapshot");
        const NmsdkTests::AxoneJsonIdentitySnapshot missing(QJsonObject{});
        Need(missing.treeHash.isUndefined() && missing.receiverHash.isUndefined(),"missing_hash_was_fabricated");
        std::cout<<"checks=5; neuron_models=0\n";return 0;
    } catch(const std::exception& error) { std::cerr<<error.what()<<'\n';return 1; }
}
