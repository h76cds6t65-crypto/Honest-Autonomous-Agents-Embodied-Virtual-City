// Orthographic, two-sided z-buffer for measured mesh previews.
#include <math.h>
#include <stdint.h>
void draw(int w,int h,const float *p,const int *f,int nf,const float* n,const float* cam,const int* mat,const float* rgb,uint8_t* out,float* depth){
 for(int i=0;i<nf;i++){
    const int* k=f+3*i; const float *a=p+3*k[0],*b=p+3*k[1],*c=p+3*k[2];
    float dx=b[0]-a[0],dy=b[1]-a[1],ex=c[0]-a[0],ey=c[1]-a[1],det=dx*ey-dy*ex;
    if(fabsf(det)<1e-9f)continue;
    int xmin=fmaxf(0,floorf(fminf(a[0],fminf(b[0],c[0])))),xmax=fminf(w-1,ceilf(fmaxf(a[0],fmaxf(b[0],c[0]))));
    int ymin=fmaxf(0,floorf(fminf(a[1],fminf(b[1],c[1])))),ymax=fminf(h-1,ceilf(fmaxf(a[1],fmaxf(b[1],c[1]))));
    for(int y=ymin;y<=ymax;y++)for(int x=xmin;x<=xmax;x++){
        float px=x+.5f-a[0],py=y+.5f-a[1],s=(px*ey-py*ex)/det,t=(dx*py-dy*px)/det,r=1-s-t;
        if(r< -1.e-5f||s< -1.e-5f||t< -1.e-5f)continue;
        int j=y*w+x;float z=r*a[2]+s*b[2]+t*c[2];
        if(z<=depth[j])continue;
        depth[j]=z;float normal[3],v=0,light=0,n2=0;
        for(int l=0;l<3;l++){normal[l]=r*n[3*k[0]+l]+s*n[3*k[1]+l]+t*n[3*k[2]+l];n2+=normal[l]*normal[l];}
        float inv=1/(sqrtf(n2)+1e-12f);
        for(int l=0;l<3;l++){v+=normal[l]*inv*cam[l];light+=normal[l]*inv*cam[l+3];}
        if(v<0){v=-v;light=-light;}
        float br=.60f+.36f*fmaxf(light,0)+.09f*v, spec=4*powf(fmaxf(light,0),14);
        for(int l=0;l<3;l++)out[3*j+l]=(uint8_t)fminf(255,rgb[3*mat[i]+l]*br+spec);
    }
 }
}
