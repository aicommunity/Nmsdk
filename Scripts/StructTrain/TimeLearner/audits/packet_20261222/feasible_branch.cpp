// Достижимый запас дендритной модели в задаче с допуском. Одна ветвь, четыре контакта:
// подбираются сечения трёх контактов и проводимости всех четырёх (1–4 номинала), ёмкости номинальные.
// Вход: "T t2 t3 span". Аргументы: пары a:r. Итог проверяется полным перебором при span=500.
#include "packet_model.hpp"
#include <cstring>
#include <random>
using namespace audit;
struct Set { std::vector<Train> x; std::vector<int> d; };
struct Score { double m = -9, A = 9, B = 0; };
static Score score(const Model& m, const Set& s, int a, int r, int S) {
    Score z; std::vector<Train> x; std::vector<char> ok; Peaks p[W];
    for (size_t i = 0; i <= s.x.size(); i++) {
        if (i < s.x.size() && (s.d[i] <= a || s.d[i] >= r)) { x.push_back(s.x[i]); ok.push_back(s.d[i] <= a); }
        if (x.size() == W || (i == s.x.size() && !x.empty())) {
            branch(m, x.data(), x.size(), p, 1, S);
            for (size_t k = 0; k < x.size(); k++) if (ok[k]) { z.A = std::min(z.A, p[k].late); z.B = std::max(z.B, p[k].early); } else z.B = std::max(z.B, p[k].all);
            x.clear(); ok.clear();
        }
    }
    z.m = (z.A-z.B)/(z.A+z.B); return z;
}
int main(int argc, char** argv) {
    std::vector<std::array<int,2>> pairs; for (int i = 1; i < argc; i++) { int a, r; sscanf(argv[i], "%d:%d", &a, &r); pairs.push_back({a,r}); }
    std::vector<std::array<int,3>> T; char c; std::array<int,3> q; while (std::cin >> c >> q[0] >> q[1] >> q[2]) T.push_back(q);
    const int J = T.size()*pairs.size();
    puts("t2;t3;span;accept;reject;margin_ppm;threshold;s1;s2;s3;g1;g2;g3;g4;start_margin_ppm;steps;check_margin_ppm");
    #pragma omp parallel for schedule(dynamic,1)
    for (int job = 0; job < J; job++) {
        const auto t = T[job/pairs.size()]; const auto pr = pairs[job%pairs.size()]; const int a = pr[0], r = pr[1], end = 20+t[2], S = end+400+t[2]/2;
        Set s; auto add = [&](int x, int y) { if (x < 60 || y > end-40 || y-x < 40) return; s.x.push_back({20,x,y,end}); s.d.push_back(std::max(std::abs(x-t[0]), std::abs(y-t[1]))); };
        for (int i : {-a,0,a}) for (int j : {-a,0,a}) add(t[0]+i, t[1]+j);
        for (int k = -2; k <= 2; k++) { add(t[0]+k*r/2,t[1]+r); add(t[0]+k*r/2,t[1]-r); if (std::abs(k) < 2) { add(t[0]+r,t[1]+k*r/2); add(t[0]-r,t[1]+k*r/2); } }
        for (int k : {2,4}) for (int i : {-1,0,1}) for (int j : {-1,0,1}) if (i||j) add(t[0]+i*k*r, t[1]+j*k*r);
        const int g = std::max(20, t[2]/20); for (int x = 60; x <= end-80; x += g) for (int y = x+40; y <= end-40; y += g) add(x, y);
        for (int x = 60; x <= end-80; x += g/2) { add(x, t[1]); add(t[0], x+40); }
        const double unit = 1e7/Nominal; Score best; Model bm; double first = -9; int steps = 0;
        for (int start = 0; start < 2; start++) {
            Model m; m.kind = 'D'; int k[3] = {1+(end-20)/4, 1+(end-t[0])/4, 1+(end-t[1])/4}; double w[4] = {start ? 3. : 1., start ? 2. : 1., start ? 1.5 : 1., 1.};
            auto make = [&](const int* k, const double* w) { m.end = k[0]; m.contacts = {{k[0],w[0]*unit},{k[1],w[1]*unit},{k[2],w[2]*unit},{1,w[3]*unit}}; return m; };
            if (k[0] > 511) k[0] = 511;
            auto cur = score(make(k,w), s, a, r, S); if (!start) first = cur.m;
            for (int it = 0; it < 30; it++) {
                int nk[3]; double nw[4]; Score b = cur; std::copy(k,k+3,nk); std::copy(w,w+4,nw);
                for (int j = 0; j < 7; j++) for (double d : j < 3 ? std::vector<double>{-6,-2,-1,1,2,6} : std::vector<double>{.6,.9,1.1,1.6}) {
                    int x[3]; double y[4]; std::copy(k,k+3,x); std::copy(w,w+4,y);
                    if (j < 3) x[j] += int(d); else y[j-3] = std::clamp(y[j-3]*d, 1., 4.);
                    if (!(x[0] >= x[1] && x[1] > x[2] && x[2] > 1 && x[0] <= 512)) continue;
                    auto z = score(make(x,y), s, a, r, S); if (z.m > b.m) { b = z; std::copy(x,x+3,nk); std::copy(y,y+4,nw); }
                }
                if (!(b.m > cur.m+1e-7)) break; cur = b; std::copy(nk,nk+3,k); std::copy(nw,nw+4,w); steps++;
            }
            if (cur.m > best.m) { best = cur; bm = make(k,w); }
        }
        double chk = NAN; if (t[2] == 500) { Set f; f.x = grid(); for (auto& x : f.x) f.d.push_back(std::max(std::abs(x[1]-t[0]), std::abs(x[2]-t[1]))); auto z = score(bm, f, a, r, 1400); chk = z.m; best.A = z.A; best.B = z.B; }
        #pragma omp critical
        { printf("%d;%d;%d;%d;%d;%.1f;%.9f;%d;%d;%d;%.4f;%.4f;%.4f;%.4f;%.1f;%d;%.1f\n", t[0], t[1], t[2], a, r, best.m*1e6, (best.A+best.B)/2, bm.contacts[0].first, bm.contacts[1].first, bm.contacts[2].first,
            bm.contacts[0].second/unit, bm.contacts[1].second/unit, bm.contacts[2].second/unit, bm.contacts[3].second/unit, first*1e6, steps, chk*1e6); fflush(stdout); }
    }
}
