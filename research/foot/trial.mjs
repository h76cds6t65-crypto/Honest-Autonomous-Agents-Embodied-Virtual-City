// SPDX-License-Identifier: LicenseRef-MITNC-1.0
// Only this adapter and synthetic dimensions are project originals.
import * as T from 'three'
import {GLTFExporter} from 'three/examples/jsm/exporters/GLTFExporter.js'
import {OBJExporter} from 'three/examples/jsm/exporters/OBJExporter.js'
import {posedRig,skinSurface} from './rig.js'
import {createFootContact,plantarBinding} from './src/extremities/foot-contact.js'
import {contactPatch,inspectContact} from './src/posing/inspect-contact.js'
import {clothSheet} from './src/clothing/cloth-sheet.js'
import {layerTree} from './src/clothing/cloth-contact.js'

const names=['foot','ball','bigtoe','indextoe','middletoe','ringtoe','littletoe'].map(s=>s+'_l')
const toes=[[67,11.5,205],[89,9,203],[107,8,196],[123,7,190],[137.5,6.5,181]]
const body=[[-55,12,9,56],[-46,28,1,71],[-31,32,0,87],[-14,34,0,95],[8,33,2,90],
 [32,32,10.5,77.5],[55,35,14,66],[75,41,6,56],[93,47,1,48],[109,48,0,42],
 [125,47,0,38],[138,43,2,32],[145,40,4,25]]
function loft(scale=1) {
  const vertices=[],triangles=[],parts=[],indices=[],weights=[],N=24
  function shell(id,x,rings) {
    const start=parts.length
    function add(z,y,dx) {
      vertices.push((100+scale*(x+dx-100))*.001,y*.001,z*.001*scale)
      const k=id ? .85 : Math.min(1,Math.max(0,(z-52)/70))
      if(id || k>.5){indices.push(id||1,id?1:0,0,0);weights.push(k,1-k,0,0)}
      else{indices.push(0,1,0,0);weights.push(1-k,k,0,0)}
      parts.push(id)
    }
    for(const [z,r,lo,hi] of rings){
      for(let i=0;i<N;i++){
        const a=i*2*Math.PI/N
        add(z,(lo+hi+(hi-lo)*Math.sin(a))/2,r*Math.cos(a))
      }
    }
    for(let row=0;row<rings.length-1;row++)for(let i=0;i<N;i++){
      const a=start+row*N+i,b=start+row*N+(i+1)%N
      triangles.push(a,b,b+N,a,b+N,a+N)
    }
    for(const end of [0,1]){
      const row=end*(rings.length-1),[z,,lo,hi]=rings[row],c=parts.length
      add(z,(lo+hi)/2,0)
      for(let i=0;i<N;i++){
        const a=start+N*row+i,b=start+N*row+(i+1)%N
        triangles.push(c,end?a:b,end?b:a)
      }
    }
  }
  shell(0,100,body)
  const joints=[.1,.072,-.016*scale,.1,.024,.107*scale]
  toes.forEach(([x,r,z],i)=>{
    joints.push((100+(x-100)*scale)*.001,.013,.146*scale)
    shell(2+i,x,[0,.12,.36,.65,.88,1].map((u,j)=>{
      const d=r*[.45,.86,1,.98,.83,.37][j]
      return [147+u*(z-147),d,1.5+r-d,1.5+r+d]
    }))
  })
  return {vertices:Array.from(new Float32Array(vertices)),triangles,indices,weights:Array.from(new Float32Array(weights)),
          names,joints,parts,parents:[-1,0,1,1,1,1,1]}
}
const geom=(p,f)=>new T.BufferGeometry().setAttribute('position',new T.Float32BufferAttribute(p,3)).setIndex(f)
function size(r){
  const g=geom(r.vertices,r.triangles)
  g.computeBoundingBox()
  return g.boundingBox.getSize(new T.Vector3()).toArray()
}
function panel(r,on) {
  const w=8,h=10,tri=[],positions=[],frames=[],series=[]
  for(let j=0;j<=h;j++)for(let i=0;i<=w;i++){
    positions.push(79+i*5.25,61,74+j*6)
    const a=j*(w+1)+i,b=a+w+1
    if(j<h&&i<w)tri.push(a,b,a+1,a+1,b,b+1)
  }
  const p=new Float32Array(positions),solve=clothSheet({positions:p},{start:0,end:p.length/3,w,h,cols:w,rows:h,closed:false,region:'train'})
  const support=on?layerTree({positions:new Float32Array(r.vertices),indices:r.triangles}):{closest:()=>false}
  const foot=geom(r.vertices,r.triangles)
  for(let i=0;i<=60;i++){
    const out=p.map(v=>v*.001)
    solve(out,{weight:92,warp:86,weft:78,bend:12,shear:23,damping:22,thickness:1},i?1/60:0,support,1)
    frames.push(Array.from(out))
    series.push(1000*inspectContact(geom(out,tri),foot).distance)
  }
  // For crossings the signed nearest-point estimate is not penetration depth.
  return {frames,tri,series}
}
window.testFoot=async()=>{
  const r=loft(),anchor=new Float32Array(r.vertices),N=r.parts.length
  const offsets=Uint32Array.from({length:N+1},(_,i)=>4*i)
  const b={jointNames:names,anchor,jointIds:r.indices,offsets,parents:r.parents,triangles:r.triangles,
           skinIndices:r.indices,skinWeights:r.weights,baseIndex:Uint32Array.from({length:N},(_,i)=>i)}
  const m={joints:r.joints,rotations:names.flatMap(()=>[0,0,0,1])}
  const {root,bones,skeleton}=posedRig(b,m),g=geom(anchor,r.triangles)
  skinSurface(g,b,m);g.computeVertexNormals()
  const mesh=new T.SkinnedMesh(g,new T.MeshStandardMaterial())
  mesh.name='ContactFixture'
  root.add(mesh);mesh.bind(skeleton);root.updateMatrixWorld(true)
  const excursions=[]
  for(let k=2;k<=6;k++){
    bones[k].rotation.x=.23;root.updateMatrixWorld(true)
    let peak=0,leak=0
    for(let i=0;i<N;i++){
      const x=new T.Vector3().fromArray(anchor,3*i),d=mesh.applyBoneTransform(i,x.clone()).distanceTo(x)
      if(r.parts[i]===k)peak=Math.max(peak,d)
      else leak=Math.max(leak,d)
    }
    excursions.push({k,peak_mm:peak*1000,leak_mm:leak*1000})
    bones[k].rotation.x=0
  }
  root.updateMatrixWorld(true)
  const glb=await new GLTFExporter().parseAsync(root,{binary:true})
  const obj=new OBJExporter().parse(mesh)
  const c=createFootContact(b)
  function floor(p) {return inspectContact(contactPatch(b,{positions:p,skin:b},'foot_l'),0).distance}
  const load=[[0,0],[.5,0],[1,0],[1,.03],[1,-.002],[0,0]].map(([share,height])=>{
    const p=anchor.map((x,i)=>x+(i%3===1?height:0)),before=floor(p),orig=p.slice()
    c.apply(p,{left:share,right:0})
    return {share,height,before,after:floor(p),active:c.pressure.filter(x=>x>0).length,maxWeight:Math.max(...c.pressure),
            maxDelta_mm:1000*Math.max(...p.map((x,i)=>Math.abs(x-orig[i])))}
  })
  return {glb:Array.from(new Uint8Array(glb)),obj,ref:r,report:{binding:plantarBinding(b,'left').groups.map(a=>a.length),
    excursions,load,sizes:[size(r),size(loft(.9))],free:panel(r,false),supported:panel(r,true)}}
}
