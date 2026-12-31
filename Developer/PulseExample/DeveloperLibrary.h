#pragma once

#include "NCoursePulse.h"

namespace NMSDK {
class DeveloperLibrary final : public RDK::ULibrary {
public:
    DeveloperLibrary() : ULibrary("DeveloperLibrary", "1.0", GetGlobalVersion()) {}

    void CreateClassSamples(RDK::UStorage*) override {
        auto* sample = new NCoursePulse;
        sample->SetName("CoursePulse");
        sample->Default();
        UploadClass("NCoursePulse", sample);
    }
};
} // namespace NMSDK
