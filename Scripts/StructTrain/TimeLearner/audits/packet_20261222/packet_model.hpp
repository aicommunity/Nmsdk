// Независимый расчёт откликов моделей PacketMode для аудита 22.12.2026.
// Уравнения повторены по AutonomousShortPacket.h (stem, soma, response), но не
// включают файлы PulseLib. Время в тактах по 50 мкс; N — дробление такта.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdio>
#include <iostream>
#include <map>
#include <sstream>
#include <string>
#include <vector>
namespace audit {
constexpr int W = 32;              // число одновременно рассчитываемых входов
constexpr double Nominal = 86e6;   // сопротивление синапса по умолчанию
using Train = std::vector<int>;    // начала импульсов, такты; длительность 20 тактов

struct Model {
    std::string task, name; char kind = 'D';
    double thr = 0; int t2 = 0, t3 = 0;
    int end = 0;                                      // D: последнее сечение ветви
    std::vector<std::pair<int,double>> contacts;      // D: сечение, 1e7/R
    std::vector<std::array<double,3>> scales;         // D: от, до, множитель ёмкости
    std::array<int,4> d{}; double gain = 0, turn = 0; // A: задержки, обратная связь, порог участка
    std::array<double,4> ohm{Nominal,Nominal,Nominal,Nominal};
    std::vector<std::array<double,3>> rec;            // записанные максимумы: t2, t3, значение
    int split = 0, join = 0; // 0,0 — одна цепь. Для двух путей join=0 соответствует соме.
    std::array<double,4> receiving{1.,1.,1.,1.};
};

inline std::vector<Model> read(std::istream& in) {
    std::vector<Model> v; std::string line;
    while (std::getline(in, line)) {
        std::istringstream s(line); std::string w; if (!(s >> w)) continue;
        if (w == "R") { std::array<double,3> a; s >> a[0] >> a[1] >> a[2]; v.back().rec.push_back(a); continue; }
        Model m; int n; s >> m.task >> m.name >> m.kind >> m.thr >> m.t2 >> m.t3;
        if (m.kind == 'D') {
            s >> m.end >> n; m.contacts.resize(n); for (auto& c : m.contacts) s >> c.first >> c.second;
            s >> n; m.scales.resize(n); for (auto& c : m.scales) s >> c[0] >> c[1] >> c[2];
            if (w=="F" && (!(s>>m.split>>m.join) || m.join<0 || m.split<=m.join ||
                           m.split>=m.end)) { fprintf(stderr, "bad fork bounds\n"); exit(2); }
        } else { for (int& q : m.d) s >> q; s >> m.gain >> m.turn; for (double& q : m.ohm) s >> q; }
        if (w=="C" && m.kind=='A') for(double& scale:m.receiving) {
            if(!(s>>scale) || !(scale>=.98 && scale<=1.02)) { fprintf(stderr,"bad receiver scale\n"); exit(2); }
        }
        if (!s) { fprintf(stderr, "bad model line: %s\n", line.c_str()); exit(2); }
        v.push_back(m);
    }
    return v;
}
struct Peaks {
    double all = 0, early = 0, late = 0; int at = 0;
    // Keep the historical unbounded late peak for archive replays.
    double response = 0, tail = 0;
    void window(int k, int last, int N, double value) {
        if (k < last) return;
        double& peak = k <= last+500*N ? response : tail;
        peak = std::max(peak,value);
    }
};

// Отклонения параметров для проверки устойчивости (доли; пустые — номинал).
struct Spread { std::vector<double> cap, g; double gain = 1, turn = 1; };

inline double sectionScale(const Model& m, int j) {
    for (auto& s : m.scales) if (j >= s[0] && j <= s[1]) return s[2];
    return 1.;
}
// До W входов сразу. S — длительность расчёта в тактах.
inline void branch(const Model& m, const Train* x, int count, Peaks* out, int N = 1, int S = 1400,
                   const Spread* e = nullptr) {
    static thread_local std::vector<double> z, v;
    const int T = S*N; z.assign(size_t(T)*W, 0.); v.assign(size_t(T)*W, 0.);
    double tr[W] = {};
    for (int k = 0; k < T; k++) {
        double on[W] = {};
        for (int w = 0; w < count; w++) for (int j : x[w]) if (j*N <= k && k < (j+20)*N) on[w] = 1.;
        #pragma omp simd
        for (int w = 0; w < W; w++) { tr[w] += (on[w]-tr[w])/(20.*N); z[size_t(k)*W+w] = tr[w]; }
    }
    // At a fork, continue the upstream signal on an undriven cable. The
    // driven intermediate section starts with no input from the distal path.
    // Combine the two section outputs before filtering the join itself.
    std::vector<double> side;
    for (int j = m.end; j >= 0; j--) {
        if (m.split && j==m.split) {
            side.swap(v);
            v.assign(size_t(T)*W,0.);
        }
        if (!side.empty()) {
            if (j==m.join) {
                for (size_t i=0;i<v.size();++i) v[i]=.5*(v[i]+side[i]);
                side.clear();
            } else {
                double q[W] = {};
                const double a = .2/N; // additional cable is passive and remains nominal
                for (int k=0;k<T;++k) {
                    double* y = &side[size_t(k)*W];
                    #pragma omp simd
                    for (int w=0;w<W;++w) { q[w]+=a*(y[w]-q[w]); y[w]=q[w]; }
                }
            }
        }
        double g = 0;
        for (size_t i = 0; i < m.contacts.size(); i++) if (m.contacts[i].first == j)
            g += m.contacts[i].second*(e && !e->g.empty() ? e->g[i] : 1.);
        const double a = (.2/N)/(sectionScale(m, j)*(e && !e->cap.empty() ? e->cap[j] : 1.));
        double q[W] = {};
        for (int k = 0; k < T; k++) {
            double* y = &v[size_t(k)*W]; const double* s = &z[size_t(k)*W];
            #pragma omp simd
            for (int w = 0; w < W; w++) { const double u = g*s[w], h = 1+u; q[w] += a*h*(y[w]+u-h*q[w]); y[w] = q[w]; }
        }
    }
    for (int w = 0; w < count; w++) {
        Peaks p; const int last = x[w].empty() ? 0 : x[w].back()*N;
        for (int k = 0; k < T; k++) {
            const double y = v[size_t(k)*W+w];
            if (y > p.all) { p.all = y; p.at = k; }
            if (k < last) p.early = std::max(p.early, y); else p.late = std::max(p.late, y);
            p.window(k,last,N,y);
        }
        out[w] = p;
    }
}
// Начала импульсов после активного общего участка (в шагах, если N>1).
// lag — задержка обратной связи в шагах; в программе она равна одному такту.
inline std::vector<int> stem(const Model& m, const Train& x, int N = 1, int S = 1600, int lag = 1,
                             const Spread* e = nullptr) {
    const double g = m.gain*(e ? e->gain : 1.), th = m.turn*(e ? e->turn : 1.);
    std::vector<int> r; double st = 0, ex = -1, ih = 1, p = 0; bool prev = false;
    std::vector<char> hist(lag+1, 0);
    for (int k = 0; k < S*N; k++) {
        bool on = false; for (int j : x) on |= j*N <= k && k < (j+20)*N;
        const bool old = hist[k%(lag+1)];                   // состояние lag+1 шагов назад
        st += (on-st)/(old && !on ? 5.*N : 20.*N);
        ex += (st-1.-g*old-ex)/(5.*N); ih += (1.-g*old-ih)/(5.*N);
        p += ((prev ? -th : ex+ih)-p)/(28.8*N);
        const bool hi = p >= th || (prev && p >= 0);
        if (hi && !prev) r.push_back(k);
        prev = hi; hist[k%(lag+1)] = hi;
    }
    return r;
}
// Потенциал сомы приёмника от одного пути с нулевой задержкой (сдвиг 40 тактов учтён в d).
inline void body(const std::vector<int>& rise, double ohm, int N, std::vector<double>& b,
                 double receiving=1.) {
    double tr = 0, de = 0, bo = 0;
    for (int k = 0; k < int(b.size()); k++) {
        bool on = false; for (int j : rise) on |= j <= k && k < j+20*N;
        tr += (on-tr)/(20.*N); const double l = (1./ohm)*tr*1e7;
        de += (.2/N/receiving)*(1+l)*(l-(1+l)*de); bo += (.2/N)*(de-bo); b[k] = bo;
    }
}
inline Peaks axon(const Model& m, const Train& x, int N = 1, int S = 2400, int lag = 1, const Spread* e = nullptr) {
    static thread_local std::vector<double> b, v; b.assign(size_t(S)*N, 0.); v.assign(size_t(S)*N, 0.);
    const auto r = stem(m, x, N, std::max(1600, S), lag, e);
    for (int i = 0; i < 4; i++) {
        if (!i || m.ohm[i] != m.ohm[i-1] || m.receiving[i]!=m.receiving[i-1] || (e && !e->g.empty()))
            body(r, m.ohm[i]/(e && !e->g.empty() ? e->g[i] : 1.), N, b, m.receiving[i]);
        for (int k = (m.d[i]+40)*N; k < S*N; k++) v[k] += b[k-(m.d[i]+40)*N]/4;
    }
    Peaks p; const int last = x.empty() ? 0 : x.back()*N;
    for (int k = 0; k < S*N; k++) {
        if (v[k] > p.all) { p.all = v[k]; p.at = k; }
        if (k < last) p.early = std::max(p.early, v[k]); else p.late = std::max(p.late, v[k]);
        p.window(k,last,N,v[k]);
    }
    return p;
}
inline std::vector<Peaks> run(const Model& m, const std::vector<Train>& x, int N = 1, int S = 0, const Spread* e = nullptr, int lag = 1) {
    std::vector<Peaks> out(x.size());
    #pragma omp parallel for schedule(dynamic,1)
    for (int b = 0; b < int(x.size()); b += W) {
        const int n = std::min(W, int(x.size())-b);
        if (m.kind == 'D') branch(m, &x[b], n, &out[b], N, S ? S : 1400, e);
        else for (int i = 0; i < n; i++) out[b+i] = axon(m, x[b+i], N, S ? S : 2400, lag, e);
    }
    return out;
}
// Все допустимые пачки программы: t1=20, t4=520, t2>=60, t3<=480, t3-t2>=40.
inline std::vector<Train> grid() {
    std::vector<Train> v;
    for (int a = 60; a <= 440; a++) for (int b = a+40; b <= 480; b++) v.push_back({20,a,b,520});
    return v;
}
} // namespace audit
