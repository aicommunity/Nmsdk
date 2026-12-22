// Поток без сброса: случайные фоновые импульсы и вставленные целевые пачки с дрожанием.
// Правильный ответ — разряд не позже 25 мс после последнего импульса любой четвёрки импульсов,
// интервалы которой отличаются от целевых не более чем на accept. Ложный — без четвёрки в пределах reject.
// Вход: строки моделей. Аргументы: длительность, с; accept; reject; частоты фона, 1/с.
#include "packet_model.hpp"
#include <random>
using namespace audit;
static std::vector<double> potential(const Model& m, const Train& x, int T) {
    std::vector<double> v(T, 0.); std::vector<char> on(T, 0); for (int j : x) for (int k = j; k < std::min(T, j+20); k++) on[k] = 1;
    if (m.kind == 'D') {
        double tr = 0; std::vector<double> z(T); for (int k = 0; k < T; k++) { tr += (on[k]-tr)/20.; z[k] = tr; }
        for (int j = m.end; j >= 0; j--) { double g = 0; for (auto& c : m.contacts) if (c.first == j) g += c.second; const double a = .2/sectionScale(m, j); double q = 0;
            for (int k = 0; k < T; k++) { const double u = g*z[k], h = 1+u; q += a*h*(v[k]+u-h*q); v[k] = q; } }
        return v;
    }
    const double g = m.gain, th = m.turn; double st = 0, ex = -1, ih = 1, p = 0; bool prev = false, old = false; std::vector<char> r(T, 0);
    for (int k = 0; k < T; k++) { st += (on[k]-st)/(old && !on[k] ? 5. : 20.); ex += (st-1.-g*old-ex)/5.; ih += (1.-g*old-ih)/5.; p += ((prev ? -th : ex+ih)-p)/28.8;
        const bool hi = p >= th || (prev && p >= 0); if (hi && !prev) for (int i = k; i < std::min(T, k+20); i++) r[i] = 1; old = prev; prev = hi; }
    std::vector<double> b(T); double tr = 0, de = 0, bo = 0; for (int k = 0; k < T; k++) { tr += (r[k]-tr)/20.; const double l = 1e7/Nominal*tr; de += .2*(1+l)*(l-(1+l)*de); bo += .2*(de-bo); b[k] = bo; }
    for (int d : m.d) for (int k = d+40; k < T; k++) v[k] += b[k-d-40]/4;
    return v;
}
int main(int argc, char** argv) {
    const int sec = atoi(argv[1]), a = atoi(argv[2]), r = atoi(argv[3]), T = sec*20000; auto ms = read(std::cin);
    puts("task;methods;kind;rate_hz;input_hz;embedded;detected;other_matches;other_detected;ambiguous;false;false_per_s");
    std::vector<std::string> out(ms.size()*(argc-4));
    #pragma omp parallel for schedule(dynamic,1) collapse(2)
    for (size_t i = 0; i < ms.size(); i++) for (int c = 4; c < argc; c++) {
        const auto& m = ms[i]; const double rate = atof(argv[c]); std::mt19937 rng(100+i); std::vector<int> x; std::vector<int> planted;
        if (rate > 0) { std::exponential_distribution<double> e(rate/20000.); for (double t = 200; t < T-3000; t += 40+e(rng)) x.push_back(int(t)); }
        const int rel[4] = {0, m.t2-20, m.t3-20, 500}; std::uniform_int_distribution<int> jit(-a, a);
        for (int s = 3000; s < T-3000; s += 5000) { int q[4]; q[0] = s; for (int k = 1; k < 4; k++) q[k] = s+rel[k]+(k < 3 ? jit(rng) : 0); for (int k : q) x.push_back(k); planted.push_back(q[3]); }
        std::sort(x.begin(), x.end()); std::vector<int> y; for (int k : x) if (y.empty() || k-y.back() >= 24) y.push_back(k); // импульсы не перекрываются
        const auto v = potential(m, y, T); std::vector<int> spikes; for (int k = 1; k < T; k++) if (v[k] >= m.thr && v[k-1] < m.thr && (spikes.empty() || k-spikes.back() > 200)) spikes.push_back(k);
        // Четвёрки, близкие к цели: для каждого последнего импульса — наименьшее отклонение.
        std::vector<int> near(y.size(), 999); auto closest = [&](int want) { auto it = std::lower_bound(y.begin(), y.end(), want); int b = 9999; if (it != y.end()) b = *it-want; if (it != y.begin()) b = std::min(b, want-*(it-1)); return b; };
        for (size_t k = 0; k < y.size(); k++) { int best = 999; for (size_t j = 0; j < k; j++) if (std::abs(y[k]-y[j]-500) <= r) best = std::min(best, std::max({std::abs(y[k]-y[j]-500), closest(y[j]+rel[1]), closest(y[j]+rel[2])})); near[k] = best; }
        int emb = 0, det = 0, oth = 0, od = 0, amb = 0, fal = 0;
        for (size_t k = 0; k < y.size(); k++) if (near[k] <= a) { auto it = std::lower_bound(spikes.begin(), spikes.end(), y[k]); const bool hit = it != spikes.end() && *it-y[k] <= 500; if (std::find(planted.begin(), planted.end(), y[k]) != planted.end()) emb++, det += hit; else oth++, od += hit; }
        for (int s : spikes) { int best = 999; for (size_t k = 0; k < y.size(); k++) if (y[k] <= s+40 && s-y[k] <= 500) best = std::min(best, near[k]); if (best > a) { if (best < r) amb++; else fal++; } }
        char buf[300]; snprintf(buf, 300, "%s;%s;%c;%g;%.1f;%d;%d;%d;%d;%d;%d;%.3f", m.task.c_str(), m.name.c_str(), m.kind, rate, double(y.size())/sec, emb, det, oth, od, amb, fal, double(fal)/sec);
        out[i*(argc-4)+c-4] = buf;
    }
    for (auto& s : out) puts(s.c_str());
}
