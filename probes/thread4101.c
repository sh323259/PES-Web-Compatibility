/* SPDX-License-Identifier: MIT. One worker; the main thread observes after join. */
#include <windows.h>
#ifdef HELPER
__declspec(dllexport) volatile DWORD trace;
__declspec(dllexport) volatile DWORD owner;
#else
__declspec(dllimport) extern volatile DWORD trace, owner;
#endif

static void record(DWORD digit) {
    DWORD id = GetCurrentThreadId();
    if (!owner) owner = id;
    trace = (id != owner || trace >= 10000000) ? 99999999 : trace*10 + digit;
}

static void NTAPI notify(void *base, DWORD reason, void *reserved) {
#ifdef HELPER
    if (reason == DLL_THREAD_ATTACH) record(1);
    if (reason == DLL_THREAD_DETACH) record(5);
#else
    if (reason == DLL_THREAD_ATTACH) record(3);
    if (reason == DLL_THREAD_DETACH) record(7);
#endif
}
static DWORD slot, initial=1;
static PIMAGE_TLS_CALLBACK list[]={notify,NULL};
__attribute__((used)) const IMAGE_TLS_DIRECTORY32 _tls_used={
    (DWORD)&initial,(DWORD)(&initial+1),(DWORD)&slot,(DWORD)list,0,0
};
#ifdef HELPER
BOOL WINAPI DllMain(HINSTANCE module,DWORD reason,LPVOID reserved) {
#ifdef INTEGRATED
    if (reason == DLL_PROCESS_ATTACH) trace=8;
#endif
    if (reason == DLL_THREAD_ATTACH) record(2);
    if (reason == DLL_THREAD_DETACH) record(6);
    return TRUE;
}
#elif !defined(INTEGRATED)
static DWORD WINAPI run(void *arg) {
    record(4);
    return (DWORD)arg;
}
void start(void) {
    DWORD tid=0, code=0;
    HANDLE h=CreateThread(NULL,0,run,(void*)73,CREATE_SUSPENDED,&tid);
    if (!h || trace || ResumeThread(h)!=1) ExitProcess(81);
    if (WaitForSingleObject(h,4000)!=WAIT_OBJECT_0) ExitProcess(82);
    if (!GetExitCodeThread(h,&code) || code!=73) ExitProcess(83);
    if (owner!=tid || tid==GetCurrentThreadId()) ExitProcess(84);
    CloseHandle(h);
    ExitProcess(trace);
}
#endif
