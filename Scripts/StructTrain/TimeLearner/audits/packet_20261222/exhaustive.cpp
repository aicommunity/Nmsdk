// Полный перебор 72 771 допустимой пачки. Вход: models.txt. Выход: CSV и список пачек
// для предъявления NeuroModeler (файл из первого аргумента).
#include "packet_model.hpp"
#include <random>
using namespace audit;
int main(int argc, char** argv) {
    auto ms = read(std::cin); const auto x = grid(); const int n = x.size();
    FILE* f = argc > 1 ? fopen(argv[1], "w") : nullptr;
    puts("task;methods;records;max_error;target_ok;margin_ppm;false;excess_ppm;above_target;d1;d2;d3_5;d6_20;d21;nearest;second_ppm");
    for (auto& m : ms) {
        const auto p = run(m, x); std::map<std::pair<int,int>,int> at; for (int i = 0; i < n; i++) at[{x[i][1],x[i][2]}] = i;
        const int t = at.at({m.t2,m.t3}); double err = 0; for (auto& a : m.rec) err = std::max(err, std::fabs(p[at.at({int(a[0]),int(a[1])})].all-a[2]));
        int by[5] = {}, above = 0; double hi = 0, low = 0; std::vector<std::array<int,2>> bad, ok;
        for (int i = 0; i < n; i++) if (i != t) {
            const int d = std::max(std::abs(x[i][1]-m.t2), std::abs(x[i][2]-m.t3));
            if (p[i].all >= m.thr) { bad.push_back({d,i}); above += p[i].all >= p[t].all; hi = std::max(hi, p[i].all); by[d==1?0:d==2?1:d<=5?2:d<=20?3:4]++; }
            else { ok.push_back({d,i}); low = std::max(low, p[i].all); }
        }
        std::sort(bad.begin(), bad.end());
        printf("%s;%s;%d;%.3g;%d;%.3f;%d;%.2f;%d;%d;%d;%d;%d;%d;%s;%.3f\n", m.task.c_str(), m.name.c_str(), int(m.rec.size()), err, p[t].late >= m.thr && p[t].early < m.thr,
            (p[t].all-m.thr)/m.thr*1e6, int(bad.size()), bad.empty() ? 0. : (hi-m.thr)/m.thr*1e6, above, by[0], by[1], by[2], by[3], by[4],
            bad.empty() ? "" : ("("+std::to_string(x[bad[0][1]][1]-m.t2)+","+std::to_string(x[bad[0][1]][2]-m.t3)+")").c_str(), (low-m.thr)/m.thr*1e6);
        fflush(stdout);
        if (f) { // ближайшая, сильнейшая, слабейшая, случайные ложные; сильнейшие верные отказы; цель
            std::vector<int> pick; auto add = [&](int i) { if (std::find(pick.begin(), pick.end(), i) == pick.end()) pick.push_back(i); };
            add(t);
            if (!bad.empty()) {
                add(bad[0][1]); auto b = bad; std::sort(b.begin(), b.end(), [&](auto& a, auto& c) { return p[a[1]].all > p[c[1]].all; });
                add(b.front()[1]); add(b.back()[1]); std::mt19937 r(20261222); for (int k = 0; k < 12 && pick.size() < 9; k++) add(b[r()%b.size()][1]);
            }
            std::partial_sort(ok.begin(), ok.begin()+5, ok.end(), [&](auto& a, auto& c) { return p[a[1]].all > p[c[1]].all; });
            for (int k = 0; k < 5; k++) add(ok[k][1]);
            for (int i : pick) fprintf(f, "%s;%s;%d;%d;%.17g;%d;%d\n", m.task.c_str(), m.name.c_str(), x[i][1], x[i][2], p[i].all, p[i].all >= m.thr, p[i].at);
        }
    }
}
