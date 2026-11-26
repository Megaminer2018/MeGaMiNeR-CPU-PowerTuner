/* Small single-core first-touch streaming read and randomized pointer chase.
 * Not STREAM, not aggregate channel bandwidth. No privileged operations. */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <time.h>
static double now(void){ struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec*1e-9; }
static uint32_t rnd(uint32_t *s){ *s^=*s<<13;*s^=*s>>17;*s^=*s<<5;return *s; }
int main(void){
 const size_t n=16u*1024u*1024u; /* 64 MiB array, exceeds a 32 MiB CCD */
 uint32_t *a=malloc(n*sizeof(*a)),*order=malloc(n*sizeof(*order));
 if(!a||!order){free(a);free(order);return 1;}
 for(size_t i=0;i<n;i++){a[i]=(uint32_t)i;order[i]=(uint32_t)i;}
 volatile uint64_t total=0; double start=now();
 for(int k=0;k<16;k++){uint64_t sum=0;for(size_t i=0;i<n;i++)sum+=a[i];total+=sum;}
 double secs=now()-start;
 printf("Sequential read: %.2f GB/s (single worker)\n",16.0*n*sizeof(*a)/secs/1e9);
 uint32_t seed=123456789;
 for(size_t i=n-1;i>0;i--){size_t j=rnd(&seed)%(i+1);uint32_t t=order[i];order[i]=order[j];order[j]=t;}
 for(size_t i=0;i<n;i++)a[order[i]]=order[(i+1)%n];
 uint32_t cursor=order[0];free(order);start=now();
 for(size_t i=0;i<n;i++)cursor=a[cursor];
 secs=now()-start;
 printf("Dependent randomized load: %.1f ns/load (includes loop overhead); checksum %u/%llu\n",secs*1e9/n,cursor,(unsigned long long)total);
 free(a);return 0;
}
