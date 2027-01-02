#pragma once
#include <QCoreApplication>
#include <QTimer>
#include <cstdio>
#ifdef Q_OS_WIN
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#else
#include <cerrno>
#include <poll.h>
#include <sys/stat.h>
#include <unistd.h>
#endif

namespace NMSDK::portal {
// Only available to an explicitly launched, locally supervised instance.
// No additional port, project address, path, process id or remote command.
class SetupChannel final {
    QTimer timer_;
    bool pending_=false, gone_=false;
    int request() const {
        char c=0;
#ifdef Q_OS_WIN
        DWORD n=0;
        HANDLE input=GetStdHandle(STD_INPUT_HANDLE);
        if (!PeekNamedPipe(input,nullptr,0,nullptr,&n,nullptr)) return -1;
        if (!n) return 0;
        if (!ReadFile(input,&c,1,&n,nullptr) || !n) return -1;
#else
        pollfd p{STDIN_FILENO,POLLIN,0};
        const int n=poll(&p,1,0);
        if (!n || (n<0 && errno==EINTR)) return 0;
        if (n<0 || ::read(STDIN_FILENO,&c,1)!=1) return -1;
#endif
        return c=='S'?1:0;
    }
public:
    static bool valid() {
#ifdef Q_OS_WIN
        return GetFileType(GetStdHandle(STD_INPUT_HANDLE))==FILE_TYPE_PIPE &&
               GetFileType(GetStdHandle(STD_OUTPUT_HANDLE))==FILE_TYPE_PIPE;
#else
        struct stat in{},out{};
        return !fstat(STDIN_FILENO,&in) && !fstat(STDOUT_FILENO,&out) &&
               (S_ISFIFO(in.st_mode)||S_ISSOCK(in.st_mode)) &&
               (S_ISFIFO(out.st_mode)||S_ISSOCK(out.st_mode));
#endif
    }
    template<class Check> void watch(Check check) {
        QObject::connect(&timer_,&QTimer::timeout,&timer_,[this,check] {
            if (pending_) return;
            const auto signal=gone_?-1:request();
            if (!signal) return;
            gone_=signal<0;
            pending_=true;
            check();
        });
        timer_.start(100);
    }
    void reply(bool idle) {
        pending_=false;
        if (!gone_) {
            std::puts(idle?"STOPPING":"BUSY");
            std::fflush(stdout);
        }
        if (idle) {
            timer_.stop();
            QCoreApplication::quit();
        } else if (gone_) timer_.setInterval(5000);
    }
};
}
