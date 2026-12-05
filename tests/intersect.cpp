// Transverse triangle-to-triangle crossings. Positions are world-space metres.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <numeric>
#include <vector>

using Point = std::array<double, 3>;
using Triangle = std::array<Point, 3>;

Point minus(Point a, Point b) { return {a[0]-b[0], a[1]-b[1], a[2]-b[2]}; }
double dot(Point a, Point b) { return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]; }
Point cross(Point a, Point b) {
    return {a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]};
}
struct Box {
    Point lo{1e50,1e50,1e50}, hi{-1e50,-1e50,-1e50};
    void include(Point p) {
        for (int k=0;k<3;k++) { lo[k]=std::min(lo[k],p[k]); hi[k]=std::max(hi[k],p[k]); }
    }
    bool overlaps(const Box& b) const {
        for (int k=0;k<3;k++) if (lo[k]>b.hi[k] || hi[k]<b.lo[k]) return false;
        return true;
    }
};
struct Node { Box box; int first, last, left=-1, right=-1; };
struct Mesh {
    const float* vertices; const int* faces;
    std::vector<int> order;
    std::vector<Box> boxes;
    std::vector<Node> nodes;
    Point point(int i) const {
        return {vertices[3*i],vertices[3*i+1],vertices[3*i+2]};
    }
    Triangle triangle(int id) const {
        return {point(faces[3*id]),point(faces[3*id+1]),point(faces[3*id+2])};
    }
    int partition(int first,int last) {
        Node n; n.first=first; n.last=last;
        for(int j=first;j<last;j++){ n.box.include(boxes[order[j]].lo); n.box.include(boxes[order[j]].hi); }
        int id=nodes.size(); nodes.push_back(n);
        if (last-first>8) {
            Point extent=minus(n.box.hi,n.box.lo);
            int axis=std::max_element(extent.begin(),extent.end())-extent.begin();
            int mid=(first+last)/2;
            std::nth_element(order.begin()+first,order.begin()+mid,order.begin()+last,[&](int a,int b){
                return boxes[a].lo[axis]+boxes[a].hi[axis]<boxes[b].lo[axis]+boxes[b].hi[axis];
            });
            int left=partition(first,mid), right=partition(mid,last);
            nodes[id].left=left; nodes[id].right=right;
        }
        return id;
    }
    Mesh(const float* v,const int* f,int n):vertices(v),faces(f),order(n),boxes(n) {
        std::iota(order.begin(),order.end(),0);
        for(int i=0;i<n;i++) for(auto p:triangle(i)) boxes[i].include(p);
        partition(0,n);
    }
};
bool pierces(const Triangle& a,const Triangle& b,Point& location) {
    Point u=minus(b[1],b[0]), v=minus(b[2],b[0]), normal=cross(u,v);
    double n2=dot(normal,normal);
    if (!n2) return false;
    double sd[3], eps=1e-8*std::sqrt(n2);
    for(int j=0;j<3;j++) sd[j]=dot(minus(a[j],b[0]),normal);
    for(int i=0;i<3;i++){
        int j=(i+1)%3; double s=sd[i], t=sd[j];
        if (!((s>eps && t< -eps)||(t>eps && s< -eps))) continue;
        for(int k=0;k<3;k++) location[k]=a[i][k]+s/(s-t)*(a[j][k]-a[i][k]);
        Point at=minus(location,b[0]);
        double alpha=dot(cross(at,v),normal)/n2, beta=dot(cross(u,at),normal)/n2;
        if(alpha>1e-7 && beta>1e-7 && 1-alpha-beta>1e-7) return true;
    }
    return false;
}
struct Hit { int a,b; double x,y,z; };
struct Scan {
    const Mesh& a; const Mesh& b; bool same, record;
    std::int64_t count=0;
    std::vector<Hit> hits;
    void test(int i,int j){
        if (!a.boxes[i].overlaps(b.boxes[j])) return;
        Triangle t=a.triangle(i),s=b.triangle(j);
        if(same) for(auto x:t) for(auto y:s) if(x==y) return;
        Point p;
        if (!pierces(t,s,p) && !pierces(s,t,p)) return;
        count++;
        if(record) hits.push_back({i,j,p[0],p[1],p[2]});
    }
    void visit(int i,int j) {
        const Node& p=a.nodes[i]; const Node& q=b.nodes[j];
        if(!p.box.overlaps(q.box)) return;
        if(same && i==j) {
            if(p.left<0) {
                for(int x=p.first;x<p.last;x++) for(int y=x+1;y<p.last;y++) test(a.order[x],a.order[y]);
            } else {visit(p.left,p.left); visit(p.left,p.right); visit(p.right,p.right);}
        } else if (p.left<0 && q.left<0) {
            for(int x=p.first;x<p.last;x++) for(int y=q.first;y<q.last;y++) test(a.order[x],b.order[y]);
        } else if(q.left<0 || (p.left>=0 && p.last-p.first>=q.last-q.first)) {
            visit(p.left,j); visit(p.right,j);
        } else {visit(i,q.left); visit(i,q.right);}
    }
};
extern "C" {
Mesh* mesh_new(const float* v,const int* f,int n){return new Mesh(v,f,n);}
void mesh_free(Mesh* m){delete m;}
Scan* scan_new(Mesh* a,Mesh* b,int record){auto s=new Scan{*a,*b,a==b,record!=0};s->visit(0,0);return s;}
std::int64_t scan_count(Scan* s){return s->count;}
void scan_copy(Scan* s,Hit* dest){std::copy(s->hits.begin(),s->hits.end(),dest);}
void scan_free(Scan* s){delete s;}
}
