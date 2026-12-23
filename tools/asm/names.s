# Officer / item / rank / kingdom names: code in section .rtk6 (assembled at 0x8A1000 by build_names_patch.py).
# Recovered from the released 1.6.3 EXE. The routines marked "compiled C" were originally written in C
# (longnames.c, lost); this listing is now their source.
.set NAME_TABLE, 0x8a3000
.set DICT, 0x8b5000
.set EMPTY_PTR, 0x773550
.set RAW_FLAG, 0x80d488
.set isvalid_a, 0x401a90
.set isvalid_item, 0x4e2677
.set isvalid_force, 0x546260
.set isvalid_officer, 0x405674
.set game_sprintf, 0x6cd5fe
.set cstring_append, 0x6dca1e
.set cstring_assign, 0x6dc83f
.set set_dlg_item_text, 0x6dff5b
.set set_family, 0x4057f5
.set set_given, 0x405886
.set set_courtesy, 0x4058f1
.set set_reading, 0x405980
.intel_syntax noprefix
.code32
.text

# lookup: ecx = officer object -> eax = its entry in the English name table, or 0
lookup:
    push   edx
    mov    eax,dword ptr ds:[0x80d484]
    call   L_001b
    test   eax,eax
    jne    L_0019
    mov    eax,dword ptr ds:[0x81bad0]
    call   L_001b
L_0019:
    pop    edx
    ret
L_001b:
    test   eax,eax
    je     L_0067
    mov    edx,ecx
    sub    edx,eax
    jb     L_0067
    cmp    edx,0x2db40
    jae    L_0067
    push   ecx
    mov    eax,edx
    xor    edx,edx
    mov    ecx,0x120
    div    ecx
    pop    ecx
    test   edx,edx
    jne    L_0067
    imul   eax,eax,0x70
    add    eax,offset NAME_TABLE
    push   esi
    push   edi
    lea    esi,[ecx+0x1a]
    lea    edi,[eax+0x60]
    call   L_006a
    jne    L_0060
    lea    esi,[ecx+0x1f]
    lea    edi,[eax+0x66]
    call   L_006a
L_0060:
    pop    edi
    pop    esi
    je     L_0066
    xor    eax,eax
L_0066:
    ret
L_0067:
    xor    eax,eax
    ret
L_006a:
    push   ecx
    push   edx
    mov    ecx,0x5
L_0071:
    mov    dl,BYTE PTR [esi]
    cmp    dl,BYTE PTR [edi]
    jne    L_0082
    test   dl,dl
    je     L_0082
    inc    esi
    inc    edi
    dec    ecx
    jne    L_0071
    xor    edx,edx
L_0082:
    pop    edx
    pop    ecx
    ret

# next_buffer: rotates through 8 text buffers of 32 bytes
next_buffer:
    mov    eax,dword ptr ds:[buffer_index]
    inc    DWORD PTR ds:[buffer_index]
    and    eax,0x7
    shl    eax,0x5
    add    eax,offset name_buffers
    ret

# long_part: eax = 4-letter name, ecx = officer, edx = 0 family / 1 given / 2 courtesy.
# If the officer has extra letters stored in the Reading field, eax = the full-length name.
long_part:
    push   ecx
    push   eax
    call   next_buffer
    push   eax
    push   edx
    push   ecx
    call   unpack_part
    add    esp,0x8
    pop    edx
    test   eax,eax
    pop    eax
    je     L_00b6
    mov    eax,edx
L_00b6:
    pop    ecx
    ret

# long_full: same for the full name
long_full:
    push   ecx
    push   eax
    call   next_buffer
    push   eax
    push   ecx
    call   unpack_full
    add    esp,0x4
    pop    edx
    test   eax,eax
    pop    eax
    je     L_00d1
    mov    eax,edx
L_00d1:
    pop    ecx
    ret

# short_part: replaces the name argument on the stack by its first 4 letters
short_part:
    push   ecx
    push   offset short_buffer
    push   DWORD PTR [esp+0x10]
    call   shorten_part
    add    esp,0x8
    pop    ecx
    mov    DWORD PTR [esp+0x8],eax
    ret

# store_reading: Create Officer - stores the packed extra letters as the Reading
store_reading:
    push   ecx
    mov    edx,DWORD PTR [ebp-0x3c]
    push   offset packed_reading
    push   DWORD PTR [edx+0x64]
    push   DWORD PTR [edx+0x60]
    push   DWORD PTR [edx+0x5c]
    call   pack_names
    add    esp,0x10
    pop    ecx
    mov    DWORD PTR [esp+0x4],offset packed_reading
    mov    eax,offset set_reading
    jmp    eax

