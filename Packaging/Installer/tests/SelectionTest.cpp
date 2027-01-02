#include "Selection.h"

#include <iostream>

using namespace nm::setup::selection;

namespace {
void require(bool ok, const char* message)
{
    if (!ok) throw std::runtime_error(message);
}

void checkAll()
{
    using C = Component;
    const auto desktop = standalone();
    require(desktop.installed == components({C::designer,C::console,C::examples}) &&
            !desktop.portal && !desktop.dispatcher, "Standalone includes an extension or lacks an example set");
    const auto reading = resolve(preset(Preset::reading));
    require(reading.installed == components({C::course,C::publications}) && reading.portal &&
            !reading.dispatcher, "Reading must work without the calculation backend");
    const auto server = resolve(preset(Preset::server));
    require(server.installed == components({C::compute,C::console}) && !server.portal && !server.dispatcher,
            "Compute node has unrelated services");
    const auto researcher = resolve(preset(Preset::researcher));
    require(researcher.portal && researcher.dispatcher && researcher.installed ==
            components({C::designer,C::examples,C::console,C::course,C::publications,C::control}),
            "Researcher preset must not install a server or SDK");
    require(resolve(preset(Preset::complete)).installed.all(), "Incomplete full selection");

    bool refused = false;
    try { resolve({}); } catch (const std::invalid_argument&) { refused = true; }
    require(refused, "Empty selection was accepted");

    const auto count = 1u << Choices{}.size();
    for (unsigned i = 1; i < count; ++i) {
        const Choices chosen(i);
        const auto plan = resolve(chosen);
        require(parse(list(chosen),false)==chosen, "Explicit choices did not survive serialization");
        require(needs(plan,"portal")==plan.portal && needs(plan,"common"), "Missing shared package");
        for (std::size_t n=0;n<names.size();++n)
            require(needs(plan,names[n])==plan.installed.test(n), "Unexpected archive");
        const auto has = [chosen](C c) { return chosen.test(static_cast<std::size_t>(c)); };
        require(plan.requested == chosen && (plan.installed & chosen) == chosen, "Lost user choice");
        require(needs(plan,"services") == (has(C::course) || has(C::publications) || has(C::control) ||
                has(C::compute)), "Incorrect service dependencies");
        require(needs(plan,"profiles") == (has(C::control) || has(C::compute) || has(C::examples)),
                "Incorrect experiment profiles");
        const auto designer = has(C::designer) || has(C::developer);
        const auto console = designer || has(C::console) || has(C::compute) || has(C::control);
        auto expected = chosen;
        expected.set(static_cast<std::size_t>(C::designer), designer);
        expected.set(static_cast<std::size_t>(C::console), console);
        require(plan.installed == expected && plan.automatic() == (expected ^ chosen), "Unexpected dependency");
        require(plan.portal == (has(C::course) || has(C::publications) || has(C::control)) &&
                plan.dispatcher == has(C::control), "Incorrect web selection");
        require(resolve(plan.installed).installed == expected, "Dependencies do not converge");
    }
    std::cout << count-1 << " nonempty selections, empty rejected, 5 presets and standalone passed\n";
}
} // namespace

int main()
{
    try { checkAll(); }
    catch (const std::exception& e) { std::cerr << e.what() << '\n'; return 1; }
    return 0;
}
