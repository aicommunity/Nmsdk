#pragma once
#include "Launch.h"
namespace nm::launcher {
// The first word is the first option, not the executable name.
int launch(const std::vector<std::string>& words);
#ifdef _WIN32
std::wstring quote(const std::wstring& word);
#endif
}
