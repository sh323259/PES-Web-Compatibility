/* SPDX-License-Identifier: MIT. Only synthetic process-local DLLs. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#ifdef RECORDER
__declspec(dllexport) volatile DWORD history421, refuse421;
BOOL WINAPI DllMain(HINSTANCE m, DWORD r, LPVOID p) { return TRUE; }
#else
__declspec(dllimport) extern volatile DWORD history421, refuse421;
#ifdef ROLE421
#if ROLE421 == 2
__declspec(dllimport) DWORD __cdecl Tick(void);
__declspec(dllexport) DWORD __cdecl ForwardTick(void) { return Tick(); }
#else
static DWORD counter;
__declspec(dllexport) DWORD __cdecl Tick(void) { return ROLE421 * 10 + ++counter; }
#endif
BOOL WINAPI DllMain(HINSTANCE m, DWORD reason, LPVOID p) {
    if (reason != DLL_PROCESS_ATTACH && reason != DLL_PROCESS_DETACH) return TRUE;
    DWORD digit = reason == DLL_PROCESS_ATTACH ? ROLE421 :
        (ROLE421 == 1 ? 4 : ROLE421 == 2 ? 3 : 6);
    history421 = history421 > 999999 ? 9999999 : history421 * 10 + digit;
    return !(reason == DLL_PROCESS_ATTACH && refuse421 == ROLE421);
}
#else
static void done(DWORD status) { ExitProcess(history421 * 100 + status); }
static DWORD call(HMODULE h, const char *name) {
    DWORD (__cdecl *fn)(void) = (void *)GetProcAddress(h,name);
    if (!fn) done(81);
    return fn();
}
void start(void) {
    history421 = 0;
    refuse421 = 0;
    const WCHAR *leaf = L"leaf421.dll";
    const WCHAR *parent = L"parent421.dll";
#if defined(TEST_CHILDFAIL) || defined(TEST_PARENTFAIL) || defined(TEST_DIRECTFAIL)
#ifdef TEST_PARENTFAIL
    refuse421 = 2;
#else
    refuse421 = 1;
#endif
    SetLastError(0);
#ifdef TEST_DIRECTFAIL
    HMODULE h = LoadLibraryW(leaf);
#else
    HMODULE h = LoadLibraryW(parent);
#endif
    DWORD err = GetLastError();
    if (h) done(82);
    if (err != 1114) done(83);
    if (GetModuleHandleW(parent)) done(84);
    if (GetModuleHandleW(leaf)) done(85);
#elif defined(TEST_CHAIN) || defined(TEST_PIN) || defined(TEST_REVERSE)
#if defined(TEST_PIN) || defined(TEST_REVERSE)
    HMODULE pin = LoadLibraryW(leaf);
    if (!pin || call(pin,"Tick") != 11) done(86);
#endif
    HMODULE h = LoadLibraryW(parent);
    if (!h) done(87);
#if defined(TEST_PIN) || defined(TEST_REVERSE)
    if (call(h,"ForwardTick") != 12) done(88);
#else
    if (call(h,"ForwardTick") != 11) done(88);
#endif
#ifdef TEST_REVERSE
    if (!FreeLibrary(pin)) done(91);
    if (GetModuleHandleW(leaf) != pin) done(79);
    if (call(h,"ForwardTick") != 13) done(80);
#endif
    if (!FreeLibrary(h) || GetModuleHandleW(parent)) done(89);
#ifdef TEST_PIN
    if (GetModuleHandleW(leaf) != pin || call(pin,"Tick") != 13) done(90);
    if (!FreeLibrary(pin)) done(91);
#endif
    if (GetModuleHandleW(leaf)) done(85);
#else
    HMODULE h = LoadLibraryW(leaf);
    if (!h || call(h,"Tick") != 11) done(92);
#ifdef TEST_BOTH
    WCHAR full[MAX_PATH];
    DWORD n = GetFullPathNameW(L"extra\\leaf421.dll", MAX_PATH, full, NULL);
    if (!n || n >= MAX_PATH) done(93);
    HMODULE second = LoadLibraryW(full);
    if (!second) done(78);
    if (second == h) done(94);
    if (call(second,"Tick") != 51 || call(h,"Tick") != 12) done(95);
    if (!FreeLibrary(second) || call(h,"Tick") != 13) done(96);
#else
    HMODULE second = LoadLibraryW(leaf);
    if (second != h || !FreeLibrary(second) || GetModuleHandleW(leaf) != h) done(97);
    if (call(h,"Tick") != 12) done(98);
#endif
    if (!FreeLibrary(h) || GetModuleHandleW(leaf)) done(89);
#ifdef TEST_RELOAD
    h = LoadLibraryW(leaf);
    if (!h || call(h,"Tick") != 11) done(99);
    if (!FreeLibrary(h) || GetModuleHandleW(leaf)) done(89);
#endif
#endif
    done(10);
}
#endif
#endif
