#define _FILE_OFFSET_BITS 64
#include <sys/platform.h>
#include <sys/stat.h>
#include <stdio.h>
#include <unistd.h>
#include <dirent.h>
#include <fcntl.h>
#include <stddef.h>
int probe_sizeof_off_t = (int)sizeof(off_t);
int probe_sizeof_long = (int)sizeof(long);
