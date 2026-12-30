#include "NPresentedPatternLearner.h"

using Model=NMSDK::NPresentedPatternLearner;

// Each buffer has an explicit size. All exceptions stay inside C++.
extern "C" {
Model* open_pattern(int n, const int* ids, const int* ticks) {
    if (n<=0 || !ids || !ticks) return nullptr;
    try {
        std::map<int,Model::Train> input;
        for (int i=0; i<n; ++i) input[ids[i]].push_back(ticks[i]);
        return new Model(input);
    } catch (...) { return nullptr; }
}

int export_paths(const Model* model, int n, int* values) {
    if (!model || !values || n<=0 || static_cast<std::size_t>(n)!=model->Paths().size()) return -1;
    for (const auto& path:model->Paths()) {
        *values++=path.address;
        *values++=static_cast<int>(path.ordinal);
        *values++=path.delay;
    }
    return model->Reference();
}

int present(Model* model, int n, const int* sizes, int length, const int* ticks) {
    if (!model || !sizes || !ticks || n<=0 || length<=0 ||
        static_cast<std::size_t>(n)!=model->Paths().size()) return -1;
    try {
        std::vector<Model::Train> trains;
        for (int i=0; i<n; ++i) {
            if (sizes[i]<=0 || sizes[i]>length) return -1;
            trains.emplace_back(ticks,ticks+sizes[i]);
            ticks+=sizes[i];
            length-=sizes[i];
        }
        return length ? -1 : static_cast<int>(model->Observe(trains));
    } catch (...) { return -1; }
}

void close_pattern(Model* model) { delete model; }
}
