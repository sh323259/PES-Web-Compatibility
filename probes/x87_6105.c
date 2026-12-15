#include <windows.h>
typedef unsigned long long u64;
static volatile u64 samples[] = {
  0, 0x8000000000000000ULL, 1, 0x3ff0000010000000ULL,
  0xbff0000010000001ULL, 0x3810000000000000ULL, 0x47f0000000000000ULL,
  0x7ff0000000000000ULL, 0x7ff8000000000012ULL, 0x400921fb54442d18ULL
};
void start(void) {
    unsigned h = 2166136261u;
    for(unsigned i=0;i<160000;i++) {
        unsigned j = i % 10;
        unsigned short cw = 0x7f | (((i/10)%16)<<8);
        u64 out;
        unsigned short sw;
        asm volatile("fninit; fldcw %2; fldl %3; fmul %%st(0), %%st; fadd %%st(0), %%st;"
                     " faddl %4; fstpl %0; fnstsw %1"
                     : "=m"(out),"=m"(sw) : "m"(cw),"m"(samples[j]),"m"(samples[9]) : "memory");
        h = (h ^ (unsigned)out)*16777619u;
        h = (h ^ (unsigned)(out>>32))*16777619u;
        h = (h ^ sw)*16777619u;
    }
    ExitProcess(h & 0x7fffffff);
}