# check_new_name: Create Officer - validates the three names, shows an English message if they do not fit
check_new_name:
    mov    edx,DWORD PTR [ebp-0x58]
    push   offset packed_reading
    push   DWORD PTR [edx+0x64]
    push   DWORD PTR [edx+0x60]
    push   DWORD PTR [edx+0x5c]
    call   pack_names
    add    esp,0x10
    test   eax,eax
    jl     L_0139
    mov    eax,0x5960f7
    jmp    eax
L_0139:
    mov    edx,offset msg_japanese
    cmp    eax,0xffffffff
    jne    L_0148
    mov    edx,offset msg_letters
L_0148:
    cmp    eax,0xfffffffe
    jne    L_0152
    mov    edx,offset msg_too_long
L_0152:
    push   edx
    mov    ecx,DWORD PTR [ebp+0x8]
    mov    eax,offset cstring_assign
    call   eax
    mov    DWORD PTR [ebp-0x18],0x0
    mov    eax,0x59607e
    jmp    eax

# set_name_text: Create Officer - shows "family given" with a space
set_name_text:
    push   ecx
    push   DWORD PTR [ecx+0x60]
    push   DWORD PTR [ecx+0x5c]
    push   offset fmt_two
    push   offset text_buffer
    mov    eax,offset game_sprintf
    call   eax
    add    esp,0x10
    pop    ecx
    mov    DWORD PTR [esp+0x8],offset text_buffer
    mov    eax,offset set_dlg_item_text
    jmp    eax

# dict_lookup: eax = Japanese string -> eax = English string, or unchanged (table DICT of jp*, en* pairs)
dict_lookup:
    push   ebx
    push   esi
    push   edi
    push   edx
    mov    ebx,offset DICT
L_019f:
    mov    esi,DWORD PTR [ebx]
    test   esi,esi
    je     L_01bd
    mov    edi,eax
L_01a7:
    mov    dl,BYTE PTR [esi]
    cmp    dl,BYTE PTR [edi]
    jne    L_01b5
    test   dl,dl
    je     L_01ba
    inc    esi
    inc    edi
    jmp    L_01a7
L_01b5:
    add    ebx,0x8
    jmp    L_019f
L_01ba:
    mov    eax,DWORD PTR [ebx+0x4]
L_01bd:
    pop    edx
    pop    edi
    pop    esi
    pop    ebx
    ret

# dhook_* : name getters of other classes, translated through the dictionary; raw_* : same, Japanese name.
# RAW_FLAG is set by the game while it copies or saves objects.
dhook_g401b7b:
    push   ecx
    mov    eax,offset isvalid_a
    call   eax
    pop    ecx
    test   eax,eax
    je     L_01dd
    lea    eax,[ecx+0x8]
    cmp    DWORD PTR ds:[RAW_FLAG],0x0
    jne    L_01e2
    jmp    dict_lookup
L_01dd:
    mov    eax,dword ptr ds:[EMPTY_PTR]
L_01e2:
    ret
raw_g401b7b:
    push   ecx
    mov    eax,offset isvalid_a
    call   eax
    pop    ecx
    test   eax,eax
    je     L_01dd
    lea    eax,[ecx+0x8]
    ret
dhook_g45614c:
    push   ecx
    mov    eax,offset isvalid_a
    call   eax
    pop    ecx
    test   eax,eax
    je     L_020f
    lea    eax,[ecx+0x8]
    cmp    DWORD PTR ds:[RAW_FLAG],0x0
    jne    L_0214
    jmp    dict_lookup
L_020f:
    mov    eax,dword ptr ds:[EMPTY_PTR]
L_0214:
    ret
raw_g45614c:
    push   ecx
    mov    eax,offset isvalid_a
    call   eax
    pop    ecx
    test   eax,eax
    je     L_020f
    lea    eax,[ecx+0x8]
    ret
dhook_g638234:
    push   ecx
    mov    eax,offset isvalid_a
    call   eax
    pop    ecx
    test   eax,eax
    je     L_0244
    lea    eax,[ecx+0x8]
    cmp    DWORD PTR ds:[RAW_FLAG],0x0
    jne    L_0249
    jmp    dict_lookup
L_0244:
    mov    eax,dword ptr ds:[EMPTY_PTR]
L_0249:
    ret
raw_g638234:
    push   ecx
    mov    eax,offset isvalid_a
    call   eax
    pop    ecx
    test   eax,eax
    je     L_0244
    lea    eax,[ecx+0x8]
    ret
dhook_rank:
    push   ecx
    mov    eax,offset isvalid_a
    call   eax
    pop    ecx
    test   eax,eax
    je     L_0279
    lea    eax,[ecx+0x8]
    cmp    DWORD PTR ds:[RAW_FLAG],0x0
    jne    L_027e
    jmp    dict_lookup
