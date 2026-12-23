# Window / drawing hooks in section .rtkP, after the MoveWindow table (assembled by patches.py; relocatable).
# Recovered from the released 1.6.3 EXE. bubble_wrap is compiled from bubblewrap.c.
.set cstring_ptr, 0x422330
.set war_council_show, 0x4768a2
.set get_courtesy, 0x405753
.set get_family, 0x40570b
.set game_sprintf, 0x6cd5fe
.set cwnd_lbuttondown, 0x6ec2ca
.set cdc_drawtext, 0x43ffc0
.set pGetDC, 0x70f540
.set pReleaseDC, 0x70f544
.set pSelectObject, 0x70f0f8
.set pGetTextExtentPoint32A, 0x70f140
.set pGetTextMetricsA, 0x70f110
.set pCreateFontA, 0x70f05c
.set pDeleteObject, 0x70f154
.set pExtTextOutA, 0x70f074
.set pmciSendCommandA, 0x70f684
.set pMoveWindow, 0x70f500
.set pGetParent, 0x70f60c
.set pGetWindowLongA, 0x70f580
.set pGetWindow, 0x70f4ec
.set pSendMessageA, 0x70f614
.intel_syntax noprefix
.code32
.text

# data
in_war_council:
    .zero 4
saved_return:
    .zero 4
fmt_name:
    .ascii "%s %s"
    .zero 3
name_text:
    .zero 112

# bubble_layout (0x5B21CF): text-object layout; wraps the text first while the War Council bubble is being built
bubble_layout:
    mov    eax,offset cstring_ptr
    call   eax
    cmp    DWORD PTR ds:[in_war_council],0x0
    je     L_0601
    push   eax
    mov    ecx,DWORD PTR [ebp-0x5c]
    push   DWORD PTR [ecx+0x40]
    push   eax
    call   bubble_wrap
    add    esp,0x8
    pop    eax
L_0601:
    ret

# war_council_call (0x476CE3): sets in_war_council around the original call
war_council_call:
    mov    DWORD PTR ds:[in_war_council],0x1
    pop    eax
    mov    dword ptr ds:[saved_return],eax
    mov    eax,offset war_council_show
    call   eax
    mov    DWORD PTR ds:[in_war_council],0x0
    push   DWORD PTR ds:[saved_return]
    ret

# full_name_spaced (0x40DF75): "family courtesy" with a space
full_name_spaced:
    push   ebx
    mov    ebx,ecx
    mov    eax,offset get_courtesy
    call   eax
    push   eax
    mov    ecx,ebx
    mov    eax,offset get_family
    call   eax
    push   eax
    push   offset fmt_name
    push   offset name_text
    mov    eax,offset game_sprintf
    call   eax
    add    esp,0x10
    mov    eax,offset name_text
    pop    ebx
    ret
    .byte 0x8d,0xb6,0x00,0x00,0x00,0x00   # lea    esi,[esi+0x0]

# compiled C (bubblewrap.c): bubble_wrap(text, font)
bubble_wrap:
    push   ebp
    push   edi
    push   esi
    push   ebx
    sub    esp,0x2c
    mov    esi,DWORD PTR [esp+0x40]
    mov    ebx,DWORD PTR [esp+0x44]
    test   esi,esi
    je     L_07ae
    test   ebx,ebx
    je     L_07ae
    movzx  edx,BYTE PTR [esi]
    test   dl,dl
    je     L_06d0
    xor    eax,eax
    cmp    dl,0xa
    je     L_0820
    .byte 0x8d,0xb4,0x26,0x00,0x00,0x00,0x00   # lea    esi,[esi+eiz*1+0x0]
L_0698:
    add    eax,0x1
    movzx  edx,BYTE PTR [esi+eax*1]
    mov    ecx,eax
    test   dl,dl
    je     L_06d0
L_06a5:
    cmp    dl,0xa
    jne    L_0698
    cmp    BYTE PTR [esi+eax*1+0x1],0xa
    je     L_0698
    cmp    BYTE PTR [esi+eax*1-0x1],0xa
    je     L_0698
    mov    BYTE PTR [esi+ecx*1],0x20
L_06bc:
    add    eax,0x1
    movzx  edx,BYTE PTR [esi+eax*1]
    mov    ecx,eax
    test   dl,dl
    jne    L_06a5
    .byte 0x8d,0xb4,0x26,0x00,0x00,0x00,0x00   # lea    esi,[esi+eiz*1+0x0]
