#pragma once

#include <bitset>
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

// Same resolution for Lite and Full. This describes logical components, not
// a verified payload. The current schema 1 layout cannot install subsets.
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

} // namespace nm::setup::selection
