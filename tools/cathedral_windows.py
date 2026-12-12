"""Symmetric pointed windows and sculpted quatrefoils, distinct from mosaic."""
import math
from mathutils import Vector
def cathedral_window(panes,dark,xyz,local,r,poly,normal,polygon_ring,clip_polygon):
    centre=Vector((0,0));inner=[q*.91 for q in local]
    for i,(a,b) in enumerate(zip(inner,inner[1:]+inner[:1])):
        panes[i%len(panes)].add([xyz(q,.04) for q in [centre,a,b]],[(0,1,2)])
    def lead(a,b,width=.055):
        if (b-a).length<1e-5:return
        d=b-a;n=Vector((-d.y,d.x)).normalized()*r*width*.5;qs=clip_polygon([a-n,b-n,b+n,a+n],inner)
        if len(qs)<3:return
        count=len(qs);verts=[xyz(q,z) for z in [.3,.95] for q in qs]
        fs=[tuple(reversed(range(count))),tuple(range(count,count*2))]
        fs.extend((i,(i+1)%count,(i+1)%count+count,i+count) for i in range(count))
        dark.add(verts,fs)
    def path(qs,closed=False,width=.055):
        for a,b in zip(qs,qs[1:]+([qs[0]] if closed else [])):lead(a,b,width)
    # A tall pointed arch, fitted inside even a triangular D20 face.
    w=.50*r;spring=.18*r;top=min(1.14*r,max(q.y for q in inner)*.92);bottom=-.77*r
    arch=[Vector((-w,bottom)),Vector((-w,spring))]
    for i in range(1,10):
        t=i/9;arch.append(Vector((-w*(1-t)**2, spring*(1-t)**2+2*(1-t)*t*(top-.12*r)+t*t*top)))
    for i in range(1,10):
        t=i/9;arch.append(Vector((w*t*t,top*(1-t)**2+2*(1-t)*t*(top-.12*r)+t*t*spring)))
    arch.append(Vector((w,bottom)))
    fill=clip_polygon(arch,inner)
    if len(fill)>2:panes[1].add([xyz(q,.12) for q in fill],[tuple(range(len(fill)))])
    path(arch,True,.065)
    # A four-lobed rose window above the numeral and a lower paired mullion.
    c=Vector((0,top*.62));rad=min(.15*r,top*.14)
    for angle in [0,math.pi/2,math.pi,math.pi*1.5]:
        lobec=c+Vector((math.cos(angle),math.sin(angle)))*rad*.56
        qs=[lobec+Vector((math.cos(i*math.tau/14),math.sin(i*math.tau/14)))*rad*.64 for i in range(14)]
        path(qs,True,.035)
    for x in [-.22,.22]:lead(Vector((x*r,bottom)),Vector((x*r,-.5*r)),.045)
    polygon_ring(dark,poly,normal,[(.99,.05),(.97,1.05),(.89,1.05),(.87,.05)])
