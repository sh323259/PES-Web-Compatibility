// SPDX-License-Identifier: MIT
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
void start(void) {
    HKEY k;
    LONG err = RegOpenKeyExW(HKEY_LOCAL_MACHINE,L"Software\\CompatLab\\Probe55",0,KEY_READ,&k);
    if (err) ExitProcess(0x550100 | (err & 255));
    WCHAR path[MAX_PATH];
    DWORD type, size = sizeof(path);
    err = RegQueryValueExW(k,L"InstallDir",NULL,&type,(BYTE*)path,&size);
    RegCloseKey(k);
    if (err || type != REG_SZ || size < 4 || size % 2 || size > sizeof(path)-32 ||
        path[size/2-1] != 0 || path[size/2-2] != L'\\') ExitProcess(0x550200);
    const WCHAR *suffix = L"marker55.bin";
    unsigned i = size/2-1;
    do { path[i++] = *suffix; } while (*suffix++);
    HANDLE f = CreateFileW(path,GENERIC_READ,FILE_SHARE_READ,NULL,OPEN_EXISTING,0,NULL);
    if (f == INVALID_HANDLE_VALUE) ExitProcess(0x550300 | (GetLastError() & 255));
    DWORD value=0,n=0;
    BOOL ok=ReadFile(f,&value,4,&n,NULL);
    CloseHandle(f);
    ExitProcess(ok && n==4 && value==0x35354241 ? 0x550000 : 0x550400);
}
