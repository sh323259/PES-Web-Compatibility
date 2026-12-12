// SPDX-License-Identifier: MIT
// Synthetic Win32 arithmetic, branch and memory workloads. No input files.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
typedef unsigned int U;
static U cells[16384];
static volatile U seed=0x13579bdf;
static void hex(char *p,U v) {
    for(int i=7;i>=0;i--){p[i]="0123456789abcdef"[v&15]; v>>=4;}
}
static void emit(U mode,U pass,U ticks,U answer){
    char line[]="CPU46 00000000 00000000 00000000 00000000";
    hex(line+6,mode); hex(line+15,pass); hex(line+24,ticks); hex(line+33,answer);
    OutputDebugStringA(line);
}
__attribute__((noinline)) static U integer(U x) {
    for(U i=0;i<600000;i++){
        x^=x<<13; x^=x>>17; x^=x<<5;
        x+=i;
    }
    return x;
}
__attribute__((noinline)) static U branch(U x) {
    for(U i=0;i<400000;i++){
        if(x&128) x=(x*33)^i;
        else x=(x>>3)+0x9e3779b9;
    }
    return x;
}
__attribute__((noinline)) static U memory(U x) {
    for(U i=0;i<16384;i++) cells[i]=i;
    for(U i=0;i<300000;i++){
        U j=x&16383;
        x=(cells[j]^x)*1664525+1013904223;
        cells[j]=x+i;
    }
    return x;
}
__attribute__((noinline)) static U floating(U x) {
    volatile double a=(double)(x&255);
    for(U i=0;i<100000;i++) a=a*0.875+(double)(i&255);
    return (U)(a*65536.0);
}
void start(void){
    LARGE_INTEGER f,t0,t1;
    QueryPerformanceFrequency(&f);
    emit(99,0,f.LowPart,f.HighPart);
    for(U pass=0;pass<10;pass++){
        for(U k=0;k<4;k++){
            U mode=(k+pass)&3;
            emit(50+mode,pass,0,0);
            QueryPerformanceCounter(&t0);
            U x=seed;
            U result=mode==0?integer(x):mode==1?branch(x):mode==2?memory(x):floating(x);
            QueryPerformanceCounter(&t1);
            emit(mode,pass,t1.LowPart-t0.LowPart,result);
            Sleep(5);
        }
    }
    for(;;) Sleep(100);
}
