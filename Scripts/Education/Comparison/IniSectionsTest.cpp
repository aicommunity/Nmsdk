// Compile as a standalone test, selecting the Rdk version via /I.
#include <map>
#include "UIniFile.h"
#include <iostream>

int main(int argc,char** argv) {
    if(argc!=2) return 2;
    const std::string path=argv[1];
    using Ini=RDK::UIniFile<char>;
    int errors=0;
    auto test=[&](const char* label,bool ok) {
        std::cout<<label<<","<<(ok?"pass":"fail")<<std::endl;
        if(!ok) ++errors;
    };
    {
        std::ofstream out(path);
        out<<"[first]\nx=one\n[middle]\nx=two\n[last]\nx=three\n[first]\nx=duplicate\n";
        if(!out) return 2;
    }
    Ini file;
    if(!file.LoadFromFile(path)) return 2;
    test("first",file("first","x","")=="one");
    test("later",file("last","x","")=="three");
    test("middle",file("middle","x","")=="two");
    std::vector<std::string> keys;
    test("enumerate",file.GetVariableList("last",keys) && keys==std::vector<std::string>{"x"});
    Ini renamed;
    renamed.LoadFromFile(path);
    test("rename section",renamed.Rename("first","new") && renamed("new","x","")=="one");
    Ini field;
    field.LoadFromFile(path);
    test("rename variable",field.Rename("first","x","y") && field("first","y","")=="one");
    Ini other;
    other.LoadFromFile(path);
    other.Check("first","x");
    other.Delete();
    test("delete all",other.GetLines().empty());
    {
        std::ofstream out(path);
        out<<"[replacement]\nx=second\n";
    }
    test("reload",file.LoadFromFile(path) && file("replacement","x","")=="second");
#ifndef INI_COMMON_ONLY
    // Run stateful copy/edit scenarios only after the simple cases pass.
    if(errors) return 1;
    Ini copy(file),assigned;
    assigned=file;
    file.Add("replacement","x","updated");
    test("copies",copy("replacement","x","")=="second" && assigned("replacement","x","")=="second");
    test("copy validation",!copy.Add("bad]section") && !assigned.Add("replacement","bad=name",""));
    assigned=assigned;
    test("self assignment",assigned("replacement","x","")=="second");
    test("delete variable",assigned.Delete("replacement","x") && !assigned.Check("replacement","x"));
    test("delete absent",assigned.Delete("replacement","x") && assigned.Check("replacement"));
    test("insert",file.Add("another","y","value") && file("another","y","")=="value");
    test("delete section",file.Delete("replacement") && !file.Check("replacement","x") && file.Check("another","y"));
    for(int i=0;i<3;++i) {
        std::ofstream out(path);
        for(int j=0;j<800;++j) out<<"["<<j<<"]\nValue="<<i*800+j<<"\n";
        out.close();
        bool correct=file.LoadFromFile(path);
        for(int j=0;j<800;++j) correct &= file(std::to_string(j),"Value","")==std::to_string(i*800+j);
        test("800 sections",correct);
    }
    test("missing file",!file.LoadFromFile(path+".absent") && !file.Check("0","Value"));
#endif
    return errors?1:0;
}