L_06d0:
    sub    esp,0xc
    push   0x0
    call   DWORD PTR ds:[pGetDC]
    mov    DWORD PTR [esp+0x10],eax
    add    esp,0xc
    test   eax,eax
    je     L_07ae
    sub    esp,0x8
    xor    edi,edi
    push   ebx
    push   DWORD PTR [esp+0x10]
    call   DWORD PTR ds:[pSelectObject]
    pop    ecx
    mov    ecx,0xffffffff
    pop    ebx
    mov    ebx,0x1
    mov    DWORD PTR [esp+0x40],esi
    mov    esi,ecx
    mov    ecx,DWORD PTR [esp+0x40]
    mov    DWORD PTR [esp+0xc],eax
    jmp    L_072c
    .byte 0x2e,0x8d,0xb4,0x26,0x00,0x00,0x00,0x00   # lea    esi,cs:[esi+eiz*1+0x0]
    .byte 0x66,0x90   # xchg   ax,ax
L_0720:
    cmp    dl,0xa
    je     L_07c0
L_0729:
    add    ebx,0x1
L_072c:
    movzx  edx,BYTE PTR [ecx+ebx*1-0x1]
    cmp    edi,esi
    lea    ebp,[ebx-0x1]
    setle  al
    test   dl,0xdf
    jne    L_0720
    cmp    ebp,edi
    jle    L_0788
    test   al,al
    je     L_0788
    lea    eax,[esp+0x18]
    mov    BYTE PTR [esp+0xb],dl
    mov    DWORD PTR [esp+0x18],0x0
    push   eax
    mov    eax,ebp
    sub    eax,edi
    push   eax
    lea    eax,[ecx+edi*1]
    mov    DWORD PTR [esp+0x48],ecx
    push   eax
    push   DWORD PTR [esp+0x10]
    call   DWORD PTR ds:[pGetTextExtentPoint32A]
    cmp    DWORD PTR [esp+0x18],0xee
    mov    ecx,DWORD PTR [esp+0x40]
    movzx  edx,BYTE PTR [esp+0xb]
    jle    L_0788
    mov    BYTE PTR [ecx+esi*1],0xa
    lea    edi,[esi+0x1]
L_0788:
    test   dl,dl
    je     L_0790
    mov    esi,ebp
    jmp    L_0729
L_0790:
    mov    ebp,DWORD PTR [esp+0xc]
    sub    esp,0x8
    push   ebp
    mov    edi,DWORD PTR [esp+0x10]
    push   edi
    call   DWORD PTR ds:[pSelectObject]
    push   edi
    push   0x0
    call   DWORD PTR ds:[pReleaseDC]
    pop    eax
    pop    edx
L_07ae:
    add    esp,0x2c
    pop    ebx
    pop    esi
    pop    edi
    pop    ebp
    ret
    .byte 0x2e,0x8d,0xb4,0x26,0x00,0x00,0x00,0x00   # lea    esi,cs:[esi+eiz*1+0x0]
    .byte 0x66,0x90   # xchg   ax,ax
L_07c0:
    cmp    ebp,edi
    jle    L_07f7
    test   al,al
    je     L_07f7
    lea    eax,[esp+0x18]
    sub    ebp,edi
    mov    DWORD PTR [esp+0x18],0x0
    add    edi,ecx
    push   eax
    push   ebp
    mov    DWORD PTR [esp+0x48],ecx
    push   edi
    push   DWORD PTR [esp+0x10]
    call   DWORD PTR ds:[pGetTextExtentPoint32A]
    cmp    DWORD PTR [esp+0x18],0xee
    mov    ecx,DWORD PTR [esp+0x40]
    jg     L_0808
L_07f7:
    mov    edi,ebx
    mov    esi,0xffffffff
    jmp    L_0729
    .byte 0x2e,0x8d,0x74,0x26,0x00   # lea    esi,cs:[esi+eiz*1+0x0]
L_0808:
    mov    BYTE PTR [ecx+esi*1],0xa
    mov    edi,ebx
    mov    esi,0xffffffff
    jmp    L_0729
    .byte 0x2e,0x8d,0xb4,0x26,0x00,0x00,0x00,0x00   # lea    esi,cs:[esi+eiz*1+0x0]
