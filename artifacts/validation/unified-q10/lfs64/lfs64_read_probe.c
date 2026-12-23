#define _FILE_OFFSET_BITS 64
#include <stdio.h>
#include <stdint.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <sys/stat.h>
int main(int argc, char **argv)
{
    const char *path=argv[1]; struct stat st; int fd; off_t big, got; char c=0; ssize_t n; FILE *fp;
    printf("sizeof(off_t)=%d sizeof(long)=%d\n",(int)sizeof(off_t),(int)sizeof(long));
    if (stat(path,&st)!=0) { printf("stat FAIL errno=%d\n",errno); return 2; }
    printf("stat_size=%lld\n",(long long)st.st_size);
    big=((off_t)2*1024*1024*1024)+12345;
    fd=open(path,O_RDONLY);
    if (fd<0) { printf("open FAIL errno=%d\n",errno); return 3; }
    got=lseek(fd,big,SEEK_SET);
    n=read(fd,&c,1);
    printf("lseek_big=%lld read_n=%d byte=%d ok=%d errno=%d\n",(long long)got,(int)n,(int)(unsigned char)c,(int)(got==big&&n==1),(int)errno);
    close(fd);
    fp=fopen(path,"rb");
    if (fp) { int sr=fseek(fp,0,SEEK_END); long tl=ftell(fp); printf("fopen_ok=1 fseek_end_rc=%d ftell_long=%ld\n",sr,tl); fclose(fp); }
    else printf("fopen FAIL errno=%d\n",errno);
    return 0;
}