L_0279:
    mov    eax,dword ptr ds:[EMPTY_PTR]
L_027e:
    ret
raw_rank:
    push   ecx
    mov    eax,offset isvalid_a
    call   eax
    pop    ecx
    test   eax,eax
    je     L_0279
    lea    eax,[ecx+0x8]
    ret
dhook_item:
    push   ecx
    mov    eax,offset isvalid_item
    call   eax
    pop    ecx
    test   eax,eax
    je     L_02ae
    lea    eax,[ecx+0x8]
    cmp    DWORD PTR ds:[RAW_FLAG],0x0
    jne    L_02b3
    jmp    dict_lookup
L_02ae:
    mov    eax,dword ptr ds:[EMPTY_PTR]
L_02b3:
    ret
raw_item:
    push   ecx
    mov    eax,offset isvalid_item
    call   eax
    pop    ecx
    test   eax,eax
    je     L_02ae
    lea    eax,[ecx+0x8]
    ret
dhook_force:
    push   ecx
    mov    eax,offset isvalid_force
    call   eax
    pop    ecx
    test   eax,eax
    je     L_02e3
    lea    eax,[ecx+0x8]
    cmp    DWORD PTR ds:[RAW_FLAG],0x0
    jne    L_02e8
    jmp    dict_lookup
L_02e3:
    mov    eax,dword ptr ds:[EMPTY_PTR]
L_02e8:
    ret
raw_force:
    push   ecx
    mov    eax,offset isvalid_force
    call   eax
    pop    ecx
    test   eax,eax
    je     L_02e3
    lea    eax,[ecx+0x8]
    ret

# kingdom_thunk: kingdom name getter (0x54633E). The variant character 衛 also becomes "Wei".
kingdom_thunk:
    add    eax,0x8
    cmp    DWORD PTR ds:[RAW_FLAG],0x0
    jne    L_032f
    movzx  ecx,WORD PTR [eax+0x2]
    shl    ecx,0x10
    mov    cx,WORD PTR [eax]
    and    ecx,0xffffff
    cmp    ecx,0x7189
    jne    L_032a
    call   L_0327
    .ascii "Wei"
    .zero 1
L_0327:
    pop    eax
    jmp    L_032f
L_032a:
    call   dict_lookup
L_032f:
    mov    esp,ebp
    pop    ebp
    ret

# kingdom_space: CString += name, then += " "  (city panels: "Wei Emperor")
kingdom_space:
    push   ecx
    push   DWORD PTR [esp+0x8]
    mov    eax,offset cstring_append
    call   eax
    pop    ecx
    call   L_0347
    .ascii " "
    .zero 1
L_0347:
    mov    eax,offset cstring_append
    call   eax
    ret    0x4

# Create / edit officer: the object keeps 4 letters, the rest is packed into the Reading
set_family_short:
    call   short_part
    mov    eax,offset set_family
    jmp    eax
set_given_short:
    call   short_part
    mov    eax,offset set_given
    jmp    eax
set_courtesy_short:
    call   short_part
    mov    eax,offset set_courtesy
    jmp    eax

# edit boxes show the full-length names
edit_family:
    call   orig_family
    cmp    eax,DWORD PTR ds:[EMPTY_PTR]
    je     L_038c
    mov    edx,0x0
    call   long_part
L_038c:
    ret
edit_given:
    call   orig_given
    cmp    eax,DWORD PTR ds:[EMPTY_PTR]
    je     L_03a4
    mov    edx,0x1
    call   long_part
L_03a4:
    ret
edit_courtesy:
    call   orig_courtesy
    cmp    eax,DWORD PTR ds:[EMPTY_PTR]
    je     L_03bc
    mov    edx,0x2
    call   long_part
L_03bc:
    ret
    .byte 0x8d,0x76,0x00   # lea    esi,[esi+0x0]

# compiled C: pack_names(family, given, courtesy, out) - returns <0 if the names do not fit
pack_names:
    push   ebp
    push   edi
    push   esi
    push   ebx
    sub    esp,0x48
    mov    eax,DWORD PTR [esp+0x5c]
    mov    ebp,DWORD PTR [esp+0x68]
    mov    DWORD PTR [esp+0x8],eax
    mov    eax,DWORD PTR [esp+0x60]
    lea    edx,[ebp+0xb]
    mov    BYTE PTR [ebp+0x0],0x0
    mov    DWORD PTR [esp+0xc],eax
    mov    eax,DWORD PTR [esp+0x64]
    mov    DWORD PTR [esp+0x10],eax
    lea    eax,[ebp+0x1]
    .byte 0x8d,0x76,0x00   # lea    esi,[esi+0x0]
