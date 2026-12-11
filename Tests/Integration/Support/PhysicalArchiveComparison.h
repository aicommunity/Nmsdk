#pragma once

#include "../../../Libraries/Nmsdk-PulseLib/Core/TimeLearner/ModelArchive.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/TimeLearner/NativeCompositePrimaryBlob.h"
#include <QJsonArray>
#include <QCryptographicHash>
#include <stdexcept>

namespace NmsdkTests {

// Comparison views are test values only: never import, persist or reseal them.
// Validate the original content digest before separating artifact identity from
// model identity. Keep the entire live graph (including its native XML), metadata
// and every other field. Storage images use the existing production semantic
// fingerprint, as in TimeLearnerModelArchive's telemetry/transfer controls:
// parameter/structure/binding images are not dynamic checkpoints.
inline QJsonObject PhysicalArchiveComparisonView(QJsonObject archive)
{
    const auto digest = archive.take("sha256");
    if(!digest.isString() || digest.toString() != NmsdkTools::CanonicalModelDataSha256(archive))
        throw std::invalid_argument("physical_archive_comparison_digest");
    const int version = archive["schema_version"].toInt();
    if((version != 1 && version != 2) || archive["schema_version"] != QJsonValue(version) ||
       archive["kind"] != QJsonValue("timelearner_model_archive") ||
       archive["encoding"] != QJsonValue(QString("native-xml-and-model-identity-v%1").arg(version)) ||
       archive["dynamic_checkpoint"] != QJsonValue(false) ||
       !archive["graph"].isObject() || !archive["metadata"].isObject() ||
       !archive["class_definitions"].isArray())
        throw std::invalid_argument("physical_archive_comparison_schema");
    archive["class_definitions"] = NmsdkTools::ModelImageDefinitionsFingerprint(
        archive["class_definitions"].toArray());
    return archive;
}

// Test-only equality of primary transport after verifying every exact CSV hash.
// Neither compressed bytes nor a rehashed document can substitute different CSV.
// All record metadata and all other archive fields remain exact. The returned
// view is deliberately not a valid archive and must never be imported/persisted.
inline QJsonObject CompositePrimaryComparisonView(QJsonObject archive)
{
    const auto digest=archive.take("artifact_document_sha256");
    if(!digest.isString() || digest.toString()!=NmsdkTools::CanonicalModelDataSha256(archive) ||
       archive["kind"]!=QJsonValue("timelearner_composite_measurement_archive") ||
       (archive["schema_version"]!=QJsonValue(1) && archive["schema_version"]!=QJsonValue(2)) ||
       !archive["primary_blobs"].isObject())
        throw std::invalid_argument("composite_primary_comparison_digest_or_schema");
    const auto blobs=archive["primary_blobs"].toObject();QJsonObject checked;
    for(auto i=blobs.begin();i!=blobs.end();++i) {
        if(!i.value().isObject())throw std::invalid_argument("composite_primary_comparison_blob");
        const auto blob=i.value().toObject();
        const auto size=NMSDK::TimeLearner::NativeCompositePrimaryBlobBytes(blob);
        const auto raw=NMSDK::TimeLearner::DecodeNativeCompositePrimaryBlob(blob,size);
        if(QString::fromLatin1(QCryptographicHash::hash(raw,QCryptographicHash::Sha256).toHex())!=i.key())
            throw std::invalid_argument("composite_primary_comparison_plaintext_sha");
        checked[i.key()]=QJsonObject{{"bytes",double(size)},{"verified_plaintext_sha256",i.key()}};
    }
    archive["primary_blobs"]=checked;return archive;
}

// Controller state, certificates, references, dataset snapshots and provenance
// remain exact. Physical storage images use the contract above; lossless CSV
// transports use verified plaintext identity. Original package/archive integrity
// digests are checked before either test-only projection.
inline QJsonObject LearnedStateComparisonView(QJsonObject package)
{
    const auto digest = package.take("sha256");
    if(!digest.isString() || digest.toString() != NmsdkTools::CanonicalModelDataSha256(package))
        throw std::invalid_argument("learned_state_comparison_digest");
    const int version = package["schema_version"].toInt();
    if((version != 5 && version != 6 && version != 7) || package["schema_version"] != QJsonValue(version) ||
       package["dynamic_checkpoint"] != QJsonValue(false) || !package["neuron"].isObject() ||
       (version == 7 && !package["recovery_ledger"].isObject()))
        throw std::invalid_argument("learned_state_comparison_schema");
    package["neuron"] = PhysicalArchiveComparisonView(package["neuron"].toObject());
    package["measurement_archive"] = CompositePrimaryComparisonView(package["measurement_archive"].toObject());
    return package;
}

}
