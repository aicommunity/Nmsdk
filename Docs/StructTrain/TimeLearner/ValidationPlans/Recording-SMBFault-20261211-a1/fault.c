#define _GNU_SOURCE
#include <unistd.h>
#include <sys/uio.h>
#include <dlfcn.h>
#include <fcntl.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static ssize_t (*real_write)(int,const void*,size_t);
static ssize_t (*real_writev)(int,const struct iovec*,int);
static int (*real_close)(int);
static const char *target,*arm,*logfile,*mode;
static unsigned calls;
__attribute__((constructor)) static void init(void){
 real_write=dlsym(RTLD_NEXT,"write");real_writev=dlsym(RTLD_NEXT,"writev");real_close=dlsym(RTLD_NEXT,"close");
 target=getenv("NMREC_FAULT_TARGET");arm=getenv("NMREC_FAULT_ARM");logfile=getenv("NMREC_FAULT_LOG");mode=getenv("NMREC_FAULT_MODE");
}
static int selected(int fd){
 if(!target||!arm||!mode||access(arm,F_OK))return 0;
 char proc[64],path[4096];snprintf(proc,sizeof(proc),"/proc/self/fd/%d",fd);
 ssize_t n=readlink(proc,path,sizeof(path)-1);if(n<0)return 0;path[n]=0;return strcmp(path,target)==0;
}
static void record(const char* operation){
 if(!logfile)return;int fd=open(logfile,O_WRONLY|O_CREAT|O_APPEND,0600);if(fd<0)return;
 real_write(fd,operation,strlen(operation));real_write(fd,"\n",1);real_close(fd);
}
static int action(int fd){
 if(!selected(fd)||!strcmp(mode,"close"))return 0;
 if(!strcmp(mode,"slow")){struct timespec t={0,2000000};nanosleep(&t,0);record("owned_target_delayed_2ms");return 0;}
 if(strcmp(mode,"short_eio"))return 0;
 if(calls++==0){record("owned_target_short_write_17bytes");return 1;}
 record("owned_target_injected_EIO");errno=EIO;return -1;
}
ssize_t write(int fd,const void* p,size_t n){int a=action(fd);if(a<0)return -1;return real_write(fd,p,a>0&&n>17?17:n);}
ssize_t writev(int fd,const struct iovec* v,int n){int a=action(fd);if(a<0)return -1;if(a>0&&n>0)return real_write(fd,v[0].iov_base,v[0].iov_len>17?17:v[0].iov_len);return real_writev(fd,v,n);}
int close(int fd){int chosen=selected(fd)&&!strcmp(mode,"close");int r=real_close(fd);if(chosen){record("owned_target_injected_close_EIO_after_real_close");errno=EIO;return -1;}return r;}
