/* War Council advisor bubble: word-wrap the final (composed) message at runtime.
   Called with the text object's own CString buffer (wrapped in place: ' ' <-> '\n' only,
   so the length never changes) and its HFONT. Single '\n' from the message file are joined
   into the paragraph; blank lines ("\n\n") are kept. */
#define BW_WIDTH 238

typedef void *(__attribute__((stdcall)) *GetDC_t)(void *);
typedef int (__attribute__((stdcall)) *ReleaseDC_t)(void *, void *);
typedef void *(__attribute__((stdcall)) *SelectObject_t)(void *, void *);
typedef int (__attribute__((stdcall)) *GetTextExtent_t)(void *, const char *, int, int *);
#define pGetDC        (*(GetDC_t *)0x70f540)
#define pReleaseDC    (*(ReleaseDC_t *)0x70f544)
#define pSelectObject (*(SelectObject_t *)0x70f0f8)
#define pGetTextExt   (*(GetTextExtent_t *)0x70f140)

static int bw_measure(void *dc, const char *s, int n)
{
    int sz[2]; sz[0] = 0;
    pGetTextExt(dc, s, n, sz);
    return sz[0];
}

void bw_wrap(char *s, void *font)
{
    int i, start, sp;
    void *dc, *old;
    if (!s || !font) return;
    for (i = 0; s[i]; i++)
        if (s[i] == '\n' && s[i + 1] != '\n' && (i == 0 || s[i - 1] != '\n')) s[i] = ' ';
    dc = pGetDC(0);
    if (!dc) return;
    old = pSelectObject(dc, font);
    start = 0; sp = -1;
    for (i = 0; ; i++) {
        char c = s[i];
        if (c == 0 || c == ' ' || c == '\n') {
            if (sp >= start && i > start && bw_measure(dc, s + start, i - start) > BW_WIDTH) {
                s[sp] = '\n'; start = sp + 1; sp = -1;
            }
            if (c == 0) break;
            if (c == '\n') { start = i + 1; sp = -1; }
            else sp = i;
        }
    }
    pSelectObject(dc, old);
    pReleaseDC(0, dc);
}
