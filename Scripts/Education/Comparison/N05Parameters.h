#pragma once
#include "../../../Libraries/Nmsdk-PulseLib/Core/Article2022.h"
#include <iostream>
#include <iomanip>
#include <string>
#include <stdexcept>
#include <source_location>
namespace N05 {
using NMSDK::Article2022::Neuron;
using NMSDK::Article2022::Parameters;
inline void require(bool ok,std::source_location where=std::source_location::current()) {
    if(!ok) throw std::runtime_error(std::string(where.file_name())+":"+std::to_string(where.line()));
}

inline Neuron readCell(Parameters *applied=nullptr) {
    Parameters p;
    std::cin >> p.Ns >> p.Nd >> p.Gain >> p.ModelVariant >> p.UseGeneratorInertia
             >> p.GeneratorTimeConstant >> p.PositiveRestPotential >> p.NegativeRestPotential
             >> p.ThresholdOn >> p.ThresholdOff >> p.FeedbackResistance >> p.FeedbackCoefficient
             >> p.SynapseResistance >> p.MembraneResistance >> p.MembraneCapacity
             >> p.SecretionTC >> p.DissociationTC >> p.UseAveragePotential
             >> p.UsePresynapticInhibition >> p.InhibitionCoeff >> p.ZeroInitialChannels;
    double ext, feedback;
    std::cin >> ext >> feedback;
    require(std::cin.good() && feedback>=0);
    if(ext>0.) p.MaskInhibitionCoefficients={ext};
    if(feedback>0.) {
        p.Nsyn=2;
        p.SynapseSites={1,-1};
        p.MaskInhibitionCoefficients.push_back(feedback);
    }
    Neuron cell;
    require(cell.reset(p));
    if(applied) *applied=p;
    return cell;
}
}
