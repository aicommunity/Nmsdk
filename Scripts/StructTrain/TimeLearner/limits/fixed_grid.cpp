// A single pass over inputs of a frozen circuit. No parameter search.
#include "../audits/packet_20261222/packet_model.hpp"
#include <iomanip>
int main() {
    using namespace audit;
    const auto models = read(std::cin);
    const auto inputs = grid();
    if (models.size()!=1 || inputs.size()!=72771) return 2;
    const Model& model = models.front();
    if ((model.kind!='D' && model.kind!='A') || !(model.thr>0 && model.thr<1)) return 3;
    const auto data = run(model,inputs,1,1600);
    std::cout << std::setprecision(17);
    for (size_t i=0;i<inputs.size();++i) {
        const auto& p = data[i];
        if (!std::isfinite(p.all) || p.all!=std::max({p.early,p.response,p.tail})) return 4;
        std::cout<<inputs[i][1]<<' '<<inputs[i][2]<<' '<<p.early<<' '<<p.response<<' '<<p.tail<<' '<<p.at<<'\n';
    }
    return std::cout ? 0 : 5;
}