L_03f0:
    mov    BYTE PTR [eax],0x0
    add    eax,0x2
    mov    BYTE PTR [eax-0x1],0x0
    cmp    eax,edx
    jne    L_03f0
    lea    esi,[esp+0x8]
    xor    ecx,ecx
    mov    ebx,esi
    mov    esi,ebp
L_0408:
    mov    edx,DWORD PTR [ebx]
    movzx  ebp,BYTE PTR [edx]
    mov    eax,ebp
    test   al,al
    je     L_0430
    xor    edi,edi
    .byte 0x8d,0x76,0x00   # lea    esi,[esi+0x0]
L_0418:
    mov    eax,edi
    lea    edi,[edi+0x1]
    cmp    BYTE PTR [edx+eax*1+0x1],0x0
    jne    L_0418
    mov    DWORD PTR [esp],eax
    cmp    edi,0x4
    jg     L_0570
L_0430:
    lea    eax,[esp+0x10]
    cmp    ebx,eax
    je     L_0458
    add    ebx,0x4
    cmp    ecx,0xd
    je     L_0629
    mov    DWORD PTR [esp+ecx*4+0x14],0x0
    add    ecx,0x1
    jmp    L_0408
    .byte 0x8d,0xb4,0x26,0x00,0x00,0x00,0x00   # lea    esi,[esi+eiz*1+0x0]
L_0458:
    mov    DWORD PTR [esp+0x4],ecx
    mov    ebp,esi
    cmp    ecx,0x2
    je     L_055a
    cmp    DWORD PTR [esp+0x4],0xd
    je     L_04ac
    mov    eax,DWORD PTR [esp+0x4]
    lea    edx,[esp+0x48]
    mov    ecx,edx
    lea    eax,[esp+eax*4+0x14]
    sub    ecx,eax
    and    ecx,0x4
    je     L_0498
    mov    DWORD PTR [eax],0x0
    lea    esi,[esp+0x48]
    add    eax,0x4
    cmp    esi,eax
    je     L_04ac
    .byte 0x8d,0x74,0x26,0x00   # lea    esi,[esi+eiz*1+0x0]
L_0498:
    mov    DWORD PTR [eax],0x0
    add    eax,0x8
    mov    DWORD PTR [eax-0x4],0x0
    cmp    edx,eax
    jne    L_0498
L_04ac:
    movzx  eax,BYTE PTR [esp+0x14]
    xor    ecx,ecx
    lea    edx,[esp+0x18]
    lea    esi,[esp+0x48]
    mov    DWORD PTR [esp],ecx
    mov    ebx,0x1
    or     eax,0xffffff80
    mov    BYTE PTR [ebp+0x0],al
    xor    eax,eax
    jmp    L_04ed
    .byte 0x8d,0x76,0x00   # lea    esi,[esi+0x0]
L_04d0:
    sub    ecx,0x2
    mov    edi,eax
    add    edx,0x4
    shr    edi,cl
    mov    DWORD PTR [esp],ecx
    or     edi,0xffffff80
    mov    ecx,edi
    mov    BYTE PTR [ebp+ebx*1+0x0],cl
    add    ebx,0x1
    cmp    edx,esi
    je     L_0507
L_04ed:
    mov    ecx,DWORD PTR [esp]
    shl    eax,0x5
    or     eax,DWORD PTR [edx]
    lea    edi,[ecx+0x5]
    cmp    edi,0x6
    jg     L_04d0
    add    edx,0x4
    mov    DWORD PTR [esp],edi
    cmp    edx,esi
    jne    L_04ed
L_0507:
    mov    ecx,DWORD PTR [esp]
    test   ecx,ecx
    je     L_0523
    mov    edx,0x7
    sub    edx,ecx
    mov    ecx,edx
    shl    eax,cl
    or     eax,0xffffff80
    mov    BYTE PTR [ebp+ebx*1+0x0],al
    add    ebx,0x1
L_0523:
    lea    eax,[ebp+ebx*1+0x0]
    lea    edx,[ebp+0xa]
    cmp    ebx,0x9
    jg     L_0556
    mov    ecx,edx
    sub    ecx,eax
    and    ecx,0x1
    je     L_0548
    mov    BYTE PTR [eax],0x80
    add    eax,0x1
    cmp    edx,eax
    je     L_0556
    .byte 0x8d,0xb6,0x00,0x00,0x00,0x00   # lea    esi,[esi+0x0]
L_0548:
    mov    BYTE PTR [eax],0x80
    add    eax,0x2
    mov    BYTE PTR [eax-0x1],0x80
    cmp    edx,eax
    jne    L_0548
