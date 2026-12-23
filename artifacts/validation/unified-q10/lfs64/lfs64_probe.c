#define _FILE_OFFSET_BITS 64
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <dirent.h>
#include <sys/stat.h>
#include <sys/types.h>

static int make_dir(const char *p) { return mkdir(p, 0777); }

int main(int argc, char **argv)
{
    const char *base = argc > 1 ? argv[1] : "/tmp";
    char dir[1024], path[1200];
    int fd; ssize_t n; off_t big, got; struct stat st; char ch='X', out=0; int rc=0;
    printf("sizeof(off_t)=%d sizeof(long)=%d sizeof(size_t)=%d\n", (int)sizeof(off_t), (int)sizeof(long), (int)sizeof(size_t));
    snprintf(dir, sizeof(dir), "%s/lfs64_probe_dir", base);
    make_dir(dir);
    snprintf(path, sizeof(path), "%s/big_sparse.bin", dir);
    unlink(path);
    big = ((off_t)2 * 1024 * 1024 * 1024) + 12345;
    fd = open(path, O_CREAT|O_RDWR|O_TRUNC, 0666);
    if (fd < 0) { printf("open_create FAIL errno=%d\n", errno); return 2; }
    got = lseek(fd, big, SEEK_SET);
    if (got != big) { printf("lseek_big FAIL got=%lld errno=%d\n", (long long)got, errno); rc=3; }
    n = write(fd, &ch, 1);
    if (n != 1) { printf("write_at_big FAIL n=%d errno=%d\n", (int)n, errno); rc=4; }
    close(fd);
    if (stat(path, &st) != 0) { printf("stat FAIL errno=%d\n", errno); rc=5; }
    else printf("stat_size=%lld expected=%lld stat_ok=%d\n", (long long)st.st_size, (long long)(big+1), (int)(st.st_size==big+1));
    fd = open(path, O_RDONLY);
    if (fd < 0) { printf("open_read FAIL errno=%d\n", errno); rc=6; }
    else {
        got = lseek(fd, big, SEEK_SET);
        n = read(fd, &out, 1);
        printf("read_at_big got=%lld n=%d byte=%d ok=%d\n", (long long)got, (int)n, (int)(unsigned char)out, (int)(got==big && n==1 && out==ch));
        close(fd);
    }
    /* Check the known 32-bit long fseek/ftell boundary on QNX */
    {
        FILE *fp = fopen(path, "rb");
        if (!fp) printf("fopen FAIL errno=%d\n", errno);
        else {
            int sr = fseek(fp, 0, SEEK_END);
            long tl = ftell(fp);
            printf("fopen_ok=1 fseek_end_rc=%d ftell_long=%ld (expected overflow/limited if <2GiB)\n", sr, tl);
            fclose(fp);
        }
    }
    /* readdir mapped to readdir64; count entries in a populated dir */
    {
        DIR *d = opendir(dir);
        struct dirent *e; int cnt=0;
        if (d) { while ((e = readdir(d)) != NULL) { cnt++; } closedir(d); printf("readdir_count=%d (includes . and .. and big_sparse.bin if present)\n", cnt); }
        else printf("opendir FAIL errno=%d\n", errno);
    }
    unlink(path); rmdir(dir);
    return rc;
}
