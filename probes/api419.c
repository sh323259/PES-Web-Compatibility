/* SPDX-License-Identifier: MIT. Each executable reports the first failed check. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#define CHECK(test, code) do { if (!(test)) ExitProcess(code); } while (0)
#if defined(NAME419) || defined(ORD419)
#include <oleauto.h>
typedef BSTR (WINAPI *Allocator)(const OLECHAR *);
static void probe(void) {
#ifdef ORD419
    HMODULE lib = LoadLibraryW(L"oleaut32.dll");
    CHECK(lib, 10);
    Allocator allocate = (Allocator)GetProcAddress(lib, MAKEINTRESOURCEA(2));
    CHECK(allocate, 11);
#else
    Allocator allocate = SysAllocString;
#endif
    for (int i = 0; i < 32; ++i) {
        BSTR s = allocate(L"A\xAC00");
        CHECK(s, 12);
        CHECK(SysStringLen(s) == 2 && s[0] == 'A' && s[1] == 0xAC00 && !s[2], 13);
        SysFreeString(s);
    }
    BSTR empty = allocate(L"");
    CHECK(empty && !SysStringLen(empty) && !*empty, 14);
    SysFreeString(empty);
    CHECK(!allocate(NULL), 15);
    SysFreeString(NULL);
}
#elif defined(TIMER419)
static void probe(void) {
    HANDLE h = CreateWaitableTimerW(NULL, TRUE, NULL);
    CHECK(h, 20);
    LARGE_INTEGER due;
    due.QuadPart = -1000000;
    CHECK(SetWaitableTimer(h, &due, 25, NULL, NULL, FALSE), 21);
    CHECK(CancelWaitableTimer(h), 22);
    CHECK(WaitForSingleObject(h, 160) == WAIT_TIMEOUT, 23);
    due.QuadPart = -100000;
    CHECK(SetWaitableTimer(h, &due, 25, NULL, NULL, FALSE), 24);
    CHECK(WaitForSingleObject(h, 1000) == WAIT_OBJECT_0, 25);
    CHECK(CancelWaitableTimer(h) && CancelWaitableTimer(h), 26);
    CHECK(WaitForSingleObject(h, 0) == WAIT_OBJECT_0, 27);
    CHECK(SetWaitableTimer(h, &due, 0, NULL, NULL, FALSE), 28);
    CHECK(WaitForSingleObject(h, 1000) == WAIT_OBJECT_0, 29);
    CHECK(CloseHandle(h), 30);
    CHECK(!CancelWaitableTimer(h) && GetLastError() == ERROR_INVALID_HANDLE, 31);
    CHECK(!CancelWaitableTimer(NULL) && GetLastError() == ERROR_INVALID_HANDLE, 32);
    h = CreateWaitableTimerW(NULL, FALSE, NULL);
    CHECK(h && SetWaitableTimer(h, &due, 100, NULL, NULL, FALSE), 33);
    CHECK(WaitForSingleObject(h, 1000) == WAIT_OBJECT_0 && CancelWaitableTimer(h), 34);
    CHECK(WaitForSingleObject(h, 160) == WAIT_TIMEOUT, 35);
    CHECK(CloseHandle(h), 36);
}
#else
#include <winsock2.h>
#include <iphlpapi.h>
static union { ULONGLONG align; BYTE bytes[262144]; } storage;
static DWORD query(void *p, ULONG *n) {
#ifdef MODERN419
    return GetAdaptersAddresses(AF_UNSPEC, 0, NULL, p, n);
#else
    return GetAdaptersInfo(p, n);
#endif
}
static void probe(void) {
    ULONG n = 0;
    CHECK(query(NULL, &n) == ERROR_BUFFER_OVERFLOW && n > 1, 40);
    CHECK(n < sizeof(storage.bytes), 41);
    ULONG small = 1;
    CHECK(query(storage.bytes, &small) == ERROR_BUFFER_OVERFLOW && small == n, 42);
    storage.bytes[n] = 0x5A;
    ULONG capacity = n;
    CHECK(query(storage.bytes, &capacity) == NO_ERROR, 43);
    CHECK(storage.bytes[n] == 0x5A, 44);
#ifdef MODERN419
    IP_ADAPTER_ADDRESSES *a = (void *)storage.bytes;
    CHECK(a->Length && a->Length <= n && a->AdapterName, 45);
#else
    IP_ADAPTER_INFO *a = (void *)storage.bytes;
    CHECK(n >= sizeof(*a) && a->AdapterName[0], 46);
#endif
}
#endif
void start(void) {
    probe();
    ExitProcess(119); /* sentinel distinguishes success from unintended exit(0) */
}
