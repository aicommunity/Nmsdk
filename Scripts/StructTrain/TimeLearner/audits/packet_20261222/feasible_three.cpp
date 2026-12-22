// Достижимый запас, когда свободны все три интервала пачки и отвергаются пачки с пропущенным импульсом.
// Сдвиги трёх первых импульсов считаются относительно последнего. Приём: все |s|<=a. Отказ: хотя бы один |s|>=r.
// После поиска худшие пачки полной проверки добавляются в поисковый набор, до шести кругов.
// Вход: "T t2 t3 500". Аргументы: метод (A|D|P — точечный нейрон с задержками, Dh — D с половинной ёмкостью, A2|D2|P2 — свободны только два интервала), пары a:r.
#include "packet_model.hpp"
#include <random>
using namespace audit;
struct Set { std::vector<Train> x; std::vector<char> ok; };
static const int Last = 900;
static int Two = 0;  // 1: крайние импульсы закреплены, как в прежней задаче; свободны t2 и t3
static int Half = 0; // 1: ёмкость сечения вдвое меньше, расчёт с шагом 25 мкс
static Set make(const std::array<int,3>& rel, int a, int r, int randoms, unsigned seed, bool dense) {
    Set s; auto add = [&](std::array<int,3> q) { int d = 0; for (int i = 0; i < 3; i++) d = std::max(d, std::abs(q[i]-rel[i])); if (d > a && d < r) return;
        Train t{Last-q[0], Last-q[1], Last-q[2], Last}; if (t[0] < 1 || t[1]-t[0] < 24 || t[2]-t[1] < 24 || t[3]-t[2] < 24) return; s.x.push_back(t); s.ok.push_back(d <= a); };
    const std::vector<int> in = dense ? std::vector<int>{-a,-a/2,0,a/2,a} : std::vector<int>{-a,0,a};
    for (int i : in) if (!Two || !i) for (int j : in) for (int k : in) add({rel[0]+i,rel[1]+j,rel[2]+k});
    const std::vector<double> out = dense ? std::vector<double>{-1,-.5,0,.5,1} : std::vector<double>{-1,0,1};
    for (double m : dense ? std::vector<double>{1,1.3,2,3,5} : std::vector<double>{1,2.5}) for (double i : out) for (double j : out) for (double k : out)
        if ((!Two || !i) && std::max({std::fabs(i),std::fabs(j),std::fabs(k)}) == 1) add({rel[0]+int(i*m*r),rel[1]+int(j*m*r),rel[2]+int(k*m*r)});
    std::mt19937 g(seed); std::uniform_int_distribution<int> span(300, 800);
    for (int n = 0; n < randoms; n++) { const int L = Two ? 500 : span(g); std::uniform_int_distribution<int> u(Two ? 40 : 24, L-(Two ? 40 : 24)); int p = u(g), q = u(g); if (p < q) std::swap(p, q); if (!Two || p-q >= 40) add({L,p,q}); }
    if (Two) return s;
    Train t{Last-rel[0],Last-rel[1],Last-rel[2],Last}; for (int i = 0; i < 4; i++) { auto q = t; q.erase(q.begin()+i); s.x.push_back(q); s.ok.push_back(0); }
    return s;
}
struct Score { double m = -9, A = 9, B = 0; };
static Score score(const Model& m, const Set& s, bool point, std::vector<Peaks>* all = nullptr) {
    Score z; const int n = s.x.size(); Peaks p[W];
    for (int b = 0; b < n; b += W) { const int c = std::min(W, n-b);
        if (m.kind == 'D') branch(m, &s.x[b], c, p, 1+Half, Last+400);
        else for (int i = 0; i < c; i++) {
            if (!point) p[i] = axon(m, s.x[b+i], 1, Last+300);
            else { static thread_local std::vector<double> f, v; const int S = Last+300; f.assign(S, 0.); v.assign(S, 0.); body(s.x[b+i], Nominal, 1, f); for (int d : m.d) for (int k = d; k < S; k++) v[k] += f[k-d]/4; p[i] = Peaks(); for (int k = 0; k < S; k++) { p[i].all = std::max(p[i].all, v[k]); (k < s.x[b+i].back() ? p[i].early : p[i].late) = std::max(k < s.x[b+i].back() ? p[i].early : p[i].late, v[k]); } } }
        if (all) all->insert(all->end(), p, p+c);
        for (int i = 0; i < c; i++) if (s.ok[b+i]) { z.A = std::min(z.A, p[i].late); z.B = std::max(z.B, p[i].early); } else z.B = std::max(z.B, p[i].all); }
    z.m = (z.A-z.B)/(z.A+z.B); return z;
}
int main(int argc, char** argv) {
    Half = argv[1][1] == 'h'; Two = argv[1][1] == '2'; const char kind = argv[1][0]; const bool point = kind == 'P'; std::vector<std::array<int,2>> pairs; for (int i = 2; i < argc; i++) { int a, r; sscanf(argv[i], "%d:%d", &a, &r); pairs.push_back({a,r}); }
    std::vector<std::array<int,3>> T; char c; std::array<int,3> q; while (std::cin >> c >> q[0] >> q[1] >> q[2]) T.push_back(q);
    puts("model;t2;t3;accept;reject;margin_ppm;check_margin_ppm;threshold;p1;p2;p3;g1;g2;g3;g4");
    #pragma omp parallel for schedule(dynamic,1)
    for (int job = 0; job < int(T.size()*pairs.size()); job++) {
        const auto t = T[job/pairs.size()]; const auto pr = pairs[job%pairs.size()]; const std::array<int,3> rel{500, 520-t[0], 520-t[1]};
        Set s = make(rel, pr[0], pr[1], 200, 11, false); const Set full = make(rel, pr[0], pr[1], 20000, 12, true); const double unit = 1e7/Nominal; Score best, f; Model bm; int bk[3]; double bw[4]; int rounds = 0; double worst = -9; Model keep;
        for (int start = 0; start < (kind == 'D' ? 2 : 1)+6; start++) {
            const int seeds = kind == 'D' ? 2 : 1; const bool again = start >= seeds; if (again) { // добавить худшие пачки и продолжить от лучшего решения
                std::vector<Peaks> pk; f = score(bm, full, point, &pk); if (f.m > worst) { worst = f.m; keep = bm; }
                if (f.m > best.m-1e-4) break;
                std::vector<std::pair<double,int>> v; for (size_t i = 0; i < pk.size(); i++) v.push_back({full.ok[i] ? std::max(f.B-pk[i].late, pk[i].early-f.B)-(f.B-f.A) : pk[i].all-f.B, int(i)});
                std::partial_sort(v.begin(), v.begin()+400, v.end(), std::greater<>()); for (int i = 0; i < 400; i += 6) { s.x.push_back(full.x[v[i].second]); s.ok.push_back(full.ok[v[i].second]); }
                best = Score(); rounds++; }
            int k[3]; double w[4] = {start == 1 ? 4. : 1.5, start == 1 ? 2.5 : 1.5, start == 1 ? 1.5 : 1., 1.}; Model m; m.kind = kind == 'D' ? 'D' : 'A'; m.gain = 2.1598832842500046; m.turn = .019279869369902336;
            if (Half) m.scales = {{0,600,.5}}; if (kind == 'D') for (int i = 0; i < 3; i++) k[i] = 1+rel[i]/(Half ? 2 : 4); else for (int i = 0; i < 3; i++) k[i] = rel[i];
            auto build = [&](const int* k, const double* w) { if (kind == 'D') { m.end = k[0]; m.contacts = {{k[0],w[0]*unit},{k[1],w[1]*unit},{k[2],w[2]*unit},{1,w[3]*unit}}; } else m.d = {k[0]+(point?0:40),k[1]+(point?0:40),k[2]+(point?0:40),point?0:40}; return m; };
            if (again) { std::copy(bk,bk+3,k); std::copy(bw,bw+4,w); }
            auto cur = score(build(k,w), s, point);
            for (int it = 0; it < 40; it++) { int nk[3]; double nw[4]; Score b = cur; std::copy(k,k+3,nk); std::copy(w,w+4,nw);
                for (int j = 0; j < (kind == 'D' ? 7 : 3); j++) for (double d : j > 2 ? std::vector<double>{.6,.9,1.1,1.6} : kind == 'D' ? std::vector<double>{-6,-2,-1,1,2,6} : std::vector<double>{-8,-3,-1,1,3,8}) {
                    int x[3]; double y[4]; std::copy(k,k+3,x); std::copy(w,w+4,y); if (j < 3) x[j] += int(d); else y[j-3] = std::clamp(y[j-3]*d, .5, 6.);
                    if (!(x[0] > x[1] && x[1] > x[2] && x[2] > 1 && (kind != 'D' || x[0] <= 512))) continue;
                    auto z = score(build(x,y), s, point); if (z.m > b.m) { b = z; std::copy(x,x+3,nk); std::copy(y,y+4,nw); } }
                if (!(b.m > cur.m+1e-7)) break; cur = b; std::copy(nk,nk+3,k); std::copy(nw,nw+4,w); }
            if (cur.m > best.m) { best = cur; bm = build(k,w); std::copy(k,k+3,bk); std::copy(w,w+4,bw); }
        }
        f = score(bm, full, point); if (f.m < worst) { bm = keep; f = score(bm, full, point); }
        #pragma omp critical
        { printf("%c;%d;%d;%d;%d;%.1f;%.1f;%.9f", kind, t[0], t[1], pr[0], pr[1], best.m*1e6, f.m*1e6, (f.A+f.B)/2); if (kind == 'D') printf(";%d;%d;%d;%.3f;%.3f;%.3f;%.3f\n", bm.contacts[0].first, bm.contacts[1].first, bm.contacts[2].first, bm.contacts[0].second/unit, bm.contacts[1].second/unit, bm.contacts[2].second/unit, bm.contacts[3].second/unit); else printf(";%d;%d;%d;1;1;1;1\n", bm.d[0], bm.d[1], bm.d[2]); fflush(stdout); }
    }
}
