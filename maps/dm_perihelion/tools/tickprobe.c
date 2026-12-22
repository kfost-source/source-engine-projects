/* tickprobe PID SECONDS: per-tick CPU time of the server's main thread.
 * Samples the thread's scheduler run time every 0.25 ms. Each time the thread is seen asleep,
 * the run time gained since the last sleep is the cost of the work burst between them; bursts
 * are summed per 15 ms tick window. Prints mean/p50/p95/p99/max tick time in ms. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <fcntl.h>
#include <unistd.h>
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec*1e3+t.tv_nsec/1e6;}
static int cmp(const void*a,const void*b){double x=*(double*)a,y=*(double*)b;return x<y?-1:x>y;}
int main(int c,char**v){
  if(c<3)return 2;
  char p[96],b[512];int n,cap=1<<20,k=0;double secs=atof(v[2]),*w=calloc(cap,sizeof(double));
  snprintf(p,96,"/proc/%s/task/%s/schedstat",v[1],v[1]);int fs=open(p,O_RDONLY);
  snprintf(p,96,"/proc/%s/task/%s/stat",v[1],v[1]);int ft=open(p,O_RDONLY);
  if(fs<0||ft<0){perror("open");return 1;}
  double t0=now(),win=t0,acc=0,total0=-1,last=-1;const double T=1000.0/66.6667;
  while(now()-t0<secs*1e3&&k<cap){
    n=pread(ft,b,511,0);if(n<=0)break;b[n]=0;char*q=strrchr(b,')');char st=q?q[2]:'?';
    n=pread(fs,b,511,0);if(n<=0)break;b[n]=0;double run=strtod(b,0)/1e6;
    if(total0<0)total0=last=run;
    if(st=='S'||st=='D'){acc+=run-last;last=run;
      double t=now();if(t-win>=T){w[k++]=acc;acc=0;win+=T;if(t-win>=T)win=t;}}
    struct timespec z={0,250000};nanosleep(&z,0);}
  double el=now()-t0;if(!k){puts("no samples");return 1;}
  qsort(w,k,sizeof(double),cmp);
  printf("ticks=%d mean=%.2f p50=%.2f p95=%.2f p99=%.2f max=%.2f ms  main_thread=%.1f%%\n",k,(last-total0)/k,w[k/2],w[(int)(k*.95)],w[(int)(k*.99)],w[k-1],100*(last-total0)/el);
  return 0;}
