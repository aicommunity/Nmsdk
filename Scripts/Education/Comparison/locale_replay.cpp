// MSVC /std:c++17. Reproduce the historical conversion with per-call locales.
// No changes to the process locale. Input is a list of original XML scalars.
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <locale.h>
#include <string>

int main() {
    auto dot=_create_locale(LC_NUMERIC,"C");
    auto comma=_create_locale(LC_NUMERIC,"Russian_Russia.1251");
    if (!dot || !comma || _atof_l("0.5",dot)!=.5 ||
        _atof_l("0,5",comma)!=.5 || _atof_l("0.5",comma)!=0.) return 1;
    std::cout << std::setprecision(17);
    std::string text;
    while (std::cin >> text) {
        std::cout << _atof_l(text.c_str(),dot) << ' '
                  << _atof_l(text.c_str(),comma) << '\n';
    }
    _free_locale(comma);
    _free_locale(dot);
    return std::cin.eof() && std::cout.good() ? 0 : 2;
}
