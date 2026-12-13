/* SPDX-License-Identifier: MIT. A shared recorder survives rejected loads. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#ifdef RECORDER
__declspec(dllexport) volatile DWORD trace420;
BOOL WINAPI DllMain(HINSTANCE m, DWORD why, LPVOID reserved) { return TRUE; }
#else
__declspec(dllimport) extern volatile DWORD trace420;
#ifdef SOURCE
static void mark(DWORD digit) {
    trace420 = trace420 > 9999 ? 99999 : trace420 * 10 + digit;
}
static void NTAPI first(void *m, DWORD why, void *reserved) {
    if (why == DLL_PROCESS_ATTACH) {
        mark(SOURCE);
        mark(3);
    }
}
static void NTAPI second(void *m, DWORD why, void *reserved) {
    if (why == DLL_PROCESS_ATTACH) mark(4);
}
static DWORD slot, initial = 1;
static PIMAGE_TLS_CALLBACK callbacks[] = {first,second,NULL};
__attribute__((used)) const IMAGE_TLS_DIRECTORY32 _tls_used = {
    (DWORD)&initial,(DWORD)(&initial+1),(DWORD)&slot,(DWORD)callbacks,0,0
};
BOOL WINAPI DllMain(HINSTANCE m, DWORD why, LPVOID reserved) {
    if (why == DLL_PROCESS_ATTACH) {
        mark(5);
        mark(SOURCE);
#ifdef CASE420_REJECT
        return FALSE;
#endif
    }
    return TRUE;
}
__declspec(dllexport) DWORD __cdecl Identity(void) { return SOURCE; }
#else
void start(void) {
    const WCHAR *path = L"target420.dll";
    WCHAR full[MAX_PATH];
#if defined(CASE420_SUB) || defined(CASE420_ABSOLUTE)
    path = L"extra\\target420.dll";
#ifdef CASE420_ABSOLUTE
    DWORD len = GetFullPathNameW(path, MAX_PATH, full, NULL);
    if (!len || len >= MAX_PATH) ExitProcess(9001);
    path = full;
#endif
#elif defined(CASE420_MISSING)
    path = L"absent420.dll";
#elif defined(CASE420_REJECT) || defined(CASE420_RETRY)
    path = L"reject420.dll";
#endif
#ifdef CASE420_MISSING
    SetLastError(0);
    if (LoadLibraryA("absent420.dll") || GetLastError() != 126) ExitProcess(9007);
    SetLastError(0);
    if (LoadLibraryExW(path, NULL, 0) || GetLastError() != 126) ExitProcess(9008);
    SetLastError(0);
    if (LoadLibraryExA("absent420.dll", NULL, 0) || GetLastError() != 126) ExitProcess(9009);
#endif
    trace420 = 0;
    SetLastError(0);
    HMODULE h = LoadLibraryW(path);
    DWORD status = GetLastError();
#ifdef CASE420_RETRY
    if (h || status != 1114 || trace420 != 13451) ExitProcess(9005);
    if (GetModuleHandleW(path)) ExitProcess(9006);
    trace420 = 0;
    SetLastError(0);
    h = LoadLibraryW(path);
    status = GetLastError();
#endif
    if (h) {
        DWORD (__cdecl *identity)(void) = (void *)GetProcAddress(h, "Identity");
        status = identity ? 100 + identity() : 9002;
#ifdef CASE420_REPEAT
        if (LoadLibraryW(path) != h) status = 9003;
#endif
    } else if (status == 0 || status >= 10000) status = 9004;
    ExitProcess(trace420 * 10000 + status);
}
#endif
#endif
