// Устойчивость сохранённых моделей: разброс параметров, сдвиг порога, дробление шага.
#include "packet_model.hpp"
#include <random>
using namespace audit;
int main() {
    puts("task;methods;kind;test;value;fixed_threshold;recalibrated;gap_ppm");
    for (auto& m : read(std::cin)) {
        std::vector<Train> x{{20,m.t2,m.t3,520}};
        for (int a = -2; a <= 2; a++) for (int b = -2; b <= 2; b++) if (a || b) x.push_back({20,m.t2+a,m.t3+b,520});
        const int n = x.size(); auto line = [&](const char* t, double v, double f, double r, double g) { printf("%s;%s;%c;%s;%g;%.4f;%.4f;%.2f\n", m.task.c_str(), m.name.c_str(), m.kind, t, v, f, r, g); };
        auto judge = [&](const Peaks* p, double thr, bool& fixed, bool& any, double& gap) {
            double w = p[0].early; for (int i = 1; i < n; i++) w = std::max(w, p[i].all);
            fixed = p[0].late >= thr && w < thr; any = p[0].late > w; gap = (p[0].late-w)/p[0].late*1e6; };
        std::mt19937 rng(1); std::normal_distribution<double> z;
        for (double s : {0., 1e-6, 1e-5, 1e-4, 1e-3, 1e-2}) {
            const int M = s ? 200 : 1; int f = 0, a = 0; std::vector<Spread> e(M); std::vector<double> gaps(M);
            for (auto& q : e) { q.cap.resize(m.end+1); for (double& c : q.cap) c = 1+s*z(rng); q.g.resize(m.kind=='D' ? m.contacts.size() : 4); for (double& c : q.g) c = 1+s*z(rng); q.gain = 1+s*z(rng); q.turn = 1+s*z(rng); }
            #pragma omp parallel for reduction(+:f,a) schedule(dynamic)
            for (int k = 0; k < M; k++) {
                std::vector<Peaks> p(n); if (m.kind == 'D') branch(m, x.data(), n, p.data(), 1, 1200, &e[k]); else for (int i = 0; i < n; i++) p[i] = axon(m, x[i], 1, 1500, 1, &e[k]);
                bool u, v; judge(p.data(), m.thr, u, v, gaps[k]); f += u; a += v;
            }
            std::sort(gaps.begin(), gaps.end()); line("spread", s, double(f)/M, double(a)/M, gaps[M/2]);
        }
        for (int N : {2, 4, 8}) for (int keep : {0, 1}) { // keep: обратная связь 50 мкс (A) либо задержка сечения 4 такта (D)
            std::vector<Peaks> p(n); Spread e; if (m.kind == 'D' && keep) e.cap.assign(m.end+1, (4+1./N)/5);
            #pragma omp parallel for schedule(dynamic)
            for (int i = 0; i < n; i++) if (m.kind == 'D') branch(m, &x[i], 1, &p[i], N, 1200, e.cap.empty() ? nullptr : &e); else p[i] = axon(m, x[i], N, 1500, keep ? N : 1);
            bool u, v; double g; judge(p.data(), m.thr, u, v, g); line(keep ? "step_compensated" : "step", 20*N, u, v, g);
        }
        fflush(stdout);
    }
}
