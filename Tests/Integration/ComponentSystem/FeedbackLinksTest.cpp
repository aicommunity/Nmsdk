// Regression for an existing two-way link during reconstruction of a pooled model.
#include "rdk.h"

#include <cstdio>
#include <cstdlib>
#include <stdexcept>
#include <string>

namespace {
using namespace RDK;
#define REQUIRE(condition) do { if (!(condition)) { \
    std::fprintf(stderr, "%s:%d: %s\n", __FILE__, __LINE__, #condition); std::exit(1); } } while (false)

struct Node final : UNet {
    UProperty<double, Node, ptInput | ptState> input{"In", this};
    UProperty<double, Node, ptOutput | ptState> output{"Out", this};
    int builds = 0;
    int samples = 0;
    double observed = 0;
    bool fail = false;
    bool throwOnce = false;
    bool linking = false;
    Node* New() override { return new Node; }
    void invalidate() { Ready = false; }
    void BuildLinks() override {
        REQUIRE(!linking); // Stop an unpatched recursive call before it exhausts the stack.
        if (throwOnce) {
            throwOnce = false;
            throw std::runtime_error("injected link exception");
        }
        linking = true;
        UNet::BuildLinks();
        linking = false;
    }
    bool ADefault() override { output = 0.; return true; }
    bool ABuild() override {
        ++builds;
        if (fail) throw std::runtime_error("injected build error");
        return true;
    }
    bool AReset() override { return true; }
    bool ACalculate() override { observed = input.GetData(); ++samples; return true; }
};

using Ptr = UEPtr<Node>;
Ptr take(UEPtr<UStorage> storage)
{
    auto node = dynamic_pointer_cast<Node>(storage->TakeObject("FeedbackNode"));
    REQUIRE(node);
    return node;
}

void connectPorts(Ptr a, Ptr b)
{
    int index = -1;
    REQUIRE(a->Connect(b, "Out", "In", index));
    REQUIRE(index == 0);
}

void transfer(Ptr from, Ptr to, double value)
{
    REQUIRE(from->GetNumActiveOutputs("Out") == 1);
    REQUIRE(to->GetNumActiveInputs("In") == 1);
    REQUIRE(to->input.GetDataSources().size() == 1);
    REQUIRE(to->input.GetDataSources().front() == &from->output);
    from->output = value;
    REQUIRE(to->input.GetData() == value);
}

void both(Ptr a, Ptr b)
{
    for (int i = 1; i <= 3; ++i) {
        transfer(a, b, i + .25);
        transfer(b, a, -i - .5);
    }
}

void pooled(UEPtr<UStorage> storage)
{
    auto a = take(storage), b = take(storage);
    a->Name = "Synapse";
    b->Name = "Trainer";
    REQUIRE(a->AddComponent(b) != ForbiddenId);
    connectPorts(a, b);
    connectPorts(b, a);
    a->Init();
    REQUIRE(a->IsInit() && b->IsInit());
    both(a, b);
    for (int i = 0; i < 3; ++i) {
        const auto seq = a->OperationFailureSequence();
        const int beforeA = a->builds, beforeB = b->builds;
        a->UnInit();
        REQUIRE(!a->IsInit() && !b->IsInit());
        storage->ReturnObject(a);
        auto root = take(storage);
        REQUIRE(root == a);
        REQUIRE(root->GetComponent("Trainer", true).Get() == b.Get());
        root->Init();
        REQUIRE(root->IsInit() && b->IsInit());
        REQUIRE(a->IsReady() && b->IsReady());
        REQUIRE(a->builds > beforeA && b->builds > beforeB);
        both(root, b);
        for (int tick = 1; tick <= 3; ++tick) {
            const auto priorA = a->samples, priorB = b->samples;
            a->output = 10. * i + tick;
            b->output = -10. * i - tick;
            root->Calculate();
            REQUIRE(a->samples == priorA + 1 && b->samples == priorB + 1);
            REQUIRE(a->observed == -10. * i - tick && b->observed == 10. * i + tick);
        }
        REQUIRE(!root->HasOperationFailureSince(seq));
    }
    a->UnInit();
    a->Disconnect(b);
    b->Disconnect(a);
    storage->ReturnObject(a);
}

void reconnect(Ptr a, Ptr b)
{
    both(a, b);
    a->Disconnect(b);
    REQUIRE(a->GetNumActiveOutputs("Out") == 0);
    REQUIRE(b->GetNumActiveInputs("In") == 0);
    REQUIRE(b->input.GetDataSources().empty());
    a->output = 300.;
    REQUIRE(b->input.GetData() != 300.);
    transfer(b, a, -40.);
    int index = -1;
    REQUIRE(!a->Connect(b, "Out", "Missing", index));
    REQUIRE(b->GetNumActiveInputs("In") == 0);
    connectPorts(a, b);
    connectPorts(a, b);
    a->invalidate();
    b->invalidate();
    REQUIRE(a->Build());
    REQUIRE(a->IsReady() && b->IsReady());
    both(a, b);
}

void failures(Ptr a, Ptr b)
{
    auto marker = b->OperationFailureSequence();
    b->fail = true;
    b->invalidate();
    int index = -1;
    REQUIRE(!a->Connect(b, "Out", "In", index));
    REQUIRE(b->HasOperationFailureSince(marker));
    REQUIRE(b->LastOperationFailure().Operation == "Build");
    REQUIRE(!b->IsReady());
    b->fail = false;
    marker = b->OperationFailureSequence();
    connectPorts(a, b);
    REQUIRE(!b->HasOperationFailureSince(marker));
    both(a, b);

    a->throwOnce = true;
    a->invalidate();
    bool threw = false;
    try { a->Build(); } catch (const std::runtime_error&) { threw = true; }
    REQUIRE(threw);
    b->invalidate();
    a->Build();
    REQUIRE(a->IsReady() && b->IsReady());
    both(a, b);
}
} // namespace

int main(int argc, char** argv)
{
    if (argc != 2) return 2;
    const std::string mode(argv[1]);
    UExceptionLogger logger;
    UEPtr<UStorage> storage(new UStorage);
    REQUIRE(storage->SetLogger(&logger));
    REQUIRE(storage->AddClass(new UComponentFactoryMethod(storage,
        +[]() -> UComponent* { return new Node; }, "FeedbackNode"), "FeedbackNode"));
    if (mode == "Pool") pooled(storage);
    else {
        auto a = take(storage), b = take(storage);
        connectPorts(a, b);
        connectPorts(b, a);
        if (mode == "Reconnect") reconnect(a, b);
        else if (mode == "Errors") failures(a, b);
        else if (mode == "PeerError") {
            auto c = take(storage);
            const auto prior = a->OperationFailureSequence();
            const auto priorB = b->OperationFailureSequence();
            a->invalidate();
            b->invalidate();
            b->fail = true;
            int index = -1;
            REQUIRE(!a->Connect(c, "Out", "In", index));
            REQUIRE(a->HasOperationFailureSince(prior));
            REQUIRE(b->HasOperationFailureSince(priorB));
            REQUIRE(!a->IsReady() && !b->IsReady());
            REQUIRE(a->LastOperationFailure().Operation == "Build");
            REQUIRE(a->LastOperationFailure().Reason.find("injected build error") != std::string::npos);
            REQUIRE(c->GetNumActiveInputs("In") == 0);
            b->fail = false;
            const auto retry = a->OperationFailureSequence();
            REQUIRE(a->Build());
            REQUIRE(!a->HasOperationFailureSince(retry));
            REQUIRE(a->IsReady() && b->IsReady());
            both(a, b);
            storage->ReturnObject(c);
        }
        else return 2;
        a->Disconnect(b);
        b->Disconnect(a);
        storage->ReturnObject(b);
        storage->ReturnObject(a);
    }
    std::printf("%s OK\n", argv[1]);
    return 0;
}