L_0820:
    xor    ecx,ecx
    cmp    BYTE PTR [esi+0x1],0xa
    je     L_0698
    mov    BYTE PTR [esi+ecx*1],0x20
    jmp    L_06bc
    .byte 0x2e,0x8d,0xb4,0x26,0x00,0x00,0x00,0x00   # lea    esi,cs:[esi+eiz*1+0x0]
    .byte 0x8d,0x76,0x00   # lea    esi,[esi+0x0]

# compiled C: movie_window_fit (0x6CAF55) - this=ecx, RECT*: scales the movie to the rectangle, keeping its proportions (MCI)
movie_window_fit:
    push   ebp
    push   edi
    push   esi
    push   ebx
    sub    esp,0x4c
    mov    edi,DWORD PTR [ecx+0x48]
    mov    esi,DWORD PTR [esp+0x60]
    test   edi,edi
    je     L_0950
    mov    edx,DWORD PTR [ecx+0x44]
    lea    eax,[esp+0x18]
    mov    DWORD PTR [esp+0x28],0x0
    mov    ebx,ecx
    mov    DWORD PTR [esp+0x24],0x0
    mov    DWORD PTR [esp+0xc],edx
    mov    DWORD PTR [esp+0x20],0x0
    mov    DWORD PTR [esp+0x1c],0x0
    mov    DWORD PTR [esp+0x18],0x0
    push   eax
    push   0x20000
    push   0x843
    push   edx
    call   DWORD PTR ds:[pmciSendCommandA]
    mov    edx,DWORD PTR [esi+0x4]
    mov    ecx,DWORD PTR [esi+0x8]
    mov    eax,DWORD PTR [esp+0x28]
    mov    edi,DWORD PTR [esp+0x24]
    mov    DWORD PTR [esp+0x8],edx
    mov    ebp,DWORD PTR [esi]
    mov    DWORD PTR [esp+0x4],eax
    mov    eax,DWORD PTR [esi+0xc]
    test   edi,edi
    jle    L_0950
    mov    esi,DWORD PTR [esp+0x4]
    test   esi,esi
    jle    L_0950
    sub    eax,edx
    sub    ecx,ebp
    mov    esi,eax
    test   ecx,ecx
    jle    L_0950
    test   eax,eax
    jle    L_0950
    mov    edx,edi
    imul   edx,eax
    mov    eax,DWORD PTR [esp+0x4]
    imul   eax,ecx
    cmp    edx,eax
    jle    L_0960
    cdq
    idiv   edi
    mov    edi,ecx
    sub    esi,eax
    mov    edx,esi
    shr    edx,0x1f
    add    edx,esi
    mov    esi,eax
    sar    edx,1
    add    DWORD PTR [esp+0x8],edx
L_0900:
    sub    esp,0x8
    push   0x1
    push   esi
    push   edi
    push   DWORD PTR [esp+0x1c]
    push   ebp
    push   DWORD PTR [ebx+0x3c]
    call   DWORD PTR ds:[pMoveWindow]
    mov    DWORD PTR [esp+0x34],0x0
    mov    DWORD PTR [esp+0x38],0x0
    mov    DWORD PTR [esp+0x3c],0x0
    mov    DWORD PTR [esp+0x40],edi
    mov    DWORD PTR [esp+0x44],esi
    pop    eax
    pop    edx
    lea    eax,[esp+0x2c]
    push   eax
    push   0x40000
    push   0x842
    push   DWORD PTR [esp+0x18]
    call   DWORD PTR ds:[pmciSendCommandA]
L_0950:
    add    esp,0x4c
    pop    ebx
    pop    esi
    pop    edi
    pop    ebp
    ret    0x4
    .byte 0x8d,0xb6,0x00,0x00,0x00,0x00   # lea    esi,[esi+0x0]
L_0960:
    mov    eax,edx
    cdq
    idiv   DWORD PTR [esp+0x4]
    sub    ecx,eax
    mov    edi,eax
    mov    eax,ecx
    shr    eax,0x1f
    add    eax,ecx
    sar    eax,1
    add    ebp,eax
    jmp    L_0900
    .byte 0x2e,0x8d,0xb4,0x26,0x00,0x00,0x00,0x00   # lea    esi,cs:[esi+eiz*1+0x0]

