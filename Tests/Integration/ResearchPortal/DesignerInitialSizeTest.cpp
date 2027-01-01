#include "WindowWorkArea.h"
#include <cstdio>

int main()
{
    using NMSDK::Gui::designerInitialSize;
    const QSize form(864, 548);
    const QSize large(1536, 940);
    struct Case { const char* name; QSize current; QSize available; bool saved; QSize expected; };
    const Case cases[] = {
        {"at threshold", form, {1600, 1000}, false, large},
        {"wide", form, {1920, 1080}, false, large},
        {"desktop bar", form, {1600, 920}, false, {1536, 860}},
        {"too short", form, {1600, 600}, false, form},
        {"small", form, {1366, 768}, false, form},
        {"below threshold", form, {1599, 1000}, false, form},
        {"no work area", form, {}, false, form},
        {"no form size", {}, {1920, 1080}, false, {}},
        {"saved", form, {1920, 1080}, true, form},
        {"saved custom", {1037, 656}, {1920, 1080}, true, {1037, 656}},
        {"large minimum", {1550, 950}, {1920, 1080}, false, {1550, 950}},
        {"tall minimum", {900, 960}, {1600, 1000}, false, {900, 960}}
    };
    for (const auto& test : cases) {
        const auto result = designerInitialSize(test.current, test.available, test.saved);
        if (result != test.expected) {
            std::fprintf(stderr, "%s expected %d x %d, got %d x %d\n", test.name,
                test.expected.width(), test.expected.height(), result.width(), result.height());
            return 1;
        }
    }
    std::printf("Designer initial size checks passed with Qt %s\n", qVersion());
    return 0;
}
