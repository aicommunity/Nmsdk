#pragma once

#include "../ResearchPortal/Fig5Model.h"
#include "../../Rdk/Core/Application/UApplication.h"

namespace NMSDK::portal {

// Both the console hand-off and in-process calculation require the *live*
// clock and the saved channel configuration to describe the same fixed grid.
inline bool designerFig5(RDK::UApplication& app, FixedFig5Stimulus stimulus)
{
    const auto& config=app.GetProjectConfig();
    if (app.GetNumChannels()!=1 || config.NumChannels!=1 || config.ChannelsConfig.size()!=1)
        return false;
    const auto& channel=config.ChannelsConfig[0];
    QString reason;
    if (config.CalcSourceTimeMode!=0 || channel.DefaultTimeStep!=8000 ||
        channel.GlobalTimeStep!=8000 || !channel.InitAfterLoad || !channel.ResetAfterLoad ||
        channel.CalculationMode!=1 || channel.MinInterstepsInterval!=0 ||
        channel.MaxCalculationModelTime!=0 || !channel.StatesFileName.empty() ||
        channel.UseIndTimeStepFlag || channel.FractionalModelTime ||
        !checkFig5Model(stimulus,reason)) return false;
    {
        const auto environment=RDK::GetEnvironmentLock(0);
        if (!environment || !environment->IsInit() || environment->GetMaxCalcTime()!=0 ||
            environment->GetUseIndTimeStepFlag() || environment->GetTime().GetFractionalModelTime())
            return false;
    }
    const auto model=RDK::GetModelLock(0);
    return model && model->GetTimeStep()==8000;
}

} // namespace NMSDK::portal