L_0556:
    mov    BYTE PTR [ebp+0xa],0x0
L_055a:
    mov    eax,DWORD PTR [esp+0x4]
    add    esp,0x48
    pop    ebx
    pop    esi
    pop    edi
    pop    ebp
    ret
    .byte 0x2e,0x8d,0xb4,0x26,0x00,0x00,0x00,0x00   # lea    esi,cs:[esi+eiz*1+0x0]
    .byte 0x66,0x90   # xchg   ax,ax
L_0570:
    mov    eax,ebp
    test   al,al
    js     L_0636
    mov    DWORD PTR [esp+0x4],ebx
    lea    eax,[edx+0x4]
    mov    ebp,edx
    mov    DWORD PTR [esp+0x68],esi
L_0587:
    movzx  esi,BYTE PTR [eax]
    lea    ebx,[esi-0x41]
    mov    edx,esi
    cmp    ebx,0x19
    ja     L_05e0
    cmp    ecx,0xd
    je     L_0629
    mov    DWORD PTR [esp+ecx*4+0x14],0x1e
    lea    ebx,[ecx+0x1]
    add    esi,0x20
L_05ab:
    lea    edi,[esi-0x60]
L_05ae:
    cmp    ebx,0xd
    je     L_0629
    add    eax,0x1
    mov    DWORD PTR [esp+ebx*4+0x14],edi
    lea    ecx,[ebx+0x1]
    mov    edx,eax
    sub    edx,ebp
    sub    edx,0x1
    cmp    DWORD PTR [esp],edx
    jg     L_0587
    mov    ebx,DWORD PTR [esp+0x4]
    mov    esi,DWORD PTR [esp+0x68]
    jmp    L_0430
    .byte 0x2e,0x8d,0xb4,0x26,0x00,0x00,0x00,0x00   # lea    esi,cs:[esi+eiz*1+0x0]
    .byte 0x66,0x90   # xchg   ax,ax
L_05e0:
    cmp    dl,0x27
    je     L_0620
    jbe    L_0610
    mov    ebx,ecx
    mov    edi,0x1c
    cmp    dl,0x2d
    je     L_05ae
    sub    edx,0x61
    cmp    dl,0x19
    jbe    L_05ab
L_05fb:
    mov    DWORD PTR [esp+0x4],0xffffffff
    mov    eax,DWORD PTR [esp+0x4]
    add    esp,0x48
    pop    ebx
    pop    esi
    pop    edi
    pop    ebp
    ret
    nop
L_0610:
    cmp    dl,0x20
    jne    L_05fb
    mov    ebx,ecx
    mov    edi,0x1d
    jmp    L_05ae
    .byte 0x66,0x90   # xchg   ax,ax
L_0620:
    mov    ebx,ecx
    mov    edi,0x1b
    jmp    L_05ae
L_0629:
    mov    DWORD PTR [esp+0x4],0xfffffffe
    jmp    L_055a
L_0636:
    mov    DWORD PTR [esp+0x4],0xfffffffd
    jmp    L_055a
    .byte 0x2e,0x8d,0xb4,0x26,0x00,0x00,0x00,0x00   # lea    esi,cs:[esi+eiz*1+0x0]
    .byte 0x2e,0x8d,0x74,0x26,0x00   # lea    esi,cs:[esi+eiz*1+0x0]

# compiled C: unpack_part(officer, which, out)
unpack_part:
    push   ebp
    push   edi
    push   esi
    push   ebx
    sub    esp,0x50
    mov    ebx,DWORD PTR [esp+0x64]
    mov    edx,DWORD PTR [esp+0x6c]
    mov    BYTE PTR [esp+0xe],0x0
    movzx  ecx,BYTE PTR [ebx+0x29]
    lea    eax,[ecx-0x80]
    cmp    al,0x1f
    ja     L_0850
    cmp    BYTE PTR [ebx+0x33],0x0
    jne    L_0850
    lea    eax,[ebx+0x2a]
    lea    esi,[ebx+0x33]
    .byte 0x2e,0x8d,0x74,0x26,0x00   # lea    esi,cs:[esi+eiz*1+0x0]
L_0688:
    cmp    BYTE PTR [eax],0x0
    jns    L_0850
    add    eax,0x1
    cmp    eax,esi
    jne    L_0688
    mov    DWORD PTR [esp+0x6c],edx
    and    ecx,0x1f
    mov    eax,0x1
    xor    edi,edi
    mov    DWORD PTR [esp+0x1c],ecx
    mov    ebp,0x1
    xor    ecx,ecx
    .byte 0x8d,0xb4,0x26,0x00,0x00,0x00,0x00   # lea    esi,[esi+eiz*1+0x0]
