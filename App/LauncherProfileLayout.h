#pragma once
#include <string>

namespace NMSDK::launcher {
inline std::string profileIni(const std::string& bin) {
    return "[General]\nAutoexecLastProjectFlag=0\nAutoStartProjectFlag=0\nLibrariesPath="+bin+
           "/\nClDescPath="+bin+"/ClDesc/\nConfigsMainPath="+bin+"/Configs/\nWatchPresetsPath="+bin+
           "/WatchPresets/\n\n[Server]\nAutostartServer=0\nBindAddress=127.0.0.1\n\n"
           "[Log]\nLogCreationMode=3\nDebugMode=0\nCoutLogMode=1\n";
}
}
