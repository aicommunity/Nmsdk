"""Compile the two Rdk movement methods with bounds-checked slots in an isolated VS shell."""
from history import Path,lab,git,write,sp

support=r'''
#include <algorithm>
#include <climits>
#include <iostream>
#include <stdexcept>
#include <vector>
template<class T> using UEPtr=int;
int checked(long long n) {
 if(n<INT_MIN || n>INT_MAX)throw std::overflow_error("position");
 return int(n);
}
struct Slots {
 std::vector<int> data;
 int &operator[](int i){return data.at(i);}
};
struct UContainer {
 int NumComponents;
 Slots PComponents;
 int invalidated=0,reindexed=0;
 void InvalidateActiveComponentsCache(){ ++invalidated; }
 void RebuildComponentsIdIndex(){ ++reindexed; }
 bool SetComponentPosition(int,int);
 bool ChangeComponentPosition(int,int);
};
'''
main=r'''
int main(){
 for(bool absolute:{false,true})for(int n:{0,1,2,3,7,32}) {
  int trials=0,passed=0,range=0,arithmetic=0,other=0;
  for(int index=-1;index<=n;index++){
   std::vector<int> test{INT_MIN,INT_MIN+1,INT_MAX-1,INT_MAX};
   for(int step=-n-1;step<=n+1;step++)test.push_back(step);
   for(int arg:test){
    UContainer container{n,{}};
    for(int j=0;j<n;j++)container.PComponents.data.push_back(j);
    auto expected=container.PComponents.data;
    const bool valid=index>=0 && index<n;
    bool changed=false;
    if(valid){
     long long target=absolute?arg:(long long)index+arg;
     int pos=int(std::clamp(target,0LL,(long long)n-1));
     expected.erase(expected.begin()+index);
     expected.insert(expected.begin()+pos,index);
     changed=index!=pos;
    }
    ++trials;
    try{
     bool ok=absolute?container.SetComponentPosition(index,arg):container.ChangeComponentPosition(index,arg);
     bool caches=container.invalidated==container.reindexed && (!changed || container.invalidated==1)
                  && (valid || container.invalidated==0);
     if(ok==valid && container.PComponents.data==expected && caches)++passed;
     else ++other;
    } catch(const std::out_of_range&){++range;}
      catch(const std::overflow_error&){++arithmetic;}
   }
  }
  std::cout<<(absolute?"absolute":"relative")<<" "<<n<<" "<<trials<<" "<<passed
           <<" "<<range<<" "<<arithmetic<<" "<<other<<"\n";
 }
}
'''

def run():
    output=[]
    for label,revision in [('base','f0d6078d0a'),('parallel','2cfda44d73'),
                           ('current','62a2738226'),('selected','')]:
        file='Core/Engine/UContainer.cpp'
        source=(Path('Rdk')/file).read_text(encoding='utf8') if not revision else git(
            'Rdk' if label=='current' else lab/'Rdk.git','show',revision+':'+file)
        code=support
        for method in ('ChangeComponentPosition','SetComponentPosition'):
            i=source.index('bool UContainer::'+method+'(int')
            body=source[i:source.index('\n}',i)+2]
            # Trap nonrepresentable legacy intermediates before conversion to int.
            body=body.replace('int result=index+step;', 'int result=checked((long long)index+step);')
            body=body.replace('int step=new_position-index;', 'int step=checked((long long)new_position-index);')
            code+=body+'\n'
        folder=lab/'component-order'/label
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'test.cpp').write_text(code+main,encoding='utf8')
        sp.run(['cl','/nologo','/EHsc','/utf-8','/std:c++20','test.cpp'],cwd=folder,check=True)
        data=sp.check_output([folder/'test.exe'],timeout=60).decode().splitlines()
        assert len(data)==12
        for line in data:
            kind,*fields=line.split()
            n,total,passed,range_errors,overflow,other=map(int,fields)
            assert total==passed+range_errors+overflow+other
            if label in ('parallel','selected'):assert total==passed
            output.append([label,revision or 'work/nm-education',kind,n,total,passed,range_errors,overflow,other])
        print(label,[sum(x[i] for x in output[-12:]) for i in range(4,9)],flush=True)
    write('Component-Moves','version revision method size cases passed index_limit integer_limit other',output)

if __name__=='__main__':run()
