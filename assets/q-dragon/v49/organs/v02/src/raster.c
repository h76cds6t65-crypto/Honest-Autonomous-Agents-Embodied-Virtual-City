#include <math.h>
#include <stdint.h>
#include <stdlib.h>
/* Orthographic triangle raster with depth test. p is x,y pixels and camera-facing depth, at one scale. */
void render(int w,int h,const double *p,const int *f,int nf,const double *rgb,uint8_t *out,float *z){
  for(int i=0;i<nf;i++){
    const double *a=p+3*f[3*i], *b=p+3*f[3*i+1], *c=p+3*f[3*i+2];
    double dx1=b[0]-a[0], dy1=b[1]-a[1], dz1=b[2]-a[2], dx2=c[0]-a[0], dy2=c[1]-a[1], dz2=c[2]-a[2];
    double det=dx1*dy2-dx2*dy1;
    if(fabs(det)<1e-12)continue;
    double nx=dy1*dz2-dz1*dy2,ny=dz1*dx2-dx1*dz2,nz=det;
    double len=sqrt(nx*nx+ny*ny+nz*nz),sign=nz>=0?1.:-1.;
    double light=( -.32*nx-.45*ny+.834*nz)*sign/len;
    double shade=.62+.39*fmax(0.,light);
    unsigned char col[3];
    for(int j=0;j<3;j++)col[j]=(unsigned char)fmin(255.,rgb[j]*shade);
    int x0=fmax(0.,floor(fmin(a[0],fmin(b[0],c[0])))),x1=fmin(w-1,ceil(fmax(a[0],fmax(b[0],c[0]))));
    int y0=fmax(0.,floor(fmin(a[1],fmin(b[1],c[1])))),y1=fmin(h-1,ceil(fmax(a[1],fmax(b[1],c[1]))));
    for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
      double px=x+.5-a[0],py=y+.5-a[1],u=(px*dy2-py*dx2)/det,v=(dx1*py-dy1*px)/det;
      if(u<0||v<0||u+v>1.)continue;
      double d=a[2]+u*dz1+v*dz2; int j=y*w+x;
      if(d<z[j])continue;
      z[j]=d;out[3*j]=col[0];out[3*j+1]=col[1];out[3*j+2]=col[2];
    }
  }
}
