/* SPDX-License-Identifier: MIT */
/* vs_3_0: dcl_position v0; dcl_position o0; mov o0, v0.
 * ps_3_0: mov oC0, c0. The application updates c0 on each frame. */
static const DWORD vs[] = {
    D3DVS_VERSION(3, 0),
    0x0200001f, 0x80000000, 0x900f0000,
    0x0200001f, 0x80000000, 0xe00f0000,
    0x02000001, 0xe00f0000, 0x90e40000, 0x0000ffff
};
static const DWORD ps[] = {
    D3DPS_VERSION(3, 0),
    0x02000001, 0x800f0800, 0xa0e40000, 0x0000ffff
};
static const D3DVERTEXELEMENT9 layout[] = {
    {0, 0, D3DDECLTYPE_FLOAT4, D3DDECLMETHOD_DEFAULT, D3DDECLUSAGE_POSITION, 0},
    D3DDECL_END()
};
static const float vertices[][4] = {
    {0, 0.8f, 0.5f, 1}, {0.8f, -0.8f, 0.5f, 1}, {-0.8f, -0.8f, 0.5f, 1}
};
static const float blue[] = {32.f/255, 96.f/255, 224.f/255, 1};
static const float orange[] = {1, 128.f/255, 32.f/255, 1};
