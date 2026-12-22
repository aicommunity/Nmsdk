// Полный список ложных ответов каждой модели (для оценки пропуска ошибок проверкой на 32 помехах).
#include "packet_model.hpp"
using namespace audit;
int main() { puts("task;methods;t2;t3;dt2;dt3;excess_ppm"); const auto x = grid();
    for (auto& m : read(std::cin)) { const auto p = run(m, x); for (size_t i = 0; i < x.size(); i++) if (p[i].all >= m.thr && (x[i][1] != m.t2 || x[i][2] != m.t3))
        printf("%s;%s;%d;%d;%d;%d;%.2f\n", m.task.c_str(), m.name.c_str(), x[i][1], x[i][2], x[i][1]-m.t2, x[i][2]-m.t3, (p[i].all-m.thr)/m.thr*1e6); } }
