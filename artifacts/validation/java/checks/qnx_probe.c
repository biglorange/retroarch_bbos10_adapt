#include <stdio.h>
#include <sys/socket.h>
#include <math.h>
int main(void) { int s=socket(0,0,0); (void)s; printf("probe %f\n", sqrt(4.0)); return 0; }