L_06b8:
    add    ebp,0x1
    shl    edi,0x7
    add    ecx,0x7
    movzx  esi,BYTE PTR [ebx+ebp*1+0x28]
    and    esi,0x7f
    or     edi,esi
    cmp    ecx,0x4
    jle    L_0828
    .byte 0x8d,0x74,0x26,0x00   # lea    esi,[esi+eiz*1+0x0]
L_06d8:
    sub    ecx,0x5
    mov    edx,edi
    add    eax,0x1
    shr    edx,cl
    and    edx,0x1f
    cmp    eax,0xc
    mov    DWORD PTR [esp+eax*4+0x18],edx
    setle  dl
    cmp    ecx,0x4
    jle    L_06f8
    test   dl,dl
    jne    L_06d8
L_06f8:
    cmp    ebp,0x9
    jg     L_0701
    test   dl,dl
    jne    L_06b8
L_0701:
    mov    edx,DWORD PTR [esp+0x6c]
    lea    ecx,[esp+eax*4+0x1c]
    lea    esi,[esp+0x50]
    cmp    eax,0xd
    je     L_0744
    mov    eax,esi
    sub    eax,ecx
    test   al,0x4
    je     L_0730
    mov    DWORD PTR [ecx],0x0
    lea    eax,[esp+0x50]
    add    ecx,0x4
    cmp    ecx,eax
    je     L_0744
    .byte 0x2e,0x8d,0x74,0x26,0x00   # lea    esi,cs:[esi+eiz*1+0x0]
L_0730:
    mov    DWORD PTR [ecx],0x0
    add    ecx,0x8
    mov    DWORD PTR [ecx-0x4],0x0
    cmp    ecx,esi
    jne    L_0730
L_0744:
    mov    DWORD PTR [esp+0x6c],edx
    lea    eax,[esp+0x1c]
    xor    edi,edi
    xor    ebp,ebp
    xor    esi,esi
L_0752:
    mov    ecx,DWORD PTR [eax]
    test   ecx,ecx
    .byte 0x0f,0x85,0x7c,0x00,0x00,0x00   # jne    0x8a17d8
    add    esi,0x1
    cmp    DWORD PTR [esp+0x68],esi
    jge    L_080d
L_0769:
    mov    BYTE PTR [esp+edi*1+0xe],0x0
    mov    edx,DWORD PTR [esp+0x6c]
    test   edi,edi
    jle    L_0850
    mov    eax,DWORD PTR [esp+0x68]
    lea    esi,[eax+eax*4]
    xor    eax,eax
    add    esi,ebx
L_0785:
    movzx  ecx,BYTE PTR [esi+eax*1+0x1a]
    mov    ebx,eax
    test   cl,cl
    je     L_07a0
    mov    BYTE PTR [edx+eax*1],cl
    add    eax,0x1
    cmp    eax,0x4
    jne    L_0785
    mov    ebx,0x4
L_07a0:
    movzx  ecx,BYTE PTR [esp+0xe]
    lea    esi,[esp+0xe]
    sub    esi,eax
    test   cl,cl
    je     L_07c1
    nop
L_07b0:
    add    eax,0x1
    mov    BYTE PTR [edx+eax*1-0x1],cl
    movzx  ecx,BYTE PTR [esi+eax*1]
    mov    ebx,eax
    test   cl,cl
    jne    L_07b0
L_07c1:
    mov    BYTE PTR [edx+ebx*1],0x0
    mov    eax,0x1
L_07ca:
    add    esp,0x50
    pop    ebx
    pop    esi
    pop    edi
    pop    ebp
    ret
    .byte 0x8d,0xb6,0x00,0x00,0x00,0x00   # lea    esi,[esi+0x0]
L_07d8:
    cmp    DWORD PTR [esp+0x68],esi
    jne    L_080d
    cmp    ecx,0x1e
    je     L_0840
    cmp    ecx,0x1a
    jle    L_0832
    mov    ebp,0x27
    cmp    ecx,0x1b
    je     L_0802
    cmp    ecx,0x1c
    mov    ebp,0x20
    mov    ecx,0x2d
    cmove  ebp,ecx
L_0802:
    mov    ecx,ebp
    xor    ebp,ebp
    mov    BYTE PTR [esp+edi*1+0xe],cl
    add    edi,0x1
L_080d:
    add    eax,0x4
    lea    ecx,[esp+0x50]
    cmp    ecx,eax
    jne    L_0752
    jmp    L_0769
    .byte 0x8d,0xb4,0x26,0x00,0x00,0x00,0x00   # lea    esi,[esi+eiz*1+0x0]