# compiled C: panel_drag (vtable slot 0x72D92C, OnLButtonDown): dragging anywhere on a panel moves the window
panel_drag:
    push   ebp
    push   edi
    push   esi
    mov    esi,ecx
    push   ebx
    sub    esp,0x1c
    mov    eax,DWORD PTR [esp+0x30]
    mov    ebp,DWORD PTR [esp+0x34]
    mov    DWORD PTR [esp+0xc],eax
    mov    eax,DWORD PTR [ecx+0x68]
    test   eax,eax
    je     L_0a10
    mov    edi,DWORD PTR [eax+0x1c]
    test   edi,edi
    je     L_0a10
    mov    ebx,0x9
    jmp    L_09c3
    .byte 0x8d,0xb6,0x00,0x00,0x00,0x00   # lea    esi,[esi+0x0]
L_09b0:
    sub    esp,0xc
    push   edi
    call   DWORD PTR ds:[pGetParent]
    mov    edi,eax
    add    esp,0xc
    test   eax,eax
    je     L_0a10
L_09c3:
    sub    esp,0x8
    push   0xfffffff0
    push   edi
    call   DWORD PTR ds:[pGetWindowLongA]
    pop    edx
    pop    ecx
    test   eax,0x40000000
    je     L_09dd
    sub    ebx,0x1
    jne    L_09b0
L_09dd:
    sub    esp,0x8
    push   0x4
    push   edi
    call   DWORD PTR ds:[pGetWindow]
    pop    edx
    pop    ecx
    test   eax,eax
    je     L_0a10
    push   0x0
    push   0xf012
    push   0x112
    push   edi
    call   DWORD PTR ds:[pSendMessageA]
    add    esp,0x1c
    pop    ebx
    pop    esi
    pop    edi
    pop    ebp
    ret    0x8
    .byte 0x8d,0x74,0x26,0x00   # lea    esi,[esi+eiz*1+0x0]
L_0a10:
    mov    eax,DWORD PTR [esp+0xc]
    mov    DWORD PTR [esp+0x34],ebp
    mov    ecx,esi
    mov    DWORD PTR [esp+0x30],eax
    add    esp,0x1c
    mov    eax,offset cwnd_lbuttondown
    pop    ebx
    pop    esi
    pop    edi
    pop    ebp
    jmp    eax
    .zero 20

# ruler_label (0x57257D, 1.6.3): draws the ruler name in the strategy-map bar. A name that is too wide gets
# tighter spacing (1 px per letter gap, 2 more per space); if that is not enough, Tahoma 11 px.
# this = ecx (CDC), args: CString*, RECT*, format
ruler_label:
    push   ebp
    mov    ebp,esp
    sub    esp,0x190
    push   ebx
    push   esi
    push   edi
    mov    DWORD PTR [ebp-0x4],ecx
    mov    esi,DWORD PTR [ecx+0x4]
    mov    eax,DWORD PTR [ebp+0x8]
    mov    edi,DWORD PTR [eax]
    xor    ebx,ebx
    mov    DWORD PTR [ebp-0xc],0x0
    mov    DWORD PTR [ebp-0x10],0x0
L_0a67:
    mov    ecx,DWORD PTR [ebp-0xc]
    mov    al,BYTE PTR [edi+ecx*1]
    test   al,al
    je     L_0a85
    js     L_0aad
    cmp    al,0x20
    jne    L_0a7a
    inc    DWORD PTR [ebp-0x10]
L_0a7a:
    inc    DWORD PTR [ebp-0xc]
    cmp    DWORD PTR [ebp-0xc],0x40
    jae    L_0aad
    jmp    L_0a67
L_0a85:
    cmp    DWORD PTR [ebp-0xc],0x2
    jb     L_0aad
    mov    edx,DWORD PTR [ebp+0xc]
    mov    eax,DWORD PTR [edx+0x8]
    sub    eax,DWORD PTR [edx]
    mov    DWORD PTR [ebp-0x14],eax
    lea    edx,[ebp-0x28]
    push   edx
    push   DWORD PTR [ebp-0xc]
    push   edi
    push   esi
    call   DWORD PTR ds:[pGetTextExtentPoint32A]
    mov    eax,DWORD PTR [ebp-0x28]
    cmp    eax,DWORD PTR [ebp-0x14]
    jg     L_0ac5
L_0aad:
    push   DWORD PTR [ebp+0x10]
    push   DWORD PTR [ebp+0xc]
    push   DWORD PTR [ebp+0x8]
    mov    ecx,DWORD PTR [ebp-0x4]
    mov    eax,offset cdc_drawtext
    call   eax
    jmp    L_0bf6
