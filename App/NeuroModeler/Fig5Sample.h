#pragma once

#include "../ResearchPortal/Fig5Stimulus.h"
#include "../../Rdk/Deploy/Include/rdk_cpp_initdll.h"
#include <QByteArray>
#include <QtEndian>
#include <array>
#include <cmath>
#include <cstring>
#include <limits>

namespace NMSDK::portal {

// The session supplies the actual model clock read immediately before the step.
// Borrow output matrices only for this sample, while the owner holds the model lock.
template<class Stimulus>
inline bool appendFig5Sample(QByteArray& trace, quint64 tick, const Stimulus& stimulus,
                             QString& error, double start)
{
    static_assert(sizeof(double) == 8 && std::numeric_limits<double>::is_iec559);
    constexpr int width = 9, rowBytes = width * sizeof(double);
    const auto fail = [&](const QString& reason) {
        error = QStringLiteral("Fig5 tick %1: %2").arg(tick).arg(reason);
        return false;
    };
    if (tick >= 3200 || trace.size() != static_cast<int>(tick) * rowBytes)
        return fail(QStringLiteral("Unexpected tick or trace size"));
    if (!std::isfinite(start) || std::abs(start - tick / 8000.) > 1e-12)
        return fail(QStringLiteral("Invalid step start"));
    double previousEnd = 0.;
    if (tick) {
        const auto bits = qFromLittleEndian<quint64>(trace.constData() + trace.size() - rowBytes + 8);
        std::memcpy(&previousEnd, &bits, sizeof(bits));
    }
    if (start != previousEnd)
        return fail(QStringLiteral("Discontinuous model clock"));

    std::array<double, width> sample{start};
    {
        const auto env = RDK::GetEnvironmentLock(0);
        if (!env || !env->IsInit())
            return fail(QStringLiteral("Missing or uninitialized environment"));
        sample[1] = env->GetTime().GetDoubleTime();
    }
    {
        const auto model = RDK::GetModelLock(0);
        if (!model || !model->IsInit() || model->GetTimeStep() != 8000)
            return fail(QStringLiteral("Expected an initialized 8 kHz model"));
        if (sample[1] != model->GetTime().GetDoubleTime() || sample[1] <= start ||
            std::abs(sample[1] - (tick + 1) / 8000.) > 1e-12)
            return fail(QStringLiteral("Invalid step end"));
        const auto read = [&](const char* name, const char* type, int offset, int count) {
            const auto component = model->GetComponentL(name, true);
            if (!component || component->GetCompClassName() != type)
                return fail(QStringLiteral("Unexpected component %1").arg(QString::fromLatin1(name)));
            if (count == 3) {
                const auto* valid = component->AccessPropertyData<bool>("ConfigurationValid");
                if (!valid || !*valid)
                    return fail(QStringLiteral("Invalid configuration of %1").arg(QString::fromLatin1(name)));
            }
            const auto* output = component->AccessPropertyData<RDK::MDMatrix<double>>("Output");
            if (!output || output->GetRows() != 1 || output->GetCols() != count || output->GetSize() != count)
                return fail(QStringLiteral("Unexpected %1.Output dimensions").arg(QString::fromLatin1(name)));
            for (int i = 0; i < count; ++i) sample[offset + i] = (*output)(0, i);
            return true;
        };
        if (!read("CSNM", "NArticleNeuron", 2, 3) || !read("IaF", "NArticleNeuron", 5, 3) ||
            !read("PGenerator", "NPGenerator", 8, 1))
            return false;
    }

    std::array<quint64, width> row{};
    for (int i = 0; i < width; ++i) {
        if (!std::isfinite(sample[i]))
            return fail(QStringLiteral("Non-finite value in column %1").arg(i));
        quint64 bits;
        std::memcpy(&bits, &sample[i], sizeof(bits));
        row[i] = qToLittleEndian(bits);
    }
    if (!stimulus.check(tick, sample[8], error)) return false;
    trace.append(reinterpret_cast<const char*>(row.data()), rowBytes);
    return true;
}

} // namespace NMSDK::portal
