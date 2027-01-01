#pragma once

#include <array>
#include <bitset>
#include <string>
#include <cstddef>
#include <initializer_list>
#include <stdexcept>

namespace nm::setup::selection {

// Only explicit choices are persisted. Runtime dependencies are derived anew
// after each edit. A preset initializes the choices, it never locks them.
enum class Component : std::size_t {
    designer, console, examples, course, publications, control, compute, developer, count
};
using Choices = std::bitset<static_cast<std::size_t>(Component::count)>;
enum class Preset { desktop, researcher, reading, server, complete };

inline Choices components(std::initializer_list<Component> list)
{
    Choices result;
    for (const auto item : list) result.set(static_cast<std::size_t>(item));
    return result;
}

inline Choices preset(Preset value)
{
    using C = Component;
    switch (value) {
    case Preset::desktop:    return components({C::designer, C::examples});
    case Preset::researcher: return components({C::designer, C::examples, C::course, C::publications, C::control});
    case Preset::reading:    return components({C::course, C::publications});
    case Preset::server:     return components({C::compute});
    case Preset::complete:   return ~Choices{};
    }
    throw std::invalid_argument("Unknown installer preset");
}

struct Selection {
    Choices requested;
    Choices installed;
    bool portal;
    bool dispatcher;
    Choices automatic() const { return installed & ~requested; }
};

// Same resolution for Lite and Full. Verified subsets require a schema 3 layout.
inline Selection resolve(Choices requested)
{
    if (requested.none()) throw std::invalid_argument("Select at least one component");
    using C = Component;
    auto installed = requested;
    if (requested.test(static_cast<std::size_t>(C::developer))) installed |= components({C::designer});
    if ((installed & components({C::designer, C::control, C::compute})).any())
        installed |= components({C::console});
    const bool web = (installed & components({C::course, C::publications, C::control})).any();
    return {requested, installed, web, installed.test(static_cast<std::size_t>(C::control))};
}

// Fixed offline medium. A matching choice in Lite or Full remains editable.
inline Selection standalone() { return resolve(preset(Preset::desktop)); }

// The order of component names defines the persisted mask (bit 0 = Designer).
inline constexpr std::array<const char*,8> names{{"designer","console","examples","course",
                                                 "publications","control","compute","developer"}};
static_assert(names.size()==static_cast<std::size_t>(Component::count));
// Two implicit archives keep shared inputs and service libraries out of
// unrelated installations. Earlier ten-part media lacked both of them.
inline constexpr std::array<const char*,12> archives{{"common","compute","console","control","course",
    "designer","developer","examples","portal","profiles","publications","services"}};
inline constexpr std::array<const char*,5> presets{{"desktop","researcher","reading","server","complete"}};

inline Choices parse(const std::string& list, bool isPreset)
{
    if (isPreset) {
        for (std::size_t i=0; i<presets.size(); ++i)
            if (list==presets[i]) return preset(static_cast<Preset>(i));
        throw std::invalid_argument("Unknown preset");
    }
    Choices result;
    std::size_t pos=0;
    for (;;) {
        const auto comma=list.find(',',pos);
        const auto name=list.substr(pos,comma-pos);
        std::size_t bit=0;
        while (bit<names.size() && names[bit]!=name) ++bit;
        if (bit==names.size() || result.test(bit)) throw std::invalid_argument("Unknown or duplicate component");
        result.set(bit);
        if (comma==std::string::npos) break;
        pos=comma+1;
    }
    return result;
}

inline Choices legacy(bool developer)
{
    auto all = preset(Preset::complete);
    all.set(static_cast<std::size_t>(Component::developer),developer);
    return all;
}

inline std::string list(Choices set)
{
    std::string result;
    for (std::size_t i=0;i<names.size();++i) if (set.test(i)) {
        if (!result.empty()) result += ',';
        result += names[i];
    }
    return result;
}

inline bool needs(const Selection& selected, const std::string& part)
{
    if (part=="common") return true;
    if (part=="portal") return selected.portal;
    using C = Component;
    const bool compute = selected.installed.test(static_cast<std::size_t>(C::compute));
    if (part=="services") return selected.portal || compute;
    if (part=="profiles") return compute || selected.dispatcher ||
        selected.installed.test(static_cast<std::size_t>(C::examples));
    for (std::size_t i=0;i<names.size();++i)
        if (part==names[i]) return selected.installed.test(i);
    return false;
}

} // namespace nm::setup::selection
