#include <gtest/gtest.h>

#include "../../../Rdk/Deploy/Include/rdk.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/DiscreteStart.h"
#include "../../../Libraries/Nmsdk-PulseLib/Core/NNeuronLearner.h"
#include "../Support/ConsoleLikeInit.h"

#include <algorithm>
#include <cmath>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <locale>
#include <map>
#include <sstream>
#include <string>
#include <vector>

// RefinedSynapseLock and UseDiscreteStart of NNeuronLearner, and the learning
// without them. The component is run as is; the expected structures come from
// earlier NeuroModeler runs and from an independent program (see the data README).
namespace {
using namespace RDK;
using namespace NMSDK;

std::string DataFile(const std::string& name)
{
    std::string path = __FILE__;
    path = path.substr(0, path.find_last_of("/\\"));
    return path + "/../Data/LearnerModes/" + name;
}

std::vector<std::vector<std::string>> Csv(const std::string& name)
{
    std::ifstream in(DataFile(name));
    std::vector<std::vector<std::string>> rows;
    std::string line;
    std::getline(in, line);
    while (std::getline(in, line))
    {
        if (!line.empty() && line.back() == '\r') line.pop_back();
        std::stringstream cells(line);
        rows.emplace_back();
        for (std::string cell; std::getline(cells, cell, ',');) rows.back().push_back(cell);
    }
    return rows;
}

// The engine may install a locale with a decimal comma.
double Number(const std::string& text)
{
    std::istringstream in(text);
    in.imbue(std::locale::classic());
    double value = 0.;
    if (!(in >> value)) ADD_FAILURE() << "Not a number: " << text;
    return value;
}

std::vector<int> Ints(const std::string& text)
{
    std::stringstream in(text);
    std::vector<int> v;
    for (int x; in >> x;) v.push_back(x);
    return v;
}

struct Case
{
    std::string set, key, step;
    int order = 0;
    bool refined = false, discrete = false;
    std::vector<int> d0, s0, d, s;
    int iterations = 0;
    double deviation = 0.;
};

std::ostream& operator<<(std::ostream& out, const Case& c)
{
    return out << c.set << '/' << c.key << '/' << c.step << "/order" << c.order;
}

std::vector<Case> Cases()
{
    // All 13 control patterns and 4 more in every mode take over an hour of processor
    // time; a plain run takes two of them. NMSDK_LEARNER_FULL enables the whole table.
    const bool full = std::getenv("NMSDK_LEARNER_FULL") != nullptr;
    std::vector<Case> cases;
    for (const auto& r : Csv("expected.csv"))
        if (full || r[1] == "111" || r[1] == "115") cases.push_back({r[0], r[1], r[2], std::stoi(r[3]), r[4] == "1", r[5] == "1",
            Ints(r[6]), Ints(r[7]), Ints(r[8]), Ints(r[9]), std::stoi(r[10]), Number(r[11])});
    return cases;
}

MDMatrix<double> Pattern(const std::string& key)
{
    static const auto rows = Csv("patterns.csv");
    MDMatrix<double> pattern;
    pattern.Assign(5, 1, 0.);
    for (const auto& r : rows)
        if (r[0] == key)
        {
            for (int i = 0; i < 5; ++i) pattern(i, 0) = Number(r[i + 1]);
            return pattern;
        }
    ADD_FAILURE() << "No pattern " << key;
    return pattern;
}

// Components created after the model was initialised do not calculate.
void InitTree(const UEPtr<UContainer>& node)
{
    if (!node) return;
    if (!node->IsInit()) node->Init();
    ASSERT_TRUE(node->IsInit()) << node->GetFullName();
    for (int i = 0; i < node->GetNumComponents(); ++i) InitTree(node->GetComponentByIndex(i));
}

class LearnerBench
{
public:
    UEPtr<UEnvironment> environment;
    UEPtr<UStorage> storage;
    UEPtr<UNet> model;
    UEPtr<NNeuronLearner> learner;
    int presentations = 0;                  // of the last Learn()
    std::vector<double> amplitude;          // maxima of the last whole presentation

