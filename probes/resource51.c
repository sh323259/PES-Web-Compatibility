// SPDX-License-Identifier: MIT
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#define TEST(n, expr) do { if (!(expr)) failures |= 1u << (n); } while (0)
void start(void) {
    unsigned failures = 0;
    HRSRC id = FindResourceW(NULL, MAKEINTRESOURCEW(1001), L"BINARY");
    TEST(0, id != NULL);
    TEST(1, FindResourceA(NULL,"#1001","BINARY") != NULL);
    HRSRC wide = FindResourceW(NULL,L"#1001",L"BINARY");
    TEST(2, wide != NULL);
    TEST(3, FindResourceExA(NULL,"BINARY","#1001",0) != NULL);
    TEST(4, FindResourceExW(NULL,L"BINARY",L"#1001",0) != NULL);
    TEST(5, FindResourceW(NULL,L"#01001",L"BINARY") != NULL);
    TEST(6, FindResourceA(NULL,"#1001x","BINARY") != NULL);
    TEST(7, FindResourceW(NULL,L"#66537",L"BINARY") == NULL);
    TEST(8, FindResourceW(NULL,L"named",L"BINARY") != NULL);
    TEST(9, FindResourceA(NULL,"#1001","#10") != NULL);
    TEST(10, FindResourceW(NULL,L"#1002",L"BINARY") == NULL);
    HGLOBAL data = wide ? LoadResource(NULL,wide) : NULL;
    WORD *p = data ? (WORD*)LockResource(data) : NULL;
    TEST(11, p && SizeofResource(NULL,wide)==2 && *p==0x5131);
    TEST(12, FindResourceW(NULL,L"# 1001",L"BINARY") != NULL);
    TEST(13, FindResourceA(NULL,"#+1001","BINARY") != NULL);
    TEST(14, FindResourceW(NULL,L"#0x3e9",L"BINARY") == NULL);
    TEST(15, FindResourceW(NULL,L"#4294968297",L"BINARY") != NULL);
    ExitProcess(0x510000 | failures);
}
