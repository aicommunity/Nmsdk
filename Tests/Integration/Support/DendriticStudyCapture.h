#pragma once
#include "TimeLearner/NativeRecognitionTrial.h"
#include "TimeLearner/ModelIdentity.h"
#include <cmath>
#include <functional>
#include <stdexcept>
#include <utility>
#include <vector>

namespace NmsdkTests {
using RDK::MDMatrix;
// Full-context passive measurement for a source + dendritic receiver graph.
// Uses the existing production recognition executor. No Branch solo overlay,
// analogue-to-spike inference, Calculate, clock advance or implicit threshold
// change is performed here. The coordinator prepares source data at the
// explicit before-children boundary and retains imported image lifetimes.
struct DendriticStudySample {
    unsigned tick=0;
    double time=0.,source=0.,ltInput=0.,ltDecision=0.,ltOutput=0.,neuronOutput=0.;
    std::vector<double> somas;
};
class DendriticStudyCapture {
    using Bindings=NMSDK::TimeLearner::NativeProbeBindings;
    Bindings physical;
    NMSDK::TimeLearner::NativeRecognitionTrialExecutor executor;
    NmsdkTools::ModelRevisionObserver revision;
    RDK::UEPtr<NMSDK::NPulseGeneratorTransit> source;
    RDK::UEPtr<NMSDK::NPulseLTZoneCommon> zone;
    NmsdkTools::ModelBoundarySources ports;
    std::function<void(const MDMatrix<double>&)> apply;
    std::function<void(const DendriticStudySample&)> sink;
    double begin=0.;unsigned samples=0;
    static void Need(bool value,const char* reason){if(!value)throw std::runtime_error(reason);}
    static double Scalar(const MDMatrix<double>& value){Need(value.GetSize()==1 && std::isfinite(value(0,0)),"dendritic_study_nonfinite_scalar");return value(0,0);}
    void Context()const{
        Need(physical.owner && physical.owner->GetNumComponents()==2 &&
            physical.owner->GetComponentL<NMSDK::NPulseNeuron>("Neuron",true)==physical.neuron &&
            physical.owner->GetComponentL<NMSDK::NDatasetMatrix>("DatasetMatrix",true)==physical.dataset &&
            physical.dataset->GetComponentL<NMSDK::NPulseGeneratorTransit>("Generator1",true)==source &&
            physical.neuron->GetComponentL<NMSDK::NPulseLTZoneCommon>("LTZone",true)==zone,
            "dendritic_study_context_changed");
        std::vector<RDK::NameT> order;physical.owner->GetComponentsList(order);
        Need(order==std::vector<RDK::NameT>{"DatasetMatrix","Neuron"},"dendritic_study_root_order_changed");
    }
public:
    DendriticStudyCapture(Bindings bindings,std::function<void(const MDMatrix<double>&)> preparePattern):
        physical(std::move(bindings)),apply(std::move(preparePattern)){
        Need(physical.owner && physical.neuron && physical.dataset && physical.inputCount>0 &&
            !physical.somas.empty() && physical.neuron->NumSomaMembraneParts.GetData()==int(physical.somas.size()) && bool(apply),
            "dendritic_study_incomplete_bindings");
        source=physical.dataset->GetComponentL<NMSDK::NPulseGeneratorTransit>("Generator1",true);
        zone=physical.neuron->GetComponentL<NMSDK::NPulseLTZoneCommon>("LTZone",true);Need(source && zone,"dendritic_study_source_or_zone_missing");
        ports={{&source->Output,"burst"}};Context();
    }
    void Queue(NMSDK::TimeLearner::NativeRecognitionTrialRequest request,std::function<void(const DendriticStudySample&)> onSample){
        Need(!executor.Busy() && !executor.HasResult() && request.recordThresholdPotential && bool(onSample),"dendritic_study_explicit_complete_trial_required");
        Context();sink=std::move(onSample);samples=0;begin=physical.owner->GetEnvironment()->GetTime().GetDoubleTime();executor.Queue(std::move(request));
    }
    bool BeforeTick(){
        Context();Need(executor.Busy(),"dendritic_study_no_running_trial");
        executor.BeforeChildren(physical,physical.owner->GetEnvironment()->GetTime().GetDoubleTime(),apply,
            [this](bool full){Context();return revision.Read(physical.neuron.Get(),ports,full).toStdString();});
        return executor.Busy();
    }
    bool AfterTick(){
        Context();if(!executor.Busy())return false;
        DendriticStudySample sample;sample.tick=samples++;sample.time=physical.owner->GetEnvironment()->GetTime().GetDoubleTime();
        Need(std::abs(sample.time-begin-double(sample.tick)/physical.owner->GetTimeStep())<=1e-10,"dendritic_study_clock_discontinuity");
        sample.source=Scalar(source->Output.GetData());sample.ltInput=zone->GetNeuralPotential();sample.ltDecision=zone->Potential.GetData();
        sample.ltOutput=Scalar(zone->Output.GetData());sample.neuronOutput=Scalar(physical.neuron->Output.GetData());
        Need(std::isfinite(sample.ltInput) && std::isfinite(sample.ltDecision),"dendritic_study_nonfinite_potential");
        for(const auto& soma:physical.somas){Need(bool(soma),"dendritic_study_missing_soma");sample.somas.push_back(Scalar(soma->SumPotential.GetData()));}
        // Save the actual frame before the executor closes/stops the one-shot
        // source on the last frame. Its own observation samples the same state.
        sink(sample);executor.AfterChildren(physical,sample.time);return executor.Busy() || executor.HasResult();
    }
    NMSDK::TimeLearner::NativeRecognitionTrialObservation Finish(){
        Need(!executor.Busy() && executor.HasResult(),"dendritic_study_closed_native_observation_required");
        auto result=executor.TakeResult();Need(bool(result),"dendritic_study_missing_native_observation");sink={};return std::move(*result);
    }
    bool Closed()const{return !executor.Busy() && executor.HasResult();}
    void Cancel(const std::string& reason){Need(!reason.empty(),"dendritic_study_cancel_reason_required");executor.Cancel(reason);}
};
}
