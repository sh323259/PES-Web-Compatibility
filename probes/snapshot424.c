/* SPDX-License-Identifier: MIT. Checkpoint while two dynamic parents own one TLS child. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#ifdef LEAF424
static volatile DWORD slot=0xffffffff;
static DWORD initial=424;
static DWORD order;
static void NTAPI attach(void *m,DWORD why,void *reserved) {
    if (why==DLL_PROCESS_ATTACH) order=order*10+1;
}
static PIMAGE_TLS_CALLBACK callbacks[]={attach,NULL};
__attribute__((used)) const IMAGE_TLS_DIRECTORY32 _tls_used={
    (DWORD)&initial,(DWORD)(&initial+1),(DWORD)&slot,(DWORD)callbacks,0,0
};
BOOL WINAPI DllMain(HINSTANCE m,DWORD why,LPVOID p) {
    if (why==DLL_PROCESS_ATTACH) order=order*10+2;
    return TRUE;
}
__declspec(dllexport) DWORD __cdecl Next424(void) {
    DWORD **blocks;
    __asm__ volatile("movl %%fs:0x2c,%0":"=r"(blocks));
    if (order!=12 || slot==0xffffffff || !blocks || !blocks[slot]) return 0;
    return ++*blocks[slot];
}
#elif defined(PARENT424)
__declspec(dllimport) DWORD __cdecl Next424(void);
__declspec(dllexport) DWORD __cdecl Call424(void) { return Next424(); }
BOOL WINAPI DllMain(HINSTANCE m,DWORD why,LPVOID p) { return TRUE; }
#else
__declspec(dllexport) volatile DWORD phase424;
#define CHECK(x,n) do { if (!(x)) ExitProcess(n); } while(0)
static DWORD call(HMODULE m) {
    DWORD (__cdecl *fn)(void)=(void *)GetProcAddress(m,"Call424");
    return fn ? fn() : 0;
}
static void checkpoint(DWORD n) {
    phase424=n;
    for (DWORD i=0; phase424==n; ++i) {
        CHECK(i<18000,90+n);
        Sleep(10);
    }
}
void start(void) {
    HMODULE a=LoadLibraryW(L"left424.dll"), b=LoadLibraryW(L"right424.dll");
    CHECK(a && b && a!=b,11);
    CHECK(call(a)==425 && call(b)==426,12);
    checkpoint(1);
    CHECK(call(b)==427,13);
    CHECK(FreeLibrary(a) && !GetModuleHandleW(L"left424.dll"),14);
    CHECK(GetModuleHandleW(L"leaf424.dll") && call(b)==428,15);
    checkpoint(2);
    CHECK(FreeLibrary(b) && !GetModuleHandleW(L"leaf424.dll"),16);
    checkpoint(3);
    for (int i=0;i<128;i++) {
        a=LoadLibraryW(L"left424.dll");
        CHECK(a && call(a)==425,17);
        CHECK(FreeLibrary(a) && !GetModuleHandleW(L"leaf424.dll"),18);
    }
    checkpoint(4);
    ExitProcess(4240);
}
#endif
