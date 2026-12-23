/* Dump nano_j2me font metrics and glyph boxes for builtin and TTF paths. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "nj2me/nj_gfx.h"
#include "nj_ttf.h"

static void *my_alloc(void *ud, nj_size n) { (void)ud; return malloc(n); }

static void dump_face(const char *label, const nj_font *f, const nj_u2 *chars, int n)
{
    int i;
    printf("FACE %s: height=%d ascent=%d descent=%d leading=%d glyph_w=%d glyph_h=%d bitmap_cov=%d cov=%d prop=%d\n",
           label, f->height, f->ascent, f->descent, f->leading,
           f->glyph_w, f->glyph_h, f->bitmap_coverage, f->coverage, f->proportional);
    for (i = 0; i < n; i++) {
        nj_u2 ch = chars[i];
        int w = 0, h = 0;
        const nj_u1 *bits = NULL;
        int adv = nj_font_char_width(f, ch);
        if (f->glyph_lookup)
            bits = f->glyph_lookup(f->glyph_ud, ch, &w, &h);
        if (bits && w > 0 && h > 0) {
            printf("  U+%04X lookup w=%d h=%d adv=%d glyph_ascent=%d provider_cov=%d\n",
                   ch, w, h, adv, f->glyph_ascent ? f->glyph_ascent : f->ascent,
                   f->coverage);
        } else if (ch >= f->first_char && ch <= f->last_char && f->bitmap) {
            printf("  U+%04X fixed w=%d h=%d adv=%d cov=%d\n",
                   ch, f->glyph_w, f->glyph_h, adv, f->bitmap_coverage);
        } else {
            printf("  U+%04X MISS adv=%d\n", ch, adv);
        }
    }
}

int main(int argc, char **argv)
{
    const char *fontpath = argc > 1 ? argv[1] : NULL;
    static const nj_u2 chars[] = { 'A', 'g', '1', 'W', 'i', 0x4E2D /*中*/, 0xFF0C /*，*/, '.' };
    const int nchars = (int)(sizeof chars / sizeof chars[0]);
    const int sizes[3] = { NJ_FONT_SIZE_SMALL, NJ_FONT_SIZE_MEDIUM, NJ_FONT_SIZE_LARGE };
    const char *snames[3] = { "SMALL", "MEDIUM", "LARGE" };
    int si;

    printf("== BUILTIN ==\n");
    for (si = 0; si < 3; si++) {
        const nj_font *f = nj_font_builtin(sizes[si], NJ_FONT_STYLE_PLAIN);
        char label[64]; snprintf(label, sizeof label, "builtin-%s-plain", snames[si]);
        dump_face(label, f, chars, nchars);
    }

    if (!fontpath) return 0;
    FILE *fp = fopen(fontpath, "rb");
    if (!fp) { perror(fontpath); return 1; }
    fseek(fp, 0, SEEK_END); long len = ftell(fp); fseek(fp, 0, SEEK_SET);
    nj_u1 *data = malloc((size_t)len);
    if (fread(data, 1, (size_t)len, fp) != (size_t)len) { perror("read"); return 1; }
    fclose(fp);

    printf("== TTF native header probe (%s, %ld bytes) ==\n", fontpath, len);
    for (int em = 8; em <= 24; em++) {
        nj_size bytes = nj_ttf_sizeof(32);
        void *mem = malloc(bytes);
        nj_ttf *t = nj_ttf_open(mem, bytes, data, (nj_u4)len, em);
        if (!t) { printf("  em=%d OPEN FAILED\n", em); }
        else {
            nj_font f;
            nj_ttf_font(t, &f, NJ_FONT_STYLE_PLAIN, NJ_FONT_SIZE_SMALL);
            printf("  em=%d height=%d ascent=%d descent=%d leading=%d default_adv=%d\n",
                   em, f.height, f.ascent, f.descent, f.leading, f.glyph_w);
        }
        free(mem);
    }

    nj_fontset fs;
    memset(&fs, 0, sizeof fs);
    if (nj_fontset_use_ttf(&fs, data, (nj_u4)len, my_alloc, NULL) != NJ_FONTSET_SLOTS) {
        printf("nj_fontset_use_ttf FAILED\n");
        return 1;
    }
    printf("== TTF FONTSET (em fitted to builtin boxes) ==\n");
    for (si = 0; si < 3; si++) {
        const nj_font *f = nj_fontset_get(&fs, sizes[si], NJ_FONT_STYLE_PLAIN);
        char label[64]; snprintf(label, sizeof label, "ttf-%s-plain", snames[si]);
        dump_face(label, f, chars, nchars);
    }
    return 0;
}

/* Link stubs: the public TTF-file helpers reference VM host tracking, unused here. */
#include "nj2me/nj_vm.h"
void *nj_host_alloc(nj_vm *vm, nj_size n) { (void)vm; return calloc(1, n); }
void nj_host_free(nj_vm *vm, void *p) { (void)vm; free(p); }
