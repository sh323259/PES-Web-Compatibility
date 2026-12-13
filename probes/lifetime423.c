/* SPDX-License-Identifier: MIT. Synthetic dependency and TLS lifecycle checks. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#ifdef LEAF423
static DWORD counter;
__declspec(dllexport) DWORD __cdecl Tick423(void) { return ++counter; }
BOOL WINAPI DllMain(HINSTANCE m, DWORD reason, LPVOID p) { return TRUE; }
#elif defined(PARENT423)
__declspec(dllimport) DWORD __cdecl Tick423(void);
__declspec(dllexport) DWORD __cdecl Call423(void) { return Tick423(); }
BOOL WINAPI DllMain(HINSTANCE m, DWORD reason, LPVOID p) {
#ifdef DENY423
    if (reason == DLL_PROCESS_ATTACH) return FALSE;
#endif
    return TRUE;
}
#elif defined(TLS423)
static DWORD slot = 0xffffffff, initial = 423;
static PIMAGE_TLS_CALLBACK callbacks[] = {NULL};
__attribute__((used)) const IMAGE_TLS_DIRECTORY32 _tls_used = {
    (DWORD)&initial,(DWORD)(&initial+1),(DWORD)&slot,(DWORD)callbacks,0,0
};
__declspec(dllexport) DWORD __cdecl Index423(void) { return slot; }
BOOL WINAPI DllMain(HINSTANCE m, DWORD reason, LPVOID p) {
    if (reason == DLL_PROCESS_ATTACH) {
        (void)GetCurrentProcessId();
#ifdef DENY423
        return FALSE;
#endif
    }
    return TRUE;
}
#else
#define REQUIRE(expr,code) do { if (!(expr)) ExitProcess((i+1)*100+(code)); } while (0)
static DWORD call(HMODULE h, const char *name) {
    DWORD (__cdecl *fn)(void) = (void *)GetProcAddress(h,name);
    return fn ? fn() : 0xffffffff;
}
void start(void) {
    DWORD i = 0;
#if defined(RUN_SHARED) || defined(RUN_REJECT)
    HMODULE a = LoadLibraryW(L"first423.dll");
    REQUIRE(a && call(a,"Call423")==1, 11);
    for (; i<128; i++) {
#ifdef RUN_REJECT
        HMODULE b = LoadLibraryW(L"deny423.dll");
        REQUIRE(!b && GetLastError()==1114 && !GetModuleHandleW(L"deny423.dll"), 12);
        REQUIRE(call(a,"Call423")==i+2,13);
#else
        HMODULE b = LoadLibraryW(L"second423.dll");
        REQUIRE(b && b!=a && call(b,"Call423")==2*i+2,14);
        REQUIRE(FreeLibrary(b) && !GetModuleHandleW(L"second423.dll"),15);
        REQUIRE(call(a,"Call423")==2*i+3,16);
#endif
    }
    REQUIRE(FreeLibrary(a) && !GetModuleHandleW(L"leaf423.dll"),17);
#else
    for (; i<1200; i++) {
#ifdef RUN_RETRY
        HMODULE h = LoadLibraryW(L"failtls423.dll");
        REQUIRE(!h && GetLastError()==1114 && !GetModuleHandleW(L"failtls423.dll"),21);
#else
        HMODULE h = LoadLibraryW(L"tls423.dll");
        REQUIRE(h,22);
        REQUIRE(call(h,"Index423")!=0xffffffff,23);
        REQUIRE(FreeLibrary(h) && !GetModuleHandleW(L"tls423.dll"),24);
#endif
    }
#endif
    ExitProcess(4230);
}
#endif
