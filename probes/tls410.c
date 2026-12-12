/* SPDX-License-Identifier: MIT. No CRT. Digits record attach order across both images. */
#include <windows.h>
#ifdef HELPER
__declspec(dllexport) volatile DWORD sequence;
#else
__declspec(dllimport) extern volatile DWORD sequence;
__declspec(dllimport) DWORD __cdecl Finish(void);
#endif

static volatile DWORD localEvents[8];
static unsigned count;
static void mark(unsigned id, DWORD reason) {
    if (count >= 7) { sequence = 0xffffffff; return; }
    localEvents[count++] = (reason << 8) | id;
    sequence = sequence * 10 + (reason == DLL_PROCESS_ATTACH ? id : 9);
}

#ifdef CALLBACKS
#ifdef HELPER
#define FIRST 1
#else
#define FIRST 4
#endif
static void NTAPI first(void *base, DWORD reason, void *reserved) { mark(FIRST,reason); }
static void NTAPI second(void *base, DWORD reason, void *reserved) { mark(FIRST+1,reason); }
static DWORD slot, initial = 1;
static PIMAGE_TLS_CALLBACK callbacks[] = {first,second,NULL};
__attribute__((used)) const IMAGE_TLS_DIRECTORY32 _tls_used = {
#if defined(EMPTY_DLL_TLS) && defined(HELPER)
    0,0,
#else
    (DWORD)&initial,(DWORD)(&initial+1),
#endif
    (DWORD)&slot,(DWORD)callbacks,0,0
};
#endif

#ifdef HELPER
BOOL WINAPI DllMain(HINSTANCE module, DWORD reason, LPVOID reserved) {
    if (reason==DLL_PROCESS_ATTACH) mark(3,reason);
    return TRUE;
}
__declspec(dllexport) DWORD __cdecl Finish(void) {
#ifndef NOIMPORT
    (void)GetCurrentProcessId(); // Retain a normal kernel32 import in the DLL.
#endif
    mark(7, DLL_PROCESS_ATTACH);
    return sequence;
}
#else
void start(void) {
    mark(6, DLL_PROCESS_ATTACH);
    ExitProcess(Finish());
}
#endif
