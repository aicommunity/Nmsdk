// Полный перебор 72 771 пачки для решений с допуском (два свободных интервала). Аргументы: accept reject.
#include "packet_model.hpp"
using namespace audit;
int main(int, char** argv) {
    const int a = atoi(argv[1]), r = atoi(argv[2]); const auto x = grid(); puts("task;methods;kind;accept_n;reject_n;errors;margin_ppm;threshold");
    for (auto& m : read(std::cin)) {
        const auto p = run(m, x); double A = 9, B = 0; int na = 0, nr = 0, e = 0;
        for (size_t i = 0; i < x.size(); i++) { const int d = std::max(std::abs(x[i][1]-m.t2), std::abs(x[i][2]-m.t3));
            if (d <= a) { na++; A = std::min(A, p[i].late); B = std::max(B, p[i].early); e += p[i].late < m.thr || p[i].early >= m.thr; } else if (d >= r) { nr++; B = std::max(B, p[i].all); e += p[i].all >= m.thr; } }
        printf("%s;%s;%c;%d;%d;%d;%.1f;%.9f\n", m.task.c_str(), m.name.c_str(), m.kind, na, nr, e, (A-B)/(A+B)*1e6, (A+B)/2); fflush(stdout);
    }
}