    void Create()
    {
        const auto& core = NmsdkTests::InitEngineForPulseLibTests();
        storage = core.storage;
        environment = core.environment;
        // The test engine logs every property of every step otherwise.
        if (auto log = environment->GetLogger())
        {
            log->SetDebugMode(false);
            log->SetDebugSysEventsMask(0);
        }
        environment->DestroyModel();
        environment->SetUseIndTimeStepFlag(false);
        ASSERT_TRUE(environment->CreateModel("NModel"));
        model = dynamic_pointer_cast<UNet>(environment->GetModel());
        ASSERT_TRUE(model);
        model->SetGlobalTimeStep(2000);
        environment->SetMinInterstepsInterval(0);
        environment->SetMaxCalcTime(0);
        environment->GetTime().SetTime(ULongTime(0));
        learner = dynamic_pointer_cast<NNeuronLearner>(storage->TakeObject("NNeuronLearner"));
        ASSERT_TRUE(learner);
        learner->Name = "Learner";
        learner->SetEnvironment(environment);
        learner->SetGlobalTimeStep(2000);
        // No Default(): it would also reset the parameters of the stored neuron class.
        UEPtr<UContainer> base = learner;
        ASSERT_NE(ForbiddenId, model->AddComponent(base));
        learner->NumInputDendrite = 5;
    }

    void Destroy()
    {
        learner = nullptr;
        if (model) model->BreakLinks();
        model = nullptr;
        if (environment) environment->DestroyModel();
    }

    void Start()
    {
        model->Build();
        InitTree(model);
        ASSERT_EQ(2000, int(learner->GetTimeStep()));
        ASSERT_TRUE(model->Reset());
        environment->GetTime().SetTime(ULongTime(0));
        ASSERT_TRUE(learner->IsReady());
        ASSERT_DOUBLE_EQ(.2, learner->InputPattern(4, 0));
    }

    // Until the learner lowers IsNeedToTrain; false if it does not.
    bool Learn(int limit)
    {
        std::vector<double> current(5, 0.);
        auto done = learner->CompletedPresentations();   // storage may hand out a used object
        const auto first = done;
        const auto last = done + limit;
        while (learner->IsNeedToTrain.GetData() && done <= last)
        {
            if (!environment->Calculate()) return false;
            for (int i = 0; i < 5; ++i)
                current[i] = std::max(current[i], learner->SomaNeuronAmplitude(i + 1, 0));
            if (learner->CompletedPresentations() != done)
            {
                done = learner->CompletedPresentations();
                presentations = static_cast<int>(done - first);
                amplitude = current;
                current.assign(5, 0.);
            }
        }
        return !learner->IsNeedToTrain.GetData();
    }

    double Deviation() const                // per cent of the calibration branch
    {
        double worst = 0.;
        for (double a : amplitude) worst = std::max(worst, std::fabs(a / amplitude.back() - 1.) * 100.);
        return worst;
    }

