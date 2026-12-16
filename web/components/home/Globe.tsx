"use client";
import { useEffect, useRef, useState } from "react";
import land from "./continents.json";

const rad = Math.PI / 180;
const { sin, cos, PI } = Math;
const points = land.flatMap(([lat,...row])=> row.map(lon=> {
  const a=lat!*rad/100,b=lon*rad/100;
  return [cos(a)*sin(b),sin(a),cos(a)*cos(b)] as const;
}));

export function Globe(){
 const ref=useRef<HTMLCanvasElement>(null);
 const angle=useRef(17);
 const drag=useRef<number|null>(null);
 const [spin,setSpin]=useState(false);
 useEffect(()=>{setSpin(!matchMedia("(prefers-reduced-motion: reduce)").matches)},[]);
 useEffect(()=>{
   const el=ref.current!;
   const c=el.getContext("2d")!;
   const r=193, tilt=22*rad;
   let id=0, last=0, before=NaN;
   function paint(time:number){
    id=requestAnimationFrame(paint);
    if(time-last<40)return;
    if(spin && drag.current===null)angle.current+=Math.min(60,time-last)*.002;
    last=time;
    if(before===angle.current)return;
    before=angle.current;
    const a=before*rad,sa=sin(a),ca=cos(a);
    c.setTransform(2,0,0,2,600,460);
    c.clearRect(-300,-230,600,460);
    const circle=(x:number,y:number,size:number)=>{c.beginPath();c.arc(x,y,size,0,2*PI)};
    const glow=c.createRadialGradient(0,0,180,0,0,230);
    glow.addColorStop(0,"#17dfff77");glow.addColorStop(1,"#287eff00");
    circle(0,0,230);c.fillStyle=glow;c.fill();
    circle(0,0,r);const sea=c.createRadialGradient(-72,-120,10,0,0,r);
    sea.addColorStop(0,"#104d78");sea.addColorStop(.75,"#061935");sea.addColorStop(.95,"#10336a");sea.addColorStop(1,"#287bba");
    c.fillStyle=sea;c.fill();c.strokeStyle="#61ebff";c.stroke();
    c.save();c.rotate(-.16);
    function plot(x:number,y:number,z:number){
      const X=x*ca-z*sa,Z=x*sa+z*ca;
      return [X*r,(Z*sin(tilt)-y*cos(tilt))*r,Z*cos(tilt)+y*sin(tilt)] as const;
    }
    c.strokeStyle="#80caff3a";c.lineWidth=.65;
    for(let j=-180;j<180;j+=15){
     c.beginPath();
     for(let i=-180;i<=180;i+=2){
      const u=i*rad,v=j*rad;
      const [x,y,z]=plot(cos(u)*sin(v),sin(u),cos(u)*cos(v));
      if(z>0)c.lineTo(x,y);else c.moveTo(x,y);
     }
     c.stroke();
    }
    for(let j=-75;j<=75;j+=15){
      c.beginPath();c.ellipse(0,-r*sin(j*rad)*cos(tilt),r*cos(j*rad),r*cos(j*rad)*sin(tilt),0,0,PI);c.stroke()
    }
    const tint=c.createLinearGradient(-165,-130,155,110);
    tint.addColorStop(0,"#acbaff");tint.addColorStop(.45,"#57f2f0");tint.addColorStop(1,"#5892ff");
    c.fillStyle=tint;
    for(const p of points){
      const [x,y,z]=plot(...p);if(z<0)continue;
      const w=.58+z*.89; c.globalAlpha=.32+.68*z;
      c.fillRect(x-w,y-w,2*w,2*w)
    }
    c.globalAlpha=1;c.restore();
    for(const [i,t] of [-.38,.46,-.97].entries()){
      c.save();c.rotate(t);
      const rx=273-i*23,ry=47+i*17;
      c.beginPath();c.ellipse(0,0,rx,ry,0,-.82,PI+.82);
      c.strokeStyle=["#59faffab","#ae90ffab","#95ccffa8"][i]!; c.stroke();
      for(const delta of [0,PI]){
        const k=(i*1.7+delta+a*2)% (2*PI);
        if(k>PI+.82&&k<2*PI-.82)continue;
        const x=rx*cos(k),y=ry*sin(k);
        circle(x,y,4);c.fillStyle="#fff";c.shadowColor=i===1?"#ce74ff":"#1afaf2";
        c.shadowBlur=20;c.fill();c.fill();circle(x,y,8);c.stroke();
      }
      c.restore();
    }
   }
   paint(100);
   return ()=>cancelAnimationFrame(id)
 },[spin]);
 return <div className="planet">
 <canvas ref={ref} width="1200" height="920" aria-hidden="true"
 onPointerDown={e=>{drag.current=e.clientX;e.currentTarget.setPointerCapture(e.pointerId)}}
 onPointerMove={e=>{if(drag.current!==null){angle.current-=(e.clientX-drag.current)*.55;drag.current=e.clientX}}}
 onLostPointerCapture={()=>{drag.current=null}}/>
 <div className="spin">
 <button aria-label="Rotate globe left" onClick={()=>angle.current+=25}>←</button>
 <button onClick={()=>setSpin(!spin)}>{spin?"Pause":"Rotate"}</button>
 <button aria-label="Rotate globe right" onClick={()=>angle.current-=25}>→</button>
 </div></div>
}
