// Входы вне обучающей сетки: пропущенный и лишний импульс, изменение длительности и темпа,
// предыстория. Для каждой модели — отношение максимума к порогу и наличие ответа.
#include "packet_model.hpp"
using namespace audit;
int main() {
    puts("task;methods;kind;test;value;peak_over_threshold;fires;tick");
    for (auto& m : read(std::cin)) {
        const Train t{20,m.t2,m.t3,520}; std::vector<Train> x; std::vector<std::pair<std::string,double>> tag;
        auto add = [&](const char* s, double v, Train q) { std::sort(q.begin(), q.end()); x.push_back(q); tag.push_back({s,v}); };
        const int base = 400; // запас времени перед пачкой для предыстории
        auto shift = [&](Train q) { for (int& k : q) k += base; return q; };
        add("target", 0, shift(t));
        for (int i = 0; i < 4; i++) { auto q = t; q.erase(q.begin()+i); add("omitted", i+1, shift(q)); }
        for (int e = 20; e <= 720; e += 4) { bool free = true; for (int k : t) free &= std::abs(k-e) >= 24; if (free) { auto q = t; q.push_back(e); add(e < 520 ? "extra_inside" : "extra_after", (e-520)/20., shift(q)); } }
        for (int d = -100; d <= 100; d += d < -20 || d >= 20 ? 10 : 1) if (d) { auto q = t; q[3] += d; if (q[3]-q[2] >= 24) add("last_shift", d/20., shift(q)); q = t; q[0] += d; if (q[1]-q[0] >= 24) add("first_shift", d/20., shift(q)); }
        for (int s = -200; s <= 200; s += 5) if (s) { Train q; for (int k : t) q.push_back(20+int(std::lround((k-20)*(1+s/1000.)))); add("tempo", s/10., shift(q)); }
        for (int h : {24,30,40,60,80,100,150,200,300,400}) { auto q = shift(t); q.push_back(q[0]-h); add("before", h/20., q); }
        std::vector<Peaks> p(x.size());
        if (m.kind == 'D') p = run(m, x, 1, 2000); else p = run(m, x, 1, 3200);
        for (size_t i = 0; i < x.size(); i++)
            printf("%s;%s;%c;%s;%g;%.7f;%d;%d\n", m.task.c_str(), m.name.c_str(), m.kind, tag[i].first.c_str(), tag[i].second, p[i].all/m.thr, p[i].all >= m.thr, p[i].at-base);
    }
}