L_0828:
    mov    edx,0x1
    jmp    L_06f8
L_0832:
    lea    edx,[ecx+0x60]
    mov    ecx,ebp
    shl    ecx,0x5
    sub    edx,ecx
    mov    ebp,edx
    jmp    L_0802
L_0840:
    mov    ebp,0x1
    jmp    L_080d
    .byte 0x2e,0x8d,0xb4,0x26,0x00,0x00,0x00,0x00   # lea    esi,cs:[esi+eiz*1+0x0]
    nop
L_0850:
    xor    eax,eax
    jmp    L_07ca
    .byte 0x2e,0x8d,0xb4,0x26,0x00,0x00,0x00,0x00   # lea    esi,cs:[esi+eiz*1+0x0]
    nop

# compiled C: unpack_full(officer, out)
unpack_full:
    push   ebp
    xor    edx,edx
    push   edi
    push   esi
    push   ebx
    sub    esp,0x24
    mov    eax,DWORD PTR [esp+0x38]
    movzx  eax,BYTE PTR [eax+0x1a]
    mov    BYTE PTR [esp+0x3],al
    sub    eax,0x21
    cmp    al,0x5d
    ja     L_0909
    mov    eax,DWORD PTR [esp+0x38]
    xor    edi,edi
    xor    esi,esi
    lea    ebp,[eax+0x1a]
L_088b:
    lea    eax,[esp+0x10]
    push   eax
    push   edi
    push   DWORD PTR [esp+0x40]
    call   unpack_part
    add    esp,0xc
    lea    ecx,[esp+0x10]
    test   eax,eax
    cmove  ecx,ebp
    movzx  edx,BYTE PTR [ecx]
    cmp    edi,0x1
    je     L_08f8
    test   dl,dl
    je     L_08ea
L_08b2:
    mov    ebx,DWORD PTR [esp+0x3c]
    cmp    ecx,ebp
    setne  BYTE PTR [esp+0x3]
    xor    eax,eax
    add    ebx,esi
    .byte 0x8d,0xb4,0x26,0x00,0x00,0x00,0x00   # lea    esi,[esi+eiz*1+0x0]
L_08c8:
    add    eax,0x1
    mov    BYTE PTR [ebx+eax*1-0x1],dl
    movzx  edx,BYTE PTR [ecx+eax*1]
    test   dl,dl
    je     L_08e3
    cmp    eax,0x4
    jle    L_08c8
    cmp    BYTE PTR [esp+0x3],0x0
    jne    L_08c8
L_08e3:
    add    esi,eax
    cmp    edi,0x1
    je     L_08fc
L_08ea:
    add    ebp,0x5
    mov    edi,0x1
    jmp    L_088b
    .byte 0x8d,0x74,0x26,0x00   # lea    esi,[esi+eiz*1+0x0]
L_08f8:
    test   dl,dl
    jne    L_0918
L_08fc:
    mov    eax,DWORD PTR [esp+0x3c]
    mov    edx,0x1
    mov    BYTE PTR [eax+esi*1],0x0
L_0909:
    add    esp,0x24
    mov    eax,edx
    pop    ebx
    pop    esi
    pop    edi
    pop    ebp
    ret
    .byte 0x2e,0x8d,0x74,0x26,0x00   # lea    esi,cs:[esi+eiz*1+0x0]
L_0918:
    mov    ebx,DWORD PTR [esp+0x3c]
    lea    eax,[esi+0x1]
    mov    BYTE PTR [ebx+esi*1],0x20
    movzx  edx,BYTE PTR [ecx]
    mov    esi,eax
    test   dl,dl
    jne    L_08b2
    jmp    L_08fc
    .byte 0x66,0x90   # xchg   ax,ax

# compiled C: shorten_part(name, out)
shorten_part:
    push   ebx
    mov    edx,DWORD PTR [esp+0x8]
    mov    ecx,DWORD PTR [esp+0xc]
    movzx  ebx,BYTE PTR [edx]
    test   bl,bl
    je     L_0971
    xor    eax,eax
    .byte 0x8d,0xb6,0x00,0x00,0x00,0x00   # lea    esi,[esi+0x0]
L_0948:
    add    eax,0x1
    cmp    BYTE PTR [edx+eax*1],0x0
    jne    L_0948
    cmp    eax,0x4
    jle    L_0971
    test   bl,bl
    js     L_0971
    xor    eax,eax
L_095c:
    movzx  ebx,BYTE PTR [edx+eax*1]
    mov    BYTE PTR [ecx+eax*1],bl
    add    eax,0x1
    cmp    eax,0x4
    jne    L_095c
    mov    BYTE PTR [ecx+0x4],0x0
    mov    edx,ecx
