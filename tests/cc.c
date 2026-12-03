#include <stdlib.h>
static int leader(int *p,int i){while(p[i]!=i){p[i]=p[p[i]];i=p[i];}return i;}
int reps(int n,int nf,const int *f,int *out){int *p=malloc(n*sizeof(int));if(!p)return -1;for(int i=0;i<n;i++)p[i]=i;for(int i=0;i<nf;i++){int a=leader(p,f[3*i]),b=leader(p,f[3*i+1]),c=leader(p,f[3*i+2]);p[b]=a;p[c]=a;}int k=0;for(int i=0;i<n;i++)if(leader(p,i)==i)out[k++]=i;free(p);return k;}
