// Устойчивость решений задачи с допуском. Аргументы: accept reject. Вход: строки моделей.
// Для каждой модели — доля вариантов без ошибок и доля верных решений по пачкам.
#include "packet_model.hpp"
#include <random>
using namespace audit;
int main(int, char** argv) {
    const int a = atoi(argv[1]), r = atoi(argv[2]);
    puts("task;methods;kind;test;value;perfect_share;accept_ok;reject_ok;margin_ppm");
    for (auto& m : read(std::cin)) {
        std::vector<Train> x; std::vector<int> d;
        auto add = [&](int p, int q) { if (p < 60 || q > 480 || q-p < 40) return; const int e = std::max(std::abs(p-m.t2), std::abs(q-m.t3)); if (e > a && e < r) return; x.push_back({20,p,q,520}); d.push_back(e); };
        for (int i : {-a,-a/2,0,a/2,a}) for (int j : {-a,-a/2,0,a/2,a}) add(m.t2+i, m.t3+j);
        for (int k = -4; k <= 4; k++) { add(m.t2+k*r/4,m.t3+r); add(m.t2+k*r/4,m.t3-r); if (std::abs(k) < 4) { add(m.t2+r,m.t3+k*r/4); add(m.t2-r,m.t3+k*r/4); } }
        for (int p = 60; p <= 440; p += 20) for (int q = p+40; q <= 480; q += 20) add(p, q);
        const int n = x.size(); struct T { bool ok; double pos, neg, gap; };
        auto judge = [&](const std::vector<Peaks>& p) { int s = 0, f = 0, P = 0, N = 0; double A = 9, B = 0;
            for (int i = 0; i < n; i++) if (d[i] <= a) { P++; s += p[i].late >= m.thr && p[i].early < m.thr; A = std::min(A, p[i].late); B = std::max(B, p[i].early); } else { N++; f += p[i].all < m.thr; B = std::max(B, p[i].all); }
            return T{s == P && f == N, double(s)/P, double(f)/N, (A-B)/(A+B)*1e6}; };
        auto line = [&](const char* t, double v, double k, double p, double q, double g) { printf("%s;%s;%c;%s;%g;%.3f;%.4f;%.4f;%.1f\n", m.task.c_str(), m.name.c_str(), m.kind, t, v, k, p, q, g); };
        std::mt19937 rng(3); std::normal_distribution<double> z;
        for (double s : {0., 1e-3, 3e-3, 1e-2, 3e-2}) {
            const int M = s ? 40 : 1; double k = 0, p = 0, q = 0; std::vector<double> g;
            for (int v = 0; v < M; v++) { Spread e; e.cap.resize(m.end+1); for (double& c : e.cap) c = 1+s*z(rng); e.g.resize(m.kind=='D' ? m.contacts.size() : 4); for (double& c : e.g) c = 1+s*z(rng); e.gain = 1+s*z(rng); e.turn = 1+s*z(rng);
                const auto t = judge(run(m, x, 1, m.kind=='D' ? 1300 : 1600, &e)); k += t.ok; p += t.pos; q += t.neg; g.push_back(t.gap); }
            std::sort(g.begin(), g.end()); line("spread", s, k/M, p/M, q/M, g[g.size()/2]);
        }
        for (double s : {-.01, -.003, .003, .01}) { auto c = m; c.thr *= 1+s; std::swap(c.thr, m.thr); const auto t = judge(run(m, x, 1, m.kind=='D' ? 1300 : 1600)); std::swap(c.thr, m.thr); line("threshold", s, t.ok, t.pos, t.neg, t.gap); }
        for (int N : {2, 4}) for (int keep : {0, 1}) { Spread e; if (m.kind=='D' && keep) e.cap.assign(m.end+1, (4+1./N)/5); auto pk = run(m, x, N, m.kind=='D' ? 1300 : 1600, m.kind=='D' && keep ? &e : nullptr, keep ? N : 1); const auto t = judge(pk); line(keep ? "step_compensated" : "step", 20*N, t.ok, t.pos, t.neg, t.gap); }
        for (int h : {60, 100, 200, 400, 1000}) { auto y = x; for (auto& q : y) { for (int& k : q) k += 1100; q.insert(q.begin(), 1120-h); } auto p = run(m, y, 1, 2900); const auto t = judge(p); line("before", h/20., t.ok, t.pos, t.neg, t.gap); }
        fflush(stdout);
    }
}
