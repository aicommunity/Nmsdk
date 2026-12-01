#pragma once

#include <QJsonObject>
#include <QJsonValue>
#include <type_traits>
#include <utility>

namespace NmsdkTests {

// QJsonValueRef returned by a temporary QJsonObject does not own its source.
// Keep both the inspection and its hash values alive independently of a model.
struct AxoneJsonIdentitySnapshot {
    const QJsonObject identity;
    const QJsonValue treeHash;
    const QJsonValue receiverHash;

    explicit AxoneJsonIdentitySnapshot(QJsonObject inspected)
        : identity(std::move(inspected)),
          treeHash(identity.value(QStringLiteral("tree_sha256"))),
          receiverHash(identity.value(QStringLiteral("receiver_sha256"))) {}
};

static_assert(std::is_same_v<decltype(std::declval<AxoneJsonIdentitySnapshot>().treeHash), const QJsonValue>);
static_assert(std::is_same_v<decltype(std::declval<AxoneJsonIdentitySnapshot>().receiverHash), const QJsonValue>);

} // namespace NmsdkTests
