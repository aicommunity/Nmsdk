#pragma once

// Read back the published project while RDK still owns the directory locks
// and can undo the entire write. Never return local paths to the HTTP client.
#include "../../Rdk/Core/Application/UApplication.h"
#include "../../Rdk/Core/Application/VerifiedSave.h"
#include "../../Rdk/Core/Utilities/USupport.h"
#include <QCryptographicHash>
#include <QFile>
#include <QJsonArray>
#include <QJsonObject>
#include <algorithm>
#include <filesystem>
#include <optional>
#include <set>

namespace NMSDK::portal::stored {
namespace fs=std::filesystem;
using Xml=RDK::USerStorageXML;

inline bool selectOnly(Xml& xml,const std::string& name)
{
    return xml.GetNumNodes(name)==1 && xml.SelectNode(name);
}

// A missing, malformed or repeated value must never be treated as 0 or -1.
// A successful load of the complete system alone would hide a disagreement
// because RDK applies the parameter document after loading the model.
inline bool channelDocument(Xml& xml,const char* root,const std::optional<double>& expected,
                            std::pair<std::string,std::string>& identity)
{
    if (xml.GetNodeName()!=root || xml.GetNumNodes()!=1) return false;
    const auto name=xml.GetNodeAttribute("ModelName");
    if (name.empty() || !xml.SelectNode(0) || xml.GetNodeName()!=name) return false;
    identity={name,xml.GetNodeAttribute("Class")};
    if (identity.second.empty()) return false;
    if (!expected) return true;
    double value=0;
    return selectOnly(xml,"Components") && selectOnly(xml,"PGenerator") &&
           xml.GetNodeAttribute("Class")=="NPGenerator" && selectOnly(xml,"Parameters") &&
           selectOnly(xml,"Amplitude") && xml.GetNumNodes()==0 &&
           RDK::ParseXmlNumber(xml.GetNodeText(),value) && value==*expected;
}

inline QString nativePath(const fs::path& path)
{
#ifdef _WIN32
    return QString::fromStdWString(path.native());
#else
    return QFile::decodeName(path.c_str());
#endif
}

struct Proof {
    QString digest;
    int files=0;
};

class Reader {
    const std::vector<fs::path>& paths;
    const fs::path base;
    const bool copy;
    std::set<size_t> seen;
    QCryptographicHash digest{QCryptographicHash::Sha256};

    // Allow only files actually written by this transaction. Directories
    // and filename spelling are resolved as in UApplication::SaveProject.
    fs::path target(const std::string& name,bool relative=false) const
    {
        const fs::path path(name);
        if (name.empty() || name.find('\0')!=std::string::npos ||
            (copy && (path!=path.filename() || name.find_first_of("/\\:")!=std::string::npos)))
            return {};
        return relative || path==path.filename()?base/path:path;
    }

    bool read(const QByteArray& role,const fs::path& file,Xml* xml=nullptr,
              const std::string* expected=nullptr)
    {
        if (file.empty() || fs::symlink_status(file).type()!=fs::file_type::regular) return false;
        const auto absolute=fs::canonical(file);
        const auto it=std::find(paths.begin(),paths.end(),absolute);
        if (it==paths.end() || !seen.insert(size_t(it-paths.begin())).second) return false;
        QFile input(nativePath(*it));
        if (!input.open(QIODevice::ReadOnly)) return false;
        const auto bytes=input.readAll();
        if (input.error()!=QFile::NoError || bytes.size()!=input.size() || (role=="settings" && bytes.isEmpty()) ||
            (expected && (size_t(bytes.size())!=expected->size() ||
                          !std::equal(bytes.cbegin(),bytes.cend(),expected->cbegin())))) return false;
        if (xml && (bytes.isEmpty() || bytes.contains('\0') || !xml->Load(bytes.toStdString(),""))) return false;
        digest.addData(role+":"+QCryptographicHash::hash(bytes,QCryptographicHash::Sha256).toHex()+"\n");
        return true;
    }

public:
    Reader(const std::vector<fs::path>& files,bool independent)
        :paths(files),base(files.at(0).parent_path()),copy(independent) {}