L_0ac5:
    mov    DWORD PTR [ebp-0x18],0x0
    mov    DWORD PTR [ebp-0x1c],0x0
L_0ad3:
    lea    edx,[ebp-0x28]
    push   edx
    push   0x1
    mov    eax,DWORD PTR [ebp-0x18]
    add    eax,edi
    push   eax
    push   esi
    call   DWORD PTR ds:[pGetTextExtentPoint32A]
    mov    eax,DWORD PTR [ebp-0x28]
    mov    ecx,DWORD PTR [ebp-0x18]
    mov    DWORD PTR [ebp+ecx*4-0x190],eax
    add    DWORD PTR [ebp-0x1c],eax
    inc    ecx
    mov    DWORD PTR [ebp-0x18],ecx
    cmp    ecx,DWORD PTR [ebp-0xc]
    jb     L_0ad3
    mov    eax,DWORD PTR [ebp-0x1c]
    sub    eax,DWORD PTR [ebp-0x14]
    sub    eax,0x2
    mov    DWORD PTR [ebp-0x20],eax
    mov    ecx,DWORD PTR [ebp-0xc]
    dec    ecx
    mov    edx,DWORD PTR [ebp-0x10]
    lea    ecx,[ecx+edx*2]
    cmp    eax,ecx
    jle    L_0b62
    test   ebx,ebx
    jne    L_0b62
    call   L_0b29
    .ascii "Tahoma"
    .zero 1
L_0b29:
    push   0x0
    push   0x3
    push   0x0
    push   0x0
    push   0x0
    push   0x0
    push   0x0
    push   0x0
    push   0x190
    push   0x0
    push   0x0
    push   0x0
    push   0xfffffff5
    call   DWORD PTR ds:[pCreateFontA]
    mov    ebx,eax
    test   eax,eax
    je     L_0b62
    push   eax
    push   esi
    call   DWORD PTR ds:[pSelectObject]
    mov    DWORD PTR [ebp-0x2c],eax
    jmp    L_0ac5
L_0b62:
    xor    ecx,ecx
L_0b64:
    cmp    DWORD PTR [ebp-0x20],0x0
    jle    L_0ba4
    cmp    BYTE PTR [edi+ecx*1],0x20
    jne    L_0b80
    sub    DWORD PTR [ebp+ecx*4-0x190],0x2
    sub    DWORD PTR [ebp-0x1c],0x2
    sub    DWORD PTR [ebp-0x20],0x2
L_0b80:
    inc    ecx
    cmp    ecx,DWORD PTR [ebp-0xc]
    jb     L_0b64
    xor    ecx,ecx
L_0b88:
    cmp    DWORD PTR [ebp-0x20],0x0
    jle    L_0ba4
    dec    DWORD PTR [ebp+ecx*4-0x190]
    dec    DWORD PTR [ebp-0x1c]
    dec    DWORD PTR [ebp-0x20]
    inc    ecx
    lea    eax,[ecx+0x1]
    cmp    eax,DWORD PTR [ebp-0xc]
    jb     L_0b88
L_0ba4:
    lea    eax,[ebp-0x80]
    push   eax
    push   esi
    call   DWORD PTR ds:[pGetTextMetricsA]
    lea    eax,[ebp-0x190]
    push   eax
    push   DWORD PTR [ebp-0xc]
    push   edi
    mov    edx,DWORD PTR [ebp+0xc]
    push   edx
    push   0x4
    mov    eax,DWORD PTR [edx+0xc]
    sub    eax,DWORD PTR [edx+0x4]
    sub    eax,DWORD PTR [ebp-0x80]
    sar    eax,1
    add    eax,DWORD PTR [edx+0x4]
    push   eax
    mov    eax,DWORD PTR [ebp-0x14]
    sub    eax,DWORD PTR [ebp-0x1c]
    sar    eax,1
    add    eax,DWORD PTR [edx]
    push   eax
    push   esi
    call   DWORD PTR ds:[pExtTextOutA]
    test   ebx,ebx
    je     L_0bf6
    push   DWORD PTR [ebp-0x2c]
    push   esi
    call   DWORD PTR ds:[pSelectObject]
    push   ebx
    call   DWORD PTR ds:[pDeleteObject]
L_0bf6:
    pop    edi
    pop    esi
    pop    ebx
    mov    esp,ebp
    pop    ebp
    ret    0xc
