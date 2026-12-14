/* SPDX-License-Identifier: MIT */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

static HANDLE mutex, ready, resume;
static DWORD WINAPI peer(void *arg) {
    if (WaitForSingleObject(mutex, 5000) != WAIT_OBJECT_0) return 1;
    if (!SetEvent(ready)) return 2;
    if (SignalObjectAndWait(mutex, resume, 5000, FALSE) != WAIT_OBJECT_0) return 3;
    return 0;
}

void start(void) {
    mutex = CreateMutexW(NULL, TRUE, NULL);
    ready = CreateEventW(NULL, FALSE, FALSE, NULL);
    resume = CreateEventW(NULL, FALSE, FALSE, NULL);
    HANDLE sem = CreateSemaphoreW(NULL, 0, 1, NULL);
    if (!mutex || !ready || !resume || !sem) ExitProcess(1);
    if (WaitForSingleObject(mutex, 0) != WAIT_OBJECT_0) ExitProcess(2);
    if (SignalObjectAndWait(mutex, ready, 0, FALSE) != WAIT_TIMEOUT) ExitProcess(3);
    if (!ReleaseMutex(mutex)) ExitProcess(4);
    if (SignalObjectAndWait(mutex, ready, 0, FALSE) != WAIT_FAILED ||
        GetLastError() != ERROR_NOT_OWNER) ExitProcess(5);
    if (SignalObjectAndWait(sem, ready, 0, FALSE) != WAIT_TIMEOUT) ExitProcess(6);
    if (SignalObjectAndWait(sem, ready, 0, FALSE) != WAIT_FAILED ||
        GetLastError() != ERROR_TOO_MANY_POSTS) ExitProcess(7);
    if (SignalObjectAndWait(ready, sem, 0, FALSE) != WAIT_OBJECT_0 ||
        WaitForSingleObject(ready, 0) != WAIT_OBJECT_0) ExitProcess(8);
    if (WaitForSingleObject(mutex, 0) != WAIT_OBJECT_0) ExitProcess(9);
    HANDLE t = CreateThread(NULL, 0, peer, NULL, 0, NULL);
    if (!t || SignalObjectAndWait(mutex, ready, 5000, FALSE) != WAIT_OBJECT_0) ExitProcess(10);
    if (WaitForSingleObject(mutex, 5000) != WAIT_OBJECT_0) ExitProcess(11);
    if (!SetEvent(resume) || WaitForSingleObject(t, 5000) != WAIT_OBJECT_0) ExitProcess(12);
    DWORD code;
    if (!GetExitCodeThread(t, &code) || code != 0) ExitProcess(13);
    ExitProcess(0x512000);
}
