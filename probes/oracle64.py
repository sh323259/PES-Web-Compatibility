"""Generate a synthetic x86 bitwise oracle for every SHUFPS immediate."""
from pathlib import Path

ROOT = Path("build/phase64")
HEADER = r"""
#include <windows.h>
typedef unsigned int Vec[4];
static Vec a __attribute__((aligned(16))) = {0x80000000,0x7fc01234,1,0x7f800000};
static Vec b __attribute__((aligned(16))) = {0xff800000,0x7fa43210,0x3f800000,0x80000001};
static Vec out;
__attribute__((noinline)) static void check(unsigned i, unsigned form){
    for(unsigned j=0;j<4;j++){
        unsigned k=(i>>(2*j))&3;
        unsigned expect=(j<2 || form==1)?a[k]:b[k];
        if(out[j]!=expect) ExitProcess(1+i+256*form);
    }
}
void start(void){
 for(unsigned pass=0;pass<600;pass++){
"""
if __name__ == "__main__":
    (ROOT/"rom").mkdir(parents=True,exist_ok=True)
    with (ROOT/"shuffle.c").open("w") as f:
        print(HEADER,file=f)
        for i in range(256):
            for form,source in enumerate(("%%xmm1","%%xmm0","%2")):
                print(f'asm volatile("movups %1, %%xmm0; movups %2, %%xmm1; shufps ${i}, {source}, %%xmm0; movups %%xmm0, %0" : "=m"(out) : "m"(a),"m"(b) : "xmm0","xmm1");check({i},{form});',file=f)
        print("}ExitProcess(0x640000);}",file=f)
