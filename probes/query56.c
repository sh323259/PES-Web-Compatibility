// SPDX-License-Identifier: MIT
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#define CHECK(bit, expression) do { if (!(expression)) flags |= 1u << (bit); } while (0)
void start(void) {
    HKEY key;
    if (RegOpenKeyExW(HKEY_LOCAL_MACHINE,L"Software\\KONAMI\\PES2013",0,KEY_QUERY_VALUE,&key))
        ExitProcess(0x560080);
    DWORD flags=0, bytes=0, type=0;
    WCHAR data[1024];
    const WCHAR *name=L"iNsTaLlDiR";
    LONG err=RegQueryValueExW(key,name,NULL,&type,NULL,&bytes);
    CHECK(0,err==0 && type==REG_SZ && bytes>=4 && bytes<=sizeof(data) && !(bytes&1));
    if (!flags) {
        DWORD n=bytes-2;
        err=RegQueryValueExW(key,name,NULL,NULL,(BYTE*)data,&n);
        CHECK(1,err==ERROR_MORE_DATA && n==bytes);
        n=bytes;
        data[bytes/2-1]=1;
        err=RegQueryValueExW(key,L"installdir",NULL,&type,(BYTE*)data,&n);
        CHECK(2,err==0 && type==REG_SZ && n==bytes && !data[bytes/2-1]);
    }
    DWORD n=sizeof(data);
    err=RegQueryValueExW(key,L"__missing_compat56_b811",NULL,&type,(BYTE*)data,&n);
    CHECK(3,err==ERROR_FILE_NOT_FOUND);
    n=0;
    err=RegQueryValueExW(key,L"__missing_compat56_b811",NULL,NULL,NULL,&n);
    CHECK(4,err==ERROR_FILE_NOT_FOUND);
    RegCloseKey(key);
    ExitProcess(0x560000 | flags);
}