    // The graph itself, not the vectors of the learner.
    void ExpectGraph(const std::vector<int>& d, const std::vector<int>& s)
    {
        auto neuron = learner->GetComponentL<NPulseNeuron>("Neuron", true);
        ASSERT_TRUE(neuron);
        for (int i = 0; i < 5; ++i)
        {
            const std::string name = "Dendrite" + std::to_string(i + 1) + "_";
            EXPECT_FALSE(neuron->GetComponentL<NPulseMembrane>(name + std::to_string(d[i] + 1), true));
            for (int j = 1; j <= d[i]; ++j)
            {
                auto segment = neuron->GetComponentL<NPulseMembrane>(name + std::to_string(j), true);
                ASSERT_TRUE(segment) << name << j;
                EXPECT_EQ(j == d[i] ? s[i] : 1, segment->NumExcitatorySynapses.GetData()) << name << j;
                auto channel = segment->GetComponentL<NPulseChannel>("ExcChannel", true);
                ASSERT_TRUE(channel);
                EXPECT_DOUBLE_EQ(1e7, channel->Resistance.GetData());
                EXPECT_DOUBLE_EQ(1e-9, channel->Capacity.GetData());
            }
        }
    }
};

class LearnerModes : public ::testing::Test, public LearnerBench
{
protected:
    void SetUp() override { Create(); }
    void TearDown() override { Destroy(); }
};

class LearnerModesRun : public LearnerModes, public ::testing::WithParamInterface<Case> {};

TEST_P(LearnerModesRun, StructureAndIterations)
{
    const Case& c = GetParam();
    learner->HistoricalCompatibility = c.order;
    learner->SynapseResistanceStep = c.step == "equal" ? 8.6e7 : 1.e9;
    learner->RefinedSynapseLock = c.refined;
    learner->UseDiscreteStart = c.discrete;
    learner->InputPattern = Pattern(c.key);
    if (!c.discrete)
    {
        learner->DendriteLength = c.d0;
        learner->NumSynapse = c.s0;
        if (c.d0 != std::vector<int>(5, 1))   // measured by the calibration branch
            learner->InitialSomaPotential = std::vector<double>(5, 0.015781441626411152);
    }
    Start();
    EXPECT_EQ(c.d0, learner->DendriteLength.GetData());
    EXPECT_EQ(c.s0, learner->NumSynapse.GetData());
    ExpectGraph(c.d0, c.s0);
    ASSERT_TRUE(Learn(150));
    EXPECT_EQ(c.d, learner->DendriteLength.GetData());
    EXPECT_EQ(c.s, learner->NumSynapse.GetData());
    EXPECT_EQ(c.iterations, presentations);
    ExpectGraph(c.d, c.s);
    EXPECT_NEAR(c.deviation, Deviation(), 1e-2);
    if (c.refined && c.step == "mixed") EXPECT_LE(Deviation(), 1.75);
}

INSTANTIATE_TEST_SUITE_P(Reference, LearnerModesRun, ::testing::ValuesIn(Cases()));

TEST(LearnerModesData, ReferenceTotals)
{
    const std::vector<std::string> extra{"115", "118", "123", "137"};
    std::map<std::string, int> count, total;
    for (const auto& r : Csv("expected.csv"))
        if (std::find(extra.begin(), extra.end(), r[1]) == extra.end())
        {
            const auto key = r[0] + "/" + r[2] + "/" + r[3];
            ++count[key];
            total[key] += std::stoi(r[10]);
        }
    for (const auto& k : count) EXPECT_EQ(13, k.second) << k.first;
    EXPECT_EQ(393, total["cold0/mixed/0"]);
    EXPECT_EQ(393, total["refined/mixed/0"]);
    EXPECT_EQ(45, total["discrete/equal/0"]);
    EXPECT_EQ(63, total["discrete/mixed/0"]);
}

TEST_F(LearnerModes, OffByDefault)
{
    EXPECT_FALSE(learner->RefinedSynapseLock.GetData());
    EXPECT_FALSE(learner->UseDiscreteStart.GetData());
}

// A rebuild must keep the learned structure, whatever pattern is shown later.
TEST_F(LearnerModes, RebuildKeepsLearnedStructure)
{
    learner->UseDiscreteStart = true;
    learner->InputPattern = Pattern("45");
    Start();
    const auto start = learner->DendriteLength.GetData();
    ASSERT_TRUE(Learn(150));
    const auto d = learner->DendriteLength.GetData(), s = learner->NumSynapse.GetData();
    ASSERT_TRUE(learner->ForceRebuildStructure());
    EXPECT_EQ(d, learner->DendriteLength.GetData());
    learner->InputPattern = Pattern("61");
    ASSERT_TRUE(learner->ForceRebuildStructure());
    EXPECT_EQ(d, learner->DendriteLength.GetData());
    EXPECT_EQ(s, learner->NumSynapse.GetData());
    ExpectGraph(d, s);
    learner->IsNeedToTrain = true;            // a new pattern to learn: a new start
    ASSERT_TRUE(learner->ForceRebuildStructure());
    EXPECT_NE(d, learner->DendriteLength.GetData());
    EXPECT_NE(start, learner->DendriteLength.GetData());
    ASSERT_TRUE(Learn(150));                  // the rebuilt neuron is calculated and learns
    EXPECT_EQ(Ints("18 22 13 14 1"), learner->DendriteLength.GetData());
    EXPECT_EQ(Ints("29 33 24 25 1"), learner->NumSynapse.GetData());
}

TEST_F(LearnerModes, StartRespectsLimitAndPreset)
{
    learner->UseDiscreteStart = true;
    learner->DendriteLength = std::vector<int>(5, 1);
    learner->MaxDendriteLength = 10;
    learner->InputPattern = Pattern("61");
    Start();
    for (int d : learner->DendriteLength.GetData()) EXPECT_LE(d, 10);
    learner->UseAutoPreset = true;            // the preset changes the membrane and takes precedence
    ASSERT_TRUE(learner->ForceRebuildStructure());
    EXPECT_TRUE(learner->HasAnalyticalSeed());
}

// 51 -> 61 by the native protocol 4: five presentations a stage, then recognition of
// the patterns in input_data.txt. NMSDK_LEARNER_STAGE_INPUT may name a full set; the
// number of recognition errors is then compared as well (objects 51-100 are the class).
class LearnerStages : public LearnerModes, public ::testing::WithParamInterface<int> {};

TEST_P(LearnerStages, SecondPattern)
{
    const std::string folder = ::testing::TempDir() + "LearnerStages" + std::to_string(GetParam()) + "/";
    std::filesystem::create_directories(folder);
    const char* full = std::getenv("NMSDK_LEARNER_STAGE_INPUT");
    {
        std::ofstream input(folder + "input_data.txt");
        if (full) input << std::ifstream(full).rdbuf();
        else input << "0.1 0.1 0.1 0.1 0.2\n";
        ASSERT_TRUE(input.good());
    }
    environment->SetCurrentDataDir(folder);
    learner->HistoricalCompatibility = GetParam();
    learner->InputPattern = Pattern("51");
    learner->AdditionalInputPattern = Pattern("61");
    learner->ExperimentMode = true;
    learner->ExperimentNum = 4;
    Start();
    std::vector<std::vector<std::string>> stages;
    for (const auto& r : Csv("stages.csv"))
        if (std::stoi(r[1]) == GetParam()) stages.push_back(r);
    ASSERT_EQ(14u, stages.size());
    for (size_t e = 0; e <= stages.size(); ++e)
    {
        // Stage 1 of the table is the structure learned for the first pattern.
        const auto budget = 14000000;
        int tick = 0;
        while (learner->IsNeedToTrain.GetData() && learner->ExperimentMode.GetData() && tick++ < budget)
            ASSERT_TRUE(environment->Calculate());
        if (e < stages.size())
        {
            std::cout << "epoch " << learner->FileExperimentEpoch() << " D";
            for (int v : learner->DendriteLength.GetData()) std::cout << ' ' << v;
            std::cout << " S";
            for (int v : learner->NumSynapse.GetData()) std::cout << ' ' << v;
            std::cout << std::endl;
            EXPECT_EQ(Ints(stages[e][2]), learner->DendriteLength.GetData()) << "stage " << stages[e][0];
            EXPECT_EQ(Ints(stages[e][3]), learner->NumSynapse.GetData()) << "stage " << stages[e][0];
        }
        while (!learner->IsNeedToTrain.GetData() && learner->ExperimentMode.GetData() && tick++ < budget)
            ASSERT_TRUE(environment->Calculate());
        if (e < stages.size())
        {
            // Two header lines and the structure, then one answer per pattern.
            std::ifstream output(folder + "output_data" + std::to_string(e + 1) + ".txt");
            std::vector<int> answers;
            for (std::string line; std::getline(output, line);)
                if (line == "0" || line == "1") answers.push_back(line == "1");
            ASSERT_EQ(full ? 150u : 1u, answers.size()) << "stage " << stages[e][0];
            int errors = 0;
            for (size_t i = 0; i < answers.size(); ++i) errors += answers[i] != (i >= 50 && i < 100);
            if (full) EXPECT_EQ(std::stoi(stages[e][4]), errors) << "stage " << stages[e][0];
        }
        if (!learner->ExperimentMode.GetData()) break;
    }
}

INSTANTIATE_TEST_SUITE_P(Compatibility, LearnerStages, ::testing::Values(1, 2));

TEST(DiscreteStart, TableOfTheClassicModel)
{
    discrete_start::Model m;
    m.dendrite = m.soma = {1e7, 1e7, 1e-9};
    m.firstResistance = m.stepResistance = 8.6e7;
    m.secretion = 2.; m.dissociation = 10.; m.pulse = 2;
    m.rate = 2000.; m.window = 1333; m.maxLength = 23;
    ASSERT_TRUE(m.Valid());
    // Report R1, table 2.
    auto equal = discrete_start::Table(m, 23);
    m.stepResistance = 1e9;
    auto mixed = discrete_start::Table(m, 23);
    const int length[] = {2, 5, 10, 15, 20, 23}, few[] = {1, 2, 3, 3, 4, 4}, many[] = {4, 11, 20, 26, 31, 34};
    const double lag[] = {9.5, 37.5, 84.5, 132., 179.5, 208.};
    for (int i = 0; i < 6; ++i)
    {
        EXPECT_EQ(few[i], equal[length[i] - 1].synapses);
        EXPECT_EQ(many[i], mixed[length[i] - 1].synapses);
        EXPECT_NEAR(lag[i], 1000. * equal[length[i] - 1].lag, .51);
        EXPECT_LE(std::fabs(mixed[length[i] - 1].amplitude / mixed[0].amplitude - 1.), .0175);
    }
    // In the reverse order each additional segment adds one step.
    const auto forward = discrete_start::Respond(m, 3, 12);
    m.somaFirst = true;
    const auto reverse = discrete_start::Respond(m, 3, 12);
    for (int n = 0; n < 12; ++n)
    {
        EXPECT_NEAR(forward[n].amplitude, reverse[n].amplitude, 1e-15);
        EXPECT_NEAR(forward[n].tick + n + 1, reverse[n].tick, 1);
    }
    m.window = 0;
    discrete_start::Structure none;
    EXPECT_FALSE(discrete_start::Find(m, {0.}, none));
}
} // namespace
