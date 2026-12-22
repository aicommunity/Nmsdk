// Достижимый запас аксонной модели в задаче с допуском: принять сдвиги моментов t2, t3 до a,
// отвергнуть сдвиги не менее r. Ищутся целые задержки трёх путей; порог — посередине.
// Вход: строки "T t2 t3 span". Аргументы: режим сетки (full|coarse), список пар a:r.
#include "packet_model.hpp"
#include <cstring>
#include <random>
using namespace audit;
struct Set { std::vector<Train> x; std::vector<std::array<int,2>> d; std::vector<float> b; int len = 0; };
static int Len(int span) { return span+360; }
static void curves(Set& s, const Model& m, bool point, int span) {
    s.len = Len(span); s.b.assign(size_t(s.len)*s.x.size(), 0.f);
    #pragma omp parallel for schedule(dynamic,64)
    for (size_t i = 0; i < s.x.size(); i++) {
        static thread_local std::vector<double> b; b.assign(s.len, 0.);
        body(point ? std::vector<int>(s.x[i].begin(), s.x[i].end()) : stem(m, s.x[i], 1, s.len-100), Nominal, 1, b);
        for (int k = 0; k < s.len; k++) s.b[i*s.len+k] = float(b[k]);
    }
}
// Максимум суммы до и после начала последнего входного импульса. o — задержки относительно четвёртого пути.
static void peak(const float* b, int len, const std::array<int,4>& o, int last, float& early, float& late) {
    static thread_local std::vector<float> v; const int n = len+o[0]+1; v.assign(n, 0.f);
    for (int q : o) { float* y = v.data()+q; 
        #pragma omp simd
        for (int k = 0; k < len; k++) y[k] += b[k]; }
    early = late = 0; const int cut = std::max(0, last-80); // постоянная задержка 40+40 тактов
    for (int k = 0; k < std::min(cut,n); k++) early = std::max(early, v[k]); for (int k = cut; k < n; k++) late = std::max(late, v[k]);
    early /= 4; late /= 4;
}
struct Score { double m = -9, A = 0, B = 0; };
static Score score(const Set& s, const std::array<int,4>& o, int a, int r) {
    double A = 9, B = 0;
    for (size_t i = 0; i < s.x.size(); i++) {
        const int d = std::max(std::abs(s.d[i][0]), std::abs(s.d[i][1])); if (d > a && d < r) continue;
        float e, l; peak(&s.b[i*s.len], s.len, o, s.x[i].back(), e, l);
        if (d <= a) { A = std::min(A, double(l)); B = std::max(B, double(e)); } else B = std::max(B, double(std::max(e, l)));
    }
    return {(A-B)/(A+B), A, B};
}
int main(int argc, char** argv) {
    const bool full = !strcmp(argv[1], "full"); std::vector<std::array<int,2>> pairs;
    for (int i = 2; i < argc; i++) { int a, r; sscanf(argv[i], "%d:%d", &a, &r); pairs.push_back({a,r}); }
    std::vector<std::array<int,3>> T; char c; std::array<int,3> q; while (std::cin >> c >> q[0] >> q[1] >> q[2]) T.push_back(q);
    Model base; base.kind = 'A'; base.gain = 2.1598832842500046; base.turn = .019279869369902336;
    struct V { const char* n; double g, h; bool p; }; std::vector<V> vs{{"stem",base.gain,base.turn,false},{"point",0,1,true}};
    if (full) vs.push_back({"stem_low",1.6,.016,false}), vs.push_back({"stem_high",2.4,.024,false});
    puts("variant;t2;t3;span;accept;reject;margin_ppm;threshold;o1;o2;o3;sync_margin_ppm;checked;check_margin_ppm");
    for (auto& w : vs) {
        Model m = base; m.gain = w.g; m.turn = w.h; Set all;
        if (full) { all.x = grid(); all.d.resize(all.x.size()); curves(all, m, w.p, 500); }
        #pragma omp parallel for schedule(dynamic,1)
        for (size_t t = 0; t < T.size(); t++) {
            const int t2 = T[t][0], t3 = T[t][1], span = T[t][2], end = 20+span; Set s; std::mt19937 rng(7+t);
            auto add = [&](int x, int y) { if (x < 60 || y > end-40 || y-x < 40) return; s.x.push_back({20,x,y,end}); s.d.push_back({x-t2,y-t3}); };
            for (int i = -20; i <= 20; i += 2) for (int j = -20; j <= 20; j += 2) add(t2+i, t3+j);
            for (int i = -10; i <= 10; i += 5) for (int j = -10; j <= 10; j += 5) if (i%2 || j%2) add(t2+i, t3+j);
            for (auto& p : pairs) for (int k = -p[1]; k <= p[1]; k += std::max(1,p[1]/10)) { add(t2+k,t3+p[1]); add(t2+k,t3-p[1]); add(t2+p[1],t3+k); add(t2-p[1],t3+k); }
            const int g = std::max(8, span/60); for (int x = 60; x <= end-80; x += g) for (int y = x+40; y <= end-40; y += g) add(x, y);
            curves(s, m, w.p, span);
            const auto rise = w.p ? std::vector<int>{20,t2,t3,end} : stem(m, {20,t2,t3,end}, 1, Len(span)-100);
            if (rise.size() != 4) continue; std::array<int,4> sync{rise[3]-rise[0],rise[3]-rise[1],rise[3]-rise[2],0};
            Set mine; if (full) { mine.x = all.x; mine.len = all.len; for (auto& x : all.x) mine.d.push_back({x[1]-t2,x[2]-t3}); }
            for (auto& p : pairs) {
                auto o = sync; Score best = score(s, o, p[0], p[1]); const double first = best.m;
                for (int it = 0; it < 40; it++) { auto from = o; Score b = best;
                    for (int j = 0; j < 3; j++) for (int d : {-8,-4,-2,-1,1,2,4,8}) { auto n = from; n[j] += d; if (!(n[0] > n[1] && n[1] > n[2] && n[2] > 0)) continue; auto z = score(s, n, p[0], p[1]); if (z.m > b.m) { b = z; o = n; } }
                    if (!(b.m > best.m)) break; best = b; }
                int checked = 0; Score f = best;
                if (full) { checked = all.x.size(); double A = 9, B = 0; for (size_t i = 0; i < all.x.size(); i++) { const int d = std::max(std::abs(mine.d[i][0]), std::abs(mine.d[i][1])); if (d > p[0] && d < p[1]) continue; float e, l; peak(&all.b[i*all.len], all.len, o, 520, e, l); if (d <= p[0]) { A = std::min(A, double(l)); B = std::max(B, double(e)); } else B = std::max(B, double(std::max(e,l))); } f = {(A-B)/(A+B),A,B}; }
                #pragma omp critical
                { printf("%s;%d;%d;%d;%d;%d;%.1f;%.9f;%d;%d;%d;%.1f;%d;%.1f\n", w.n, t2, t3, span, p[0], p[1], best.m*1e6, (f.A+f.B)/2, o[0], o[1], o[2], first*1e6, checked, f.m*1e6); fflush(stdout); }
            }
        }
    }
}
