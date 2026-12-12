/* SPDX-License-Identifier: MIT */
#include <windows.h>

static DWORD attached;

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    if (reason == DLL_PROCESS_ATTACH) attached++;
    return TRUE;
}

__declspec(dllexport) DWORD __cdecl ProbeValue(DWORD value) {
    if (attached != 1) return 0;
    return value * 3 + 7;
}
