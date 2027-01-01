#include "WindowWorkArea.h"
#include <cstdio>

int main()
{
    using NMSDK::Gui::designerInitialSize;
    const QSize form(864, 548);
    const QSize large(1536, 940);
    struct Case { const char* name; QSize current; QSize available; bool saved; QSize expected; };
    const Case cases[] = {
        {"at maximum size", form, {1600, 1000}, false, large},
        {"wide", form, {1920, 1080}, false, large},
        {"desktop bar", form, {1600, 920}, false, {1536, 860}},
        {"too short", form, {1600, 600}, false, form},
        {"below threshold", form, {1279, 1000}, false, form},
        {"at threshold", form, {1280, 720}, false, {1216, 660}},
        {"short by one", form, {1280, 607}, false, form},
        {"same height", form, {1280, 608}, false, {1216, 548}},
        {"small", form, {1366, 768}, false, {1302, 708}},
        {"scaled 125 percent", form, {1536, 824}, false, {1472, 764}},
        {"scaled 150 percent", form, {1280, 680}, false, {1216, 620}},
        {"dock", form, {1550, 1000}, false, {1486, 940}},
        {"below maximum width", form, {1599, 1000}, false, {1535, 940}},
        {"saved scaled", {1037, 656}, {1280, 680}, true, {1037, 656}},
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
