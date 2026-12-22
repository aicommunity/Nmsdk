// Diagnostic on the original teaching records of a rejected circuit.
// No test panel is read. The first and fourth fronts are fixed at 20 and 520.
#include "../audits/packet_20261222/packet_model.hpp"
#include <iomanip>
int main(int argc, char **argv) {
    using namespace audit;
    const auto models = read(std::cin);
    if (models.size()!=1 || argc<3 || argc%2==0) return 2;
    std::vector<Train> inputs;
    for (int i=1;i<argc;i+=2) {
        const int a=std::stoi(argv[i]), b=std::stoi(argv[i+1]);
        if (a<60 || b<a+40 || b>480) return 3;
        inputs.push_back({20,a,b,520});
    }
    const auto data=run(models.front(), inputs, 1, 1600);
    if (data.size()!=inputs.size()) return 4;
    std::cout << std::setprecision(17);
    for (size_t i=0;i<data.size();++i) {
        const auto& p=data[i];
        if (!std::isfinite(p.all) || p.all!=std::max({p.early,p.response,p.tail})) return 5;
        std::cout << p.early << ' ' << p.response << ' ' << p.tail;
        if (models.front().kind=='A') {
            for (int k:stem(models.front(),inputs[i],1,1600)) std::cout << ' ' << k;
        }
        std::cout << '\n';
    }
    return std::cout ? 0 : 6;
}
