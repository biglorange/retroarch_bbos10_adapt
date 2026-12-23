#define _QNX_SOURCE 1
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <sys/types.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    setvbuf(stdout, NULL, _IONBF, 0);
    const char *dir = argc > 1 ? argv[1] : ".";
    char path[1024];
    int fd;
    off_t pos;
    struct stat st;
    struct statvfs sv1, sv2;
    DIR *d;
    struct dirent *de;
    int found = 0;
    unsigned long long free1, free2;
    printf("sizeof(off_t)=%u sizeof(off_t)=%u sizeof(long)=%u\n",
           (unsigned)sizeof(off_t), (unsigned)sizeof(off_t), (unsigned)sizeof(long));
    snprintf(path, sizeof(path), "%s/lfs64_probe.bin", dir);
    unlink(path);
    fd = open(path, O_CREAT | O_RDWR | O_TRUNC, 0644);
    if (fd < 0) { printf("open FAIL errno=%d (%s)\n", errno, strerror(errno)); return 1; }
    if (write(fd, "LFS64", 5) != 5) { printf("write FAIL errno=%d\n", errno); close(fd); unlink(path); return 1; }
    errno = 0;
    pos = lseek(fd, (off64_t)0x80000001ULL, SEEK_SET);
    printf("lseek_2gib=%lld errno=%d\n", (long long)pos, errno);
    if (pos != (off64_t)0x80000001ULL) { close(fd); unlink(path); return 2; }
    pos = lseek(fd, 0, SEEK_SET);
    printf("lseek_rewind=%lld\n", (long long)pos);
    close(fd);
    if (stat(path, &st) != 0) { printf("stat FAIL errno=%d\n", errno); unlink(path); return 3; }
    printf("stat_size=%lld\n", (long long)st.st_size);
    d = opendir(dir);
    if (!d) { printf("opendir FAIL errno=%d\n", errno); unlink(path); return 4; }
    while ((de = readdir(d)) != NULL) {
        if (!strcmp(de->d_name, "lfs64_probe.bin")) found = 1;
    }
    closedir(d);
    printf("readdir_found=%d\n", found);
    if (argc > 2 && !strcmp(argv[2], "sparse")) {
        printf("sparse_ftruncate_skipped=STORAGE_UNSAFE\n");
    }
    if (0) {
        if (statvfs(dir, &sv1) != 0) { printf("statvfs1 FAIL errno=%d\n", errno); }
        fd = open(path, O_RDWR);
        free1 = (unsigned long long)sv1.f_bavail * (unsigned long long)sv1.f_frsize;
        if (fd >= 0 && ftruncate(fd, (off64_t)0x80000001ULL) == 0) {
            struct stat st2;
            if (fstat(fd, &st2) == 0)
                printf("ftruncate_size=%lld\n", (long long)st2.st_size);
            if (statvfs(dir, &sv2) == 0) {
                free2 = (unsigned long long)sv2.f_bavail * (unsigned long long)sv2.f_frsize;
                printf("sparse_free_before=%llu after=%llu delta_used=%lld\n",
                       free1, free2, (long long)(free1 - free2));
            }
        } else {
            printf("ftruncate FAIL errno=%d\n", errno);
        }
        if (fd >= 0) close(fd);
    }
    unlink(path);
    printf("LFS64_PROBE_DONE\n");
    return 0;
}
