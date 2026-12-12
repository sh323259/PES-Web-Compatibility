/* SPDX-License-Identifier: MIT. Synthetic startup checks, no external I/O. */
static int sameW(const WCHAR *a, const WCHAR *b) {
    while (*a && *a == *b) { a++; b++; }
    return *a == *b;
}

static void checkInit(void) {
    HKEY key;
    DWORD n, type, value = 0x12345678, got = 0;
    WCHAR buf[260], *part = NULL;
    const WCHAR data[] = L"설정\\경기";
    if (!RegCreateKeyExW(HKEY_CURRENT_USER,L"Software\\Probe48",0,NULL,0,KEY_ALL_ACCESS,NULL,&key,NULL)) {
        n = sizeof got;
        if (!RegSetValueExW(key,L"Mode",0,REG_DWORD,(BYTE*)&value,sizeof value) &&
            !RegQueryValueExW(key,L"mode",NULL,&type,(BYTE*)&got,&n) &&
            type == REG_DWORD && n == 4 && got == value) status[0]=OK;
        n = 0;
        if (!RegSetValueExW(key,L"경로",0,REG_SZ,(BYTE*)data,sizeof data) &&
            !RegQueryValueExW(key,L"경로",NULL,&type,NULL,&n) && n == sizeof data && type == REG_SZ) {
            n--;
            if (RegQueryValueExW(key,L"경로",NULL,NULL,(BYTE*)buf,&n)==ERROR_MORE_DATA &&
                n==sizeof data && !RegQueryValueExW(key,L"경로",NULL,NULL,(BYTE*)buf,&n) &&
                sameW(buf,data)) status[1]=OK;
        }
        if (RegQueryValueExW(key,L"absent",NULL,NULL,NULL,NULL)==ERROR_FILE_NOT_FOUND &&
            !RegCloseKey(key)) status[2]=OK;
    }
    n=GetWindowsDirectoryW(NULL,0);
    DWORD m=GetSystemDirectoryW(NULL,0);
    if (n>3 && m>n && m<260 && GetWindowsDirectoryW(buf,n)==n-1 && !buf[n-1] &&
        GetSystemDirectoryW(buf,m-1)==m && GetSystemDirectoryW(buf,m)==m-1 && !buf[m-1]) status[3]=OK;
    WCHAR cwd[260];
    n=GetCurrentDirectoryW(260,cwd);
    if (n && n<240 && GetFullPathNameW(L".\\임시\\..\\한글.dat",260,buf,&part) && part) {
        if (cwd[n-1]!=L'\\') cwd[n++]=L'\\';
        cwd[n]=0;
        if (part==buf+n && sameW(part,L"한글.dat")) {
            *part=0;
            if (sameW(buf,cwd)) status[4]=OK;
        }
    }
    if (GetFullPathNameW(L"D:/자료/./A/../B",260,buf,&part) &&
        sameW(buf,L"D:\\자료\\B") && part && sameW(part,L"B")) status[5]=OK;
    char path[64], *leaf=NULL;
    const char expected[]="\\\\host\\share\\file";
    DWORD size=GetFullPathNameA("\\\\host\\share\\a\\..\\file",64,path,&leaf);
    int ansi=size==sizeof expected-1 && leaf==path+sizeof expected-5;
    for (int j=0; ansi && j<sizeof expected; j++) ansi=path[j]==expected[j];
    const WCHAR unc[]=L"\\\\host\\공유\\..\\문서.txt";
    n=GetFullPathNameW(unc,0,NULL,NULL);
    if (ansi && n<260 && n && GetFullPathNameW(unc,n,buf,&part)==n-1 &&
        sameW(buf,L"\\\\host\\공유\\문서.txt") && part && sameW(part,L"문서.txt")) status[6]=OK;
    SYSTEM_INFO si;
    GetSystemInfo(&si);
    if (si.dwNumberOfProcessors && si.dwPageSize==4096 && si.dwAllocationGranularity==65536) status[7]=OK;
    HMODULE h=LoadLibraryW(L"probehelper.dll");
    typedef DWORD (__cdecl *Fn)(DWORD);
    Fn fn=h?(Fn)GetProcAddress(h,"ProbeValue"):NULL;
    if (fn && fn(2)==13 && FreeLibrary(h)) status[8]=OK;
    HINTERNET s=WinHttpOpen(NULL,WINHTTP_ACCESS_TYPE_NO_PROXY,NULL,NULL,0);
    HINTERNET c=WinHttpConnect(s,L"offline.invalid",80,0);
    HINTERNET r=WinHttpOpenRequest(c,NULL,NULL,NULL,NULL,NULL,0);
    if (r && !WinHttpSendRequest(r,NULL,0,NULL,0,0,0) &&
        GetLastError()==ERROR_WINHTTP_CANNOT_CONNECT && WinHttpCloseHandle(s)) status[9]=OK;
}
