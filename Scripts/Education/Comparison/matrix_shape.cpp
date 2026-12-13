// Same numerical checks on each header, using the current MMatrixSize interface.
#include <cmath>
#include <cstddef>
#include <iostream>
#include "MDMatrix.h"
#include "MDVector.h"

using namespace RDK;

int main()
{
    const double original[] = {7., 8., 9., 10.};
    const double replacement[] = {4., 3., 2., 1.};
    for (const auto& dim : {MMatrixSize(-1,2), MMatrixSize(2,-1), MMatrixSize(-1,-1),
                            MMatrixSize(0,2), MMatrixSize(2,0), MMatrixSize(2,2)}) {
        int rows=dim[0], cols=dim[1];
        const bool valid=rows>=0 && cols>=0;
#ifdef CHECK_SIZED_CTOR
        const int limit=7;
#else
        const int limit=4;
#endif
        for(int variant=0;variant<limit;++variant){
            MDMatrix<double> m(2,2,original);
            bool ok=true;
            switch(variant){
              case 0: ok=m.Resize(dim)==valid; break;
              case 1: m.Assign(rows,cols,13.); break;
              case 2: m.Assign(rows,cols,replacement); break;
              case 3: m.Assign(rows,cols,static_cast<const void*>(replacement)); break;
#ifdef CHECK_SIZED_CTOR
              case 4: ok=m.Assign(dim,replacement)==valid; break;
              case 5: ok=m.Assign(dim,13.)==valid; break;
              case 6: ok=m.Assign(dim,static_cast<const void*>(replacement))==valid; break;
#endif
            }
            ok=ok && m.GetRows()==(valid?rows:2) && m.GetCols()==(valid?cols:2);
            if(m.GetRows()==2 && m.GetCols()==2)
                for(int i=0;i<4;i++)
                    ok=ok && m.Data[i]==(!valid||variant==0?original[i]:(variant==1||variant==5)?13.:replacement[i]);
            std::cout<<rows<<','<<cols<<','<<variant<<','<<ok<<'\n';
        }
    }
    for(int n: {-1,0,4}) {
        for(int variant=0;variant<4;++variant){
            MDVector<double> v;
            v.Assign(4,original);
            bool ok=true;
            switch(variant){
              case 0: ok=v.Resize(MMatrixSize(std::vector<int>{n}))==(n>=0); break;
              case 1: v.Assign(n,13.); break;
              case 2: v.Assign(n,replacement); break;
              case 3: v.Assign(n,static_cast<const void*>(replacement)); break;
            }
            ok=ok && v.GetRows()==(n<0?4:n);
            if(v.GetRows()==4)
                for(int i=0;i<4;i++)
                    ok=ok && v.Data[i]==(n<0||variant==0?original[i]:variant==1?13.:replacement[i]);
            std::cout<<n<<",1,"<<variant+7<<','<<ok<<'\n';
        }
    }
#ifdef CHECK_SIZED_CTOR
    MDMatrix<double> m(MMatrixSize(2,2),13.);
    if(m(0,0)!=13.)return 4;
#endif
#ifdef CHECK_COORDINATES
    MDVector<double> a(0.01,1e-9,-.07),b(0.01,1e-9,-.07,1.2345678901234567);
    if(a.GetRows()!=3||b.GetRows()!=4||b(3)!=1.2345678901234567)return 5;
    if(a(0)!=.01||a(1)!=1e-9||a(2)!=-.07)return 6;
    for(int i=0;i<3;++i)if(a(i)!=b(i))return 7;
#endif
    return 0;
}