L_0971:
    mov    eax,edx
    pop    ebx
    ret
hook_family:
    push   ecx
    mov    eax,offset isvalid_officer
    call   eax
    pop    ecx
    test   eax,eax
    je     L_09b0
    call   lookup
    test   eax,eax
    je     L_0994
    cmp    BYTE PTR [eax],0x0
    je     L_0994
    add    eax,0x0
    ret
L_0994:
    lea    eax,[ecx+0x1a]
    cmp    DWORD PTR ds:[RAW_FLAG],0x0
    jne    L_09af
    mov    edx,0x0
    call   long_part
    jmp    dict_lookup
L_09af:
    ret
L_09b0:
    mov    eax,dword ptr ds:[EMPTY_PTR]
    ret
orig_family:
    push   ecx
    mov    eax,offset isvalid_officer
    call   eax
    pop    ecx
    test   eax,eax
    je     L_09c7
    lea    eax,[ecx+0x1a]
    ret
L_09c7:
    mov    eax,dword ptr ds:[EMPTY_PTR]
    ret
hook_given:
    push   ecx
    mov    eax,offset isvalid_officer
    call   eax
    pop    ecx
    test   eax,eax
    je     L_0a09
    call   lookup
    test   eax,eax
    je     L_09ed
    cmp    BYTE PTR [eax+0x14],0x0
    je     L_09ed
    add    eax,0x14
    ret
L_09ed:
    lea    eax,[ecx+0x1f]
    cmp    DWORD PTR ds:[RAW_FLAG],0x0
    jne    L_0a08
    mov    edx,0x1
    call   long_part
    jmp    dict_lookup
L_0a08:
    ret
L_0a09:
    mov    eax,dword ptr ds:[EMPTY_PTR]
    ret
orig_given:
    push   ecx
    mov    eax,offset isvalid_officer
    call   eax
    pop    ecx
    test   eax,eax
    je     L_0a20
    lea    eax,[ecx+0x1f]
    ret
L_0a20:
    mov    eax,dword ptr ds:[EMPTY_PTR]
    ret
hook_courtesy:
    push   ecx
    mov    eax,offset isvalid_officer
    call   eax
    pop    ecx
    test   eax,eax
    je     L_0a62
    call   lookup
    test   eax,eax
    je     L_0a46
    cmp    BYTE PTR [eax+0x28],0x0
    je     L_0a46
    add    eax,0x28
    ret
L_0a46:
    lea    eax,[ecx+0x24]
    cmp    DWORD PTR ds:[RAW_FLAG],0x0
    jne    L_0a61
    mov    edx,0x2
    call   long_part
    jmp    dict_lookup
L_0a61:
    ret
L_0a62:
    mov    eax,dword ptr ds:[EMPTY_PTR]
    ret
orig_courtesy:
    push   ecx
    mov    eax,offset isvalid_officer
    call   eax
    pop    ecx
    test   eax,eax
    je     L_0a79
    lea    eax,[ecx+0x24]
    ret
L_0a79:
    mov    eax,dword ptr ds:[EMPTY_PTR]
    ret
hook_full:
    push   ecx
    mov    eax,offset isvalid_officer
    call   eax
    pop    ecx
    test   eax,eax
    je     L_0ab6
    call   lookup
    test   eax,eax
    je     L_0a9f
    cmp    BYTE PTR [eax+0x3c],0x0
    je     L_0a9f
    add    eax,0x3c
    ret
L_0a9f:
    lea    eax,[ecx+0x8]
    cmp    DWORD PTR ds:[RAW_FLAG],0x0
    jne    L_0ab5
    call   long_full
    jmp    dict_lookup
L_0ab5:
    ret
L_0ab6:
    mov    eax,dword ptr ds:[EMPTY_PTR]
    ret
orig_full:
    push   ecx
    mov    eax,offset isvalid_officer
    call   eax
    pop    ecx
    test   eax,eax
    je     L_0acd
    lea    eax,[ecx+0x8]
    ret
L_0acd:
    mov    eax,dword ptr ds:[EMPTY_PTR]
    ret
    .org 0x1d00
fmt_two:
    .ascii "%s %s"
    .zero 11
buffer_index:
    .zero 16
text_buffer:
    .zero 48
packed_reading:
    .zero 16
short_buffer:
    .zero 16
name_buffers:
    .zero 272
msg_letters:
    .ascii "Names past the 4th letter can only use letters, spaces, hyphens and apostrophes."
    .zero 48
msg_too_long:
    .ascii "Names are too long: past the 4th letter of each name, 11 extra letters in total."
    .zero 48
msg_japanese:
    .ascii "Japanese names can have at most 2 characters each."
