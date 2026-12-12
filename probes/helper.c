/* SPDX-License-Identifier: MIT */
#include <windows.h>

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    return TRUE;
}

__declspec(dllexport) DWORD __cdecl ProbeValue(DWORD value) {
    return value * 3 + 7;
}
