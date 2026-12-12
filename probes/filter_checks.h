/* SPDX-License-Identifier: MIT
 * Each column is a group of checks against independently chosen pixels. */
static BOOL compare4(IDirect3DSurface9 *s, const DWORD *expected) {
    D3DLOCKED_RECT r;
    if (FAILED(IDirect3DSurface9_LockRect(s,&r,NULL,D3DLOCK_READONLY))) return FALSE;
    BOOL ok = TRUE;
    for (int y=0; y<4; y++)
        for (int x=0; x<4; x++)
            if (*(DWORD*)((BYTE*)r.pBits+y*r.Pitch+4*x) != expected[4*y+x]) ok = FALSE;
    return SUCCEEDED(IDirect3DSurface9_UnlockRect(s)) && ok;
}

static BOOL checkDither(IDirect3DDevice9 *d) {
    IDirect3DTexture9 *t = NULL;
    IDirect3DSurface9 *s = NULL;
    static const DWORD gray = 0xff808080;
    RECT one = {0,0,1,1};
    D3DLOCKED_RECT lock;
    BOOL ok = FALSE;
    if (FAILED(D3DXCreateTexture(d,4,4,1,0,D3DFMT_R5G6B5,D3DPOOL_MANAGED,&t))) return FALSE;
    if (SUCCEEDED(IDirect3DTexture9_GetSurfaceLevel(t,0,&s))) {
        if (SUCCEEDED(D3DXLoadSurfaceFromMemory(s,NULL,NULL,&gray,D3DFMT_A8R8G8B8,
            4,NULL,&one,D3DX_FILTER_POINT|D3DX_FILTER_DITHER,0)) &&
            SUCCEEDED(IDirect3DSurface9_LockRect(s,&lock,NULL,D3DLOCK_READONLY))) {
            WORD *row = lock.pBits;
            ok = lock.Pitch == 8 && row[0]==0x7bef && row[1]==0x8410;
            IDirect3DSurface9_UnlockRect(s);
        }
        IDirect3DSurface9_Release(s);
    }
    IDirect3DTexture9_Release(t);
    return ok;
}