    bool verify(const RDK::TProjectConfig& desired,const QJsonArray& rows,int selected,Proof& result)
    {
        const int count=desired.NumChannels;
        if (count<=0 || rows.size()!=count || size_t(count)!=desired.ChannelsConfig.size() ||
            selected<0 || selected>=count || paths.size()!=size_t(5+count*(desired.ProjectAutoSaveStatesFlag?3:2)))
            return false;

        Xml project,history,layout;
        if (!read("project",paths.front(),&project) || project.GetNodeName()!="Project" ||
            !selectOnly(project,"MultiGeneral") || project.GetNumNodes("SelectedChannelIndex")!=1 ||
            project.ReadInteger("SelectedChannelIndex",-1)!=selected) return false;
        project.SelectRoot();
        if (!selectOnly(project,"Channels") || project.GetNumNodes()!=count) return false;
        for (int i=0;i<count;++i) {
            if (!selectOnly(project,RDK::sntoa(i,2)) || project.GetNumNodes("ModelFileName")!=1 ||
                project.GetNumNodes("ParametersFileName")!=1 ||
                (desired.ProjectAutoSaveStatesFlag && project.GetNumNodes("StatesFileName")!=1)) return false;
            project.SelectUp();
        }

        RDK::UProject reopened;
        if (!reopened.ReadFromXml(project)) return false;
        const auto& actual=reopened.GetConfig();
        if (actual.NumChannels!=count || actual.ChannelsConfig.size()!=size_t(count) ||
            actual.ProjectAutoSaveFlag!=desired.ProjectAutoSaveFlag ||
            actual.ProjectAutoSaveStatesFlag!=desired.ProjectAutoSaveStatesFlag ||
            actual.InterfaceFileName!=desired.InterfaceFileName ||
            actual.DescriptionFileName!=desired.DescriptionFileName) return false;
        if (!read("history",base/"History.xml",&history) || history.GetNodeName()!="History" ||
            history.GetNumNodes("save_point_"+history.GetNodeAttribute("Size"))!=1 ||
            !read("interface",target(actual.InterfaceFileName),&layout) || layout.GetNodeName()!="Interfaces" ||
            layout.GetNumNodes("UGEngineControllWidget")!=1 ||
            !read("settings",base/"settings.qt") ||
            !read("description",target(actual.DescriptionFileName,true),nullptr,&desired.ProjectDescription))
            return false;

        for (int i=0;i<count;++i) {
            const auto& a=actual.ChannelsConfig[i];
            const auto& e=desired.ChannelsConfig[i];
            if (a.ModelFileName!=e.ModelFileName || a.ParametersFileName!=e.ParametersFileName ||
                a.UseIndTimeStepFlag!=e.UseIndTimeStepFlag || a.FractionalModelTime!=e.FractionalModelTime ||
                (actual.ProjectAutoSaveStatesFlag && a.StatesFileName!=e.StatesFileName)) return false;
            const auto row=rows.at(i).toObject();
            if (row.value("index").toInt(-1)!=i) return false;
            const auto amplitude=row.value("amplitude");
            std::optional<double> expected;
            if (amplitude.isDouble()) expected=amplitude.toDouble();
            else if (!amplitude.isNull()) return false;
            const auto index=QByteArray::number(i);
            Xml model,parameters;
            std::pair<std::string,std::string> first,second;
            if (!read("model/"+index,target(a.ModelFileName),&model) ||
                !channelDocument(model,"Save",expected,first) ||
                !read("parameters/"+index,target(a.ParametersFileName),&parameters) ||
                !channelDocument(parameters,"SaveProperties",expected,second) || first!=second)
                return false;
            if (actual.ProjectAutoSaveStatesFlag) {
                Xml states;
                if (!read("states/"+index,target(a.StatesFileName),&states) ||
                    states.GetNodeName()!="SaveProperties") return false;
            }
        }
        if (seen.size()!=paths.size()) return false;
        result={QString::fromLatin1(digest.result().toHex()),int(seen.size())};
        return true;
    }
};
} // namespace NMSDK::portal::stored
