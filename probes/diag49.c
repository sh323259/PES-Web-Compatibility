/* SPDX-License-Identifier: MIT. Controlled diagnostic cases for the isolated guest. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
void start(void) {
#if defined(WAIT49)
    for (;;) Sleep(100);
#elif defined(FAULT49)
    volatile DWORD address = 4;
    *(volatile DWORD*)address = 49;
    ExitProcess(49);
#else
    IO_COUNTERS io;
    GetProcessIoCounters(GetCurrentProcess(), &io);
    if (LoadLibraryW(L"absent49.dll")) ExitProcess(2);
    ExitProcess(0);
#endif
}
