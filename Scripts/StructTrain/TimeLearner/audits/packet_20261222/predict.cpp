// Отклик на заданные последовательности. Вход: строки моделей и строки "X id t1 t2 ...".
// Выход: максимум, такт, начала пересечений порога (без учёта сброса после разряда).
#include "packet_model.hpp"
using namespace audit;
int main(int argc, char** argv) {
    const int S = argc > 1 ? atoi(argv[1]) : 30001; std::string line; Model m; std::vector<std::string> id; std::vector<Train> x; bool have = false;
    auto flush = [&] {
        if (!have || x.empty()) return; const auto p = run(m, x, 1, S);
        for (size_t i = 0; i < x.size(); i++) printf("%s;%s;%s;%.17g;%d;%d\n", m.task.c_str(), m.name.c_str(), id[i].c_str(), p[i].all, p[i].at, p[i].all >= m.thr);
        x.clear(); id.clear();
    };
    puts("task;methods;id;peak;tick;fires");
    while (std::getline(std::cin, line)) {
        if (line[0] == 'M') { flush(); std::istringstream s(line); m = read(s).at(0); have = true; }
        else if (line[0] == 'X') { std::istringstream s(line); std::string c, k; s >> c >> k; Train t; for (int v; s >> v;) t.push_back(v); id.push_back(k); x.push_back(t); }
    }
    flush();
}
