// SPDX-License-Identifier: LicenseRef-MITNC-1.0
// Independent CPU renderer for the exported rest mesh and sampled shape keys.
#include <cstdio>
#include <cmath>
#include <vector>
#include <algorithm>
#include <stdexcept>
using namespace std;
constexpr int W=960,H=1152,N=W*H;
struct V{
 float x=0,y=0,z=0;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(float a)const{return {x*a,y*a,z*a};}
 float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
 V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
 V unit()const{return (*this)*(1.f/sqrtf(1.e-25f+dot(*this)));}
};
struct P{ V xyz,c; };
struct F{int a,b,c;};
struct Delta{vector<V>d;float w[132];};
struct Strip{int m;vector<P>data;vector<F>faces;vector<Delta>ch;};
vector<Strip> mesh;
V color[N];float zbuf[N];unsigned char frame[N*3/4];
template<class T> void readn(FILE*f,T*p,int n){if(n<0||n>4000000||fread(p,sizeof(T),n,f)!=size_t(n))throw runtime_error("Invalid input");}
void load(const char*path){
 FILE*f=fopen(path,"rb");if(!f)throw runtime_error("Need exported triangles");
 int n,t,k;long total=0;
 while(fread(&n,sizeof(int),1,f)){
  Strip s;readn(f,&t,1);readn(f,&k,1);readn(f,&s.m,1);
  if(n<=0||n>1000000||t<=0||t>2000000||k<0||k>18)throw runtime_error("Invalid group");
  s.data.resize(n);readn(f,s.data.data(),n);s.faces.resize(t);readn(f,s.faces.data(),t);
  for(F a:s.faces)if(min({a.a,a.b,a.c})<0||max({a.a,a.b,a.c})>=n)throw runtime_error("Invalid triangle");
  s.ch.resize(k);for(auto&u:s.ch){u.d.resize(n);readn(f,u.d.data(),n);readn(f,u.w,132);}
  total+=t;mesh.push_back(move(s));
 }
 fprintf(stderr,"%zu groups, %ld triangles\n",mesh.size(),total);fclose(f);
}
void tri(P a,P b,P c){
 V u=b.xyz-a.xyz,v=c.xyz-a.xyz;
 float den=u.x*v.y-u.y*v.x;if(fabs(den)<1e-5f)return;
 int x0=max(0,(int)ceilf(min({a.xyz.x,b.xyz.x,c.xyz.x}))),x1=min(W-1,(int)max({a.xyz.x,b.xyz.x,c.xyz.x}));
 int y0=max(0,(int)ceilf(min({a.xyz.y,b.xyz.y,c.xyz.y}))),y1=min(H-1,(int)max({a.xyz.y,b.xyz.y,c.xyz.y}));
 if(x0>x1||y0>y1)return;
 float q=1.f/den;
 for(int y=y0;y<=y1;y++){
  float dy=y-a.xyz.y;
  for(int x=x0;x<=x1;x++){
   float dx=x-a.xyz.x,wa=(dx*v.y-dy*v.x)*q,wb=(dy*u.x-dx*u.y)*q;
   if(wa<-.00001f||wb<-.00001f||wa+wb>1.00001f)continue;
   int i=y*W+x;float z=a.xyz.z+wa*u.z+wb*v.z;
   if(z<zbuf[i]){color[i]=a.c*(1-wa-wb)+b.c*wa+c.c*wb;zbuf[i]=z;}
  }
 }
}
float rgb(float x){return sqrtf(max(0.f,x/(1.f+.34f*x)));}
void draw(int fr){
 float a=.13f-.105f*cosf(fr*6.2831853f/131),sn=sinf(a),cs=cosf(a);
 fill(zbuf,zbuf+N,12);
 for(int i=0;i<N;i++)color[i]=V{.031f,.023f,.065f}*(1.3f-.70f*(i/W)/H);
 for(auto&s:mesh){
  vector<P> p=s.data;vector<V> normal(p.size());
  for(auto&d:s.ch)if(d.w[fr]!=0)for(size_t i=0;i<p.size();i++)p[i].xyz=p[i].xyz+d.d[i]*d.w[fr];
  for(auto f:s.faces){
   V a=p[f.a].xyz,nd=(p[f.b].xyz-a).cross(p[f.c].xyz-a);
   for(int i:{f.a,f.b,f.c})normal[i]=normal[i]+nd;
  }
  for(size_t i=0;i<p.size();i++){
   V x=p[i].xyz,n=normal[i].unit(),c=p[i].c;
   if(n.y*cs-n.x*sn>0)n=n*(-1);
   float key=n.dot({-.48f,-.69f,.54f}),side=n.dot({.66f,-.49f,.57f});
   float soft=.46f+.55f*max(0.f,key)+.205f*max(0.f,side);
   float rim=powf(1-min(1.f,abs(n.y*cs-n.x*sn)),3)*.14f;
   float gloss=powf(max(0.f,n.dot({-.19f,-.93f,.31f})),29)*.054f;
   if(s.m==1){soft=.46f+.44f*max(0.f,key)+.14f*max(0.f,side);gloss*=1.7f;}
   if(s.m==2){soft=1.18f;rim=0;gloss=0;}
   p[i].c=V{c.x*1.05f,c.y,c.z*1.04f}*soft+V{.76f,.8f,1.f}*(rim+gloss);
   p[i].xyz={W*.5f+(x.x*cs+x.y*sn)*H/.326f,H*(.5f-(x.z-1.696f)/.326f),x.y*cs-x.x*sn};
  }
  for(auto f:s.faces)tri(p[f.a],p[f.b],p[f.c]);
 }
 const int delta[]={2,-2,W*2,-W*2,6+6*W,-6+6*W,6-6*W,-6-6*W,18,-18,18*W,-18*W,33+12*W,-33+12*W,23-30*W,-23-30*W,54*W+12,-52*W-9};
 for(int y=0,k=0;y<H;y+=2)for(int x=0;x<W;x+=2){
  V out;
  for(int i:{y*W+x,y*W+x+1,y*W+x+W,y*W+x+1+W}){
   float occ=0;
   if(zbuf[i]<8)for(int d:delta)if(i+d>=0&&i+d<N){
    float dz=zbuf[i]-zbuf[i+d];if(dz>.001f&&dz<.072f)occ+=min(1.f,(dz-.001f)*205)*(1-dz/.084f);
   }
   out=out+color[i]*(.25f*(1-.034f*occ));
  }
  for(float val:{out.x,out.y,out.z})frame[k++]=clamp((int)(255*rgb(val)+.5f),0,255);
 }
 fwrite(frame,1,sizeof(frame),stdout);
}
int main(int argc,char**argv){
 if(argc<2)return 1;load(argv[1]);
 if(argc>2){for(int i=2;i<argc;i++)draw(clamp(atoi(argv[i])-1,0,131));}
 else for(int i=0;i<132;i++){draw(i);if(i%12==0)fprintf(stderr,"frame %d\n",i+1);}
}