static void checkBlocks(IDirect3DDevice9 *device) {
    IDirect3DTexture9 *texture = NULL;
    IDirect3DSurface9 *s = NULL;
    RECT full = {0,0,4,4};
    static const DWORD bc1[] = {0x001ff800,0xe4e4e4e4};
    static const DWORD alpha[] = {0xffff0000,0xffffffff};
    static const DWORD bc2[] = {0xf840f840,0xf840f840,0x000007e0,0};
    /* alpha endpoints 210,0; selectors 0,1,2,7 */
    static const DWORD bc3[] = {0x0e8800d2,0,0x0000001f,0};
    if (FAILED(D3DXCreateTexture(device,4,4,0,0,D3DFMT_A8R8G8B8,D3DPOOL_MANAGED,&texture))) return;
    if (FAILED(IDirect3DTexture9_GetSurfaceLevel(texture,0,&s))) goto done;
#define UPLOAD(data,fmt,pitch,rect,filter) SUCCEEDED(D3DXLoadSurfaceFromMemory(s,NULL,NULL,data,fmt,pitch,NULL,rect,filter,0))
    if (UPLOAD(bc1,D3DFMT_DXT1,8,&full,1) &&
        pixel(s,0,0)==0xffff0000 && pixel(s,1,0)==0xff0000ff &&
        pixel(s,2,3)==0xffaa0055 && pixel(s,3,3)==0xff5500aa &&
        UPLOAD(alpha,D3DFMT_DXT1,8,&full,1) && pixel(s,0,0)==0) status[0]=OK;
    if (UPLOAD(bc2,D3DFMT_DXT3,16,&full,1) &&
        pixel(s,0,2)==0x0000ff00 && pixel(s,1,2)==0x4400ff00 &&
        pixel(s,2,3)==0x8800ff00 && pixel(s,3,3)==0xff00ff00) status[1]=OK;
    if (UPLOAD(bc3,D3DFMT_DXT5,16,&full,1) &&
        pixel(s,0,0)==0xd20000ff && pixel(s,1,0)==0x000000ff &&
        pixel(s,2,0)==0xb40000ff && pixel(s,3,0)==0x1e0000ff) status[2]=OK;
    /* Two block rows. Skip a leading block and trailing padding on each row. */
    static const DWORD tiled[] = {
        0,0,0,0, 255,0,0xf800,0, 255,0,0x07e0,0, 0xdeadbeef,
        0,0,0,0, 255,0,0x001f,0, 255,0,0xffff,0
    };
    RECT crop = {6,2,10,6};
    static const DWORD quadrants[] = {
        0xffff0000,0xffff0000,0xff00ff00,0xff00ff00,
        0xffff0000,0xffff0000,0xff00ff00,0xff00ff00,
        0xff0000ff,0xff0000ff,0xffffffff,0xffffffff,
        0xff0000ff,0xff0000ff,0xffffffff,0xffffffff
    };
    if (UPLOAD(tiled,D3DFMT_DXT5,52,&crop,1) && compare4(s,quadrants) &&
        SUCCEEDED(D3DXLoadSurfaceFromMemory(s,NULL,NULL,tiled,D3DFMT_DXT5,52,NULL,
            &crop,D3DX_FILTER_NONE,0xffff0000)) &&
        pixel(s,0,0)==0x00ff0000 && pixel(s,3,0)==0xff00ff00) status[3]=OK;
    RECT small = {0,0,2,2};
    static const DWORD four[] = {0xffff0000,0xff00ff00,0xff0000ff,0xffffffff};
    if (UPLOAD(four,D3DFMT_A8R8G8B8,8,&small,D3DX_FILTER_NONE) &&
        pixel(s,1,1)==0xffffffff && pixel(s,2,1)==0 && pixel(s,0,2)==0 &&
        UPLOAD(four,D3DFMT_A8R8G8B8,8,&small,D3DX_FILTER_POINT) &&
        compare4(s,quadrants)) status[4]=OK;
    if (UPLOAD(four,D3DFMT_A8R8G8B8,8,&small,D3DX_FILTER_LINEAR|D3DX_FILTER_MIRROR) &&
        pixel(s,0,0)==0xffff0000 && pixel(s,1,1)==0xff9f4040 && pixel(s,3,3)==0xffffffff &&
        UPLOAD(four,D3DFMT_A8R8G8B8,8,&small,D3DX_FILTER_LINEAR) &&
        pixel(s,0,0)==0xff9f4040 && pixel(s,3,3)==0xff9fbfbf &&
        UPLOAD(four,D3DFMT_A8R8G8B8,8,&small,D3DX_DEFAULT) &&
        pixel(s,0,0)==0xff9f4040) status[5]=OK;
    RECT big = {0,0,8,8};
    static DWORD grid[64];
    for (int i=0; i<64; i++) grid[i]=four[((i>>2)&2)|(i&1)];
    if (UPLOAD(grid,D3DFMT_A8R8G8B8,32,&big,D3DX_FILTER_BOX) &&
        pixel(s,0,0)==0xff808080 && pixel(s,3,3)==0xff808080 &&
        UPLOAD(grid,D3DFMT_A8R8G8B8,32,&big,D3DX_FILTER_TRIANGLE) &&
        pixel(s,2,2)==0xff808080 && checkDither(device)) status[6]=OK;
    if (D3DXLoadSurfaceFromMemory(s,NULL,NULL,tiled,D3DFMT_DXT5,32,NULL,&crop,1,0)==D3DERR_INVALIDCALL &&
        !UPLOAD(four,D3DFMT_A8R8G8B8,8,&small,D3DX_FILTER_BOX) &&
        !UPLOAD(bc1,D3DFMT_DXT1,8,&full,0) &&
        !UPLOAD(bc1,D3DFMT_DXT1,8,&full,D3DX_FILTER_POINT|D3DX_FILTER_SRGB) &&
        pixel(s,2,2)==0xff808080) status[7]=OK;
    IDirect3DSurface9 *mip = NULL;
    IDirect3DBaseTexture9 *base = (IDirect3DBaseTexture9*)texture;
    if (UPLOAD(quadrants,D3DFMT_A8R8G8B8,16,&full,1) &&
        SUCCEEDED(D3DXFilterTexture(base,NULL,D3DX_DEFAULT,D3DX_DEFAULT)) &&
        SUCCEEDED(IDirect3DTexture9_GetSurfaceLevel(texture,2,&mip))) {
        if (pixel(mip,0,0)==0xff808080 &&
            SUCCEEDED(D3DXFilterTexture(base,NULL,1,D3DX_FILTER_POINT)) &&
            pixel(mip,0,0)==0xffffffff &&
            D3DXFilterTexture(base,NULL,3,D3DX_FILTER_BOX)==D3DERR_INVALIDCALL &&
            FAILED(D3DXFilterTexture(base,NULL,0,0))) status[8]=OK;
        IDirect3DSurface9_Release(mip);
    }
    IDirect3DSurface9_Release(s);
    IDirect3DTexture9_Release(texture);
    if (FAILED(D3DXCreateTexture(device,4,4,1,0,D3DFMT_DXT1,D3DPOOL_MANAGED,&texture))) return;
    if (FAILED(IDirect3DTexture9_GetSurfaceLevel(texture,0,&s))) goto done;
    D3DLOCKED_RECT r;
    if (UPLOAD(bc1,D3DFMT_DXT1,8,&full,1) &&
        SUCCEEDED(IDirect3DSurface9_LockRect(s,&r,NULL,D3DLOCK_READONLY))) {
        const DWORD *words = r.pBits;
        if (r.Pitch==8 && words[0]==bc1[0] && words[1]==bc1[1]) status[9]=OK;
        IDirect3DSurface9_UnlockRect(s);
    }
    IDirect3DSurface9_Release(s);
done:
    IDirect3DTexture9_Release(texture);
#undef UPLOAD
}
