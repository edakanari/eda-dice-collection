"""Original spatial inclusions for the crafted-dice review. No image planes."""
import math,random
import numpy as np
from refine_playability import material,rgb,mesh_geometry
from build_auxiliary import unit

TAU=math.tau

def geometry(vertices,polygons,colours=None,expected=None,smooth=True):
    v=np.asarray(vertices,float);triangles=np.array([[p[0],p[i],p[i+1]] for p in polygons for i in range(1,len(p)-1)])
    cross=np.cross(v[triangles[:,1]]-v[triangles[:,0]],v[triangles[:,2]]-v[triangles[:,0]])
    if expected is not None:
        e=np.asarray(expected);bad=np.einsum('ij,ij->i',cross,e[triangles].mean(1))<0;triangles[bad]=triangles[bad][:,[0,2,1]]
        cross=np.cross(v[triangles[:,1]]-v[triangles[:,0]],v[triangles[:,2]]-v[triangles[:,0]])
    valid=np.linalg.norm(cross,axis=1)>1e-10;triangles=triangles[valid];cross=cross[valid]
    if smooth:
        normals=np.zeros_like(v)
        for i in range(3):np.add.at(normals,triangles[:,i],cross)
        normals=unit(normals)
        attrs={'POSITION':v,'NORMAL':normals,'TEXCOORD_0':np.zeros((len(v),2))}
        if colours is not None:attrs['COLOR_0']=np.asarray(colours)
        # Strip unused degenerate-pole vertices before writing their normals.
        used,remap=np.unique(triangles,return_inverse=True)
        return {k:a[used] for k,a in attrs.items()},remap.reshape(-1,3)
    p=v[triangles].reshape(-1,3);attrs={'POSITION':p,'NORMAL':np.repeat(unit(cross),3,axis=0),'TEXCOORD_0':np.zeros((len(p),2))}
    if colours is not None:attrs['COLOR_0']=np.asarray(colours)[triangles].reshape(-1,4)
    return attrs,np.arange(len(p)).reshape(-1,3)

def frame(axis):
    axis=unit(np.array(axis,float));u=unit(np.cross(axis,[0,1,0] if abs(axis[1])<.9 else [1,0,0]));v=np.cross(axis,u)
    return np.column_stack([u,v,axis])

class Studio:
    def __init__(self,writer,key,limit,seed):
        self.w=writer;self.key=key;self.r=limit;self.rng=random.Random(seed);self.parts={};self.mats={}
    def mat(self,tag,colour,rough=.5,metal=0,trans=0,alpha=1,emit=0,sheen=False):
        ident=(tag,colour,rough,metal,trans,alpha,emit,sheen)
        if ident in self.mats:return self.mats[ident]
        m=material('Eda_'+tag+'__'+self.key,colour,rough,metal)
        m['pbrMetallicRoughness']['baseColorFactor'][3]=alpha
        ext={}
        if trans:
            ext.update(KHR_materials_transmission={'transmissionFactor':trans},KHR_materials_ior={'ior':1.46})
            if alpha>=1:ext['KHR_materials_volume']={'thicknessFactor':2,'attenuationDistance':250,'attenuationColor':[.97,.98,1]}
        if alpha<1:m['alphaMode']='BLEND';m['doubleSided']=True
        if emit:
            m['emissiveFactor']=rgb(colour);ext['KHR_materials_emissive_strength']={'emissiveStrength':emit}
        if sheen:ext['KHR_materials_sheen']={'sheenColorFactor':[.18,.16,.2],'sheenRoughnessFactor':.7}
        if ext:m['extensions']=ext;self.w.doc['extensionsUsed']=sorted(set(self.w.doc.get('extensionsUsed',[]))|set(ext))
        i=len(self.w.doc['materials']);self.w.doc['materials'].append(m);self.mats[ident]=i;return i
    def add(self,name,geom,mat):self.parts.setdefault(name,[]).append((*geom,mat))
    def finish(self,basis=None):
        names=[]
        for name,parts in self.parts.items():
            if basis is not None:
                for attrs,_,_ in parts:
                    attrs['POSITION']=attrs['POSITION']@basis.T
                    attrs['NORMAL']=attrs['NORMAL']@basis.T
            node=self.w.mesh(name+'_'+self.key,parts);names.append(self.w.doc['nodes'][node]['name'])
        return names
    def sphere(self,name,centre,scale,colour,mat,phase=None,segments=20,rings=12,bump=.10):
        centre=np.array(centre);scale=np.array(scale);phase=self.rng.random()*TAU if phase is None else phase
        vertices=[];normals=[];colours=[]
        for j in range(rings+1):
            t=math.pi*(j+.01)/(rings+.02)
            for i in range(segments):
                a=i*TAU/segments;n=np.array([math.sin(t)*math.cos(a),math.cos(t),math.sin(t)*math.sin(a)])
                wave=1+bump*(math.sin(a*3+t*4+phase)*.65+math.cos(a*5-t*3+phase)*.35)
                vertices.append(centre+n*scale*wave);normals.append(n/scale)
                c=np.array(rgb(colour))*(.90+.10*math.sin(t*4+a*2+phase));colours.append([*c,1])
        polygons=[]
        for j in range(rings):
            for i in range(segments):polygons.append([j*segments+i,j*segments+(i+1)%segments,(j+1)*segments+(i+1)%segments,(j+1)*segments+i])
        self.add(name,geometry(vertices,polygons,colours,normals),mat)
    def tube(self,name,points,radius,mat,segments=7):
        points=np.asarray(points);vertices=[];normals=[]
        for j,p in enumerate(points):
            basis=frame(points[min(j+1,len(points)-1)]-points[max(j-1,0)])
            rr=radius*(1-.35*j/max(1,len(points)-1))
            for i in range(segments):n=basis@np.array([math.cos(i*TAU/segments),math.sin(i*TAU/segments),0]);vertices.append(p+n*rr);normals.append(n)
        polygons=[]
        for j in range(len(points)-1):
            for i in range(segments):polygons.append([j*segments+i,j*segments+(i+1)%segments,(j+1)*segments+(i+1)%segments,(j+1)*segments+i])
        polygons.extend([list(reversed(range(segments))),list(range((len(points)-1)*segments,len(points)*segments))])
        self.add(name,geometry(vertices,polygons,expected=normals),mat)
    def wisps(self,colours,count=3,pastel=False,offset=(0,0,0),scale=1):
        # An implicit, noise-warped pigment volume has billowing lobes in every
        # direction. It avoids the smooth tubular ribbons of the early sample.
        mat=self.mat('OrganicPigment','#ffffff',.73 if pastel else .58,trans=.18 if pastel else .32,sheen=pastel)
        n=20;grid=np.stack(np.meshgrid(*([np.linspace(-1,1,n)]*3),indexing='ij'),-1).reshape(-1,3)
        cubes=np.array([[i*n*n+j*n+k for i,j,k in [(a,b,c),(a+1,b,c),(a+1,b+1,c),(a,b+1,c),(a,b,c+1),(a+1,b,c+1),(a+1,b+1,c+1),(a,b+1,c+1)]] for a in range(n-1) for b in range(n-1) for c in range(n-1)])
        tets=cubes[:,np.array([[0,5,1,6],[0,1,2,6],[0,2,3,6],[0,3,7,6],[0,7,4,6],[0,4,5,6]])].reshape(-1,4)
        for k in range(count):
            angle=self.rng.random()*TAU;phase=self.rng.random()*TAU
            centres=np.array([[math.cos(angle+t*2.1)*(.15+.18*math.sin(t*math.pi)),(t-.5)*.90,math.sin(angle+t*2.1)*.3] for t in np.linspace(0,1,6)])
            widths=np.array([self.rng.uniform(.23,.36) for _ in centres])
            def density(p):
                q=p+.045*np.sin(p[:,[1,2,0]]*17+phase)+.022*np.sin(p[:,[2,0,1]]*31-phase)
                d=np.sum((q[:,None,:]-centres[None,:,:])**2,axis=2)
                f=np.sum(np.exp(-d/(2*widths**2)),axis=1)
                return f*(np.clip((.94-np.linalg.norm(p,axis=1))/.18,0,1))-.86
            f=density(grid);tf=f[tets];mask=np.sum((tf>0)*np.array([1,2,4,8]),axis=1);pieces=[]
            for case in range(1,15):
                chosen=tets[mask==case]
                if not len(chosen):continue
                inside=[i for i in range(4) if case&(1<<i)];outside=[i for i in range(4) if not case&(1<<i)]
                def edge(a,b):
                    va=f[chosen[:,a]];vb=f[chosen[:,b]];t=va/(va-vb)
                    return grid[chosen[:,a]]+(grid[chosen[:,b]]-grid[chosen[:,a]])*t[:,None]
                if len(inside)==1 or len(outside)==1:
                    a=inside[0] if len(inside)==1 else outside[0];others=outside if len(inside)==1 else inside
                    pieces.append(np.stack([edge(a,b) for b in others],1))
                else:
                    a,b=inside;c,d=outside;v=[edge(a,c),edge(a,d),edge(b,d),edge(b,c)]
                    pieces.extend([np.stack([v[0],v[1],v[2]],1),np.stack([v[0],v[2],v[3]],1)])
            if not pieces:continue
            points=np.concatenate(pieces).reshape(-1,3);eps=.002;gradient=np.column_stack([(density(points+np.eye(3)[i]*eps)-density(points-np.eye(3)[i]*eps))/(2*eps) for i in range(3)])
            normals=-unit(gradient);points=(points*scale+np.array(offset))*self.r
            c1=np.array(rgb(colours[k%len(colours)]));c2=np.array(rgb(colours[(k+1)%len(colours)]));blend=np.clip(.5+points[:,1]/(self.r*1.8),0,1)
            rgba=np.column_stack([c1*(1-blend[:,None])+c2*blend[:,None],np.ones(len(points))])
            attrs,indices=geometry(points,np.arange(len(points)).reshape(-1,3),rgba,normals)
            # Preserve the analytic implicit-surface normals across tetrahedra.
            attrs['NORMAL']=normals
            self.add('OrganicClouds',(attrs,indices),mat)
    def foil(self,palette,count=90,size_range=(.025,.10)):
        for j in range(count):
            direction=unit(np.array([self.rng.uniform(-1,1) for _ in range(3)]));centre=direction*self.r*self.rng.uniform(.10,.82)
            basis=frame(unit(np.array([self.rng.uniform(-1,1) for _ in range(3)])));size=self.r*self.rng.uniform(*size_range)
            colour=palette[j%len(palette)];mat=self.mat('HoloFoil',colour,.20,.82)
            m=self.w.doc['materials'][mat];m.setdefault('extensions',{})['KHR_materials_iridescence']={'iridescenceFactor':.9,'iridescenceIor':1.3,'iridescenceThicknessMinimum':100,'iridescenceThicknessMaximum':480};m['doubleSided']=True
            self.w.doc['extensionsUsed']=sorted(set(self.w.doc.get('extensionsUsed',[]))|{'KHR_materials_iridescence'})
            n=self.rng.choice([4,5,6]);points=[centre+basis@np.array([math.cos(i*TAU/n)*size,math.sin(i*TAU/n)*size*self.rng.uniform(.5,1),self.rng.uniform(-.24,.24)*size]) for i in range(n)]
            points.append(centre+basis[:,2]*size*.35)
            self.add('FoldedFoil',geometry(points,[[i,(i+1)%n,n] for i in range(n)],smooth=False),mat)
    def sparkles(self,count=220):
        mat=self.mat('Stardust','#b8cbe8',.21,.78,emit=.12)
        for j in range(count):
            direction=unit(np.array([self.rng.uniform(-1,1) for _ in range(3)]));centre=direction*self.r*self.rng.uniform(.18,.91)
            basis=frame(unit(np.array([self.rng.uniform(-1,1) for _ in range(3)])));size=self.r*self.rng.uniform(.003,.012)
            points=[centre+basis@np.array([math.cos(a)*size,math.sin(a)*size,0]) for a in [0,TAU/3,TAU*2/3]]
            self.w.doc['materials'][mat]['doubleSided']=True
            self.add('ScatteredStardust',geometry(points,[[0,1,2]],smooth=False),mat)
    def petal(self,name,centre,axis,length,width,colour,mat,angle=0):
        basis=frame(axis);spin=np.array([[math.cos(angle),-math.sin(angle),0],[math.sin(angle),math.cos(angle),0],[0,0,1]]);basis=basis@spin
        vertices=[];rgba=[];rows=8;cols=7
        for j in range(rows):
            t=(j+.01)/(rows-1+.02)
            for i in range(cols):
                w=i/(cols-1)*2-1;q=np.array([w*width*math.sin(math.pi*t)**.65,t*length,length*(.10*math.sin(math.pi*t)+.12*w*w*math.sin(math.pi*t))])
                vertices.append(np.array(centre)+basis@q);c=np.array(rgb(colour))*(.75+.25*t);rgba.append([*c,1])
        polygons=[[j*cols+i,j*cols+i+1,(j+1)*cols+i+1,(j+1)*cols+i] for j in range(rows-1) for i in range(cols-1)]
        self.w.doc['materials'][mat]['doubleSided']=True
        self.add(name,geometry(vertices,polygons,rgba),mat)
    def flowers(self):
        petal=self.mat('DriedPetals','#ffffff',.65,sheen=True);pollen=self.mat('Pollen','#d8a34f',.65)
        for j in range(7):
            centre=np.array([self.rng.uniform(-.35,.35),self.rng.uniform(-.3,.3),self.rng.uniform(-.3,.3)])*self.r
            axis=unit(np.array([self.rng.uniform(-1,1),self.rng.uniform(-1,1),1]));colour=['#f3abc8','#fbd5df','#e889b4'][j%3]
            for k in range(5):self.petal('DriedBlossoms',centre,axis,self.r*.34,self.r*.145,colour,petal,k*TAU/5+self.rng.uniform(-.13,.13))
            self.sphere('PollenCentres',centre,self.r*np.array([.045,.045,.045]),'#e7bd7c',pollen,segments=10,rings=6,bump=.15)
        for j in range(5):self.petal('LoosePetals',np.array([self.rng.uniform(-.45,.45) for _ in range(3)])*self.r,[self.rng.random(),self.rng.random(),1],self.r*.15,self.r*.06,'#f5b7d0',petal,self.rng.random()*TAU)
    def honeycomb(self):
        wax=self.mat('Beeswax','#ba8725',.52);r=self.r*.18
        for row in range(-2,3):
            for col in range(-2,3):
                centre=np.array([(col+row*.5)*r*1.73,row*r*1.5,0])
                if np.linalg.norm(centre)>self.r*.65:continue
                centre[2]=self.r*.12*math.sin(row+col*.7)
                points=[centre+np.array([math.sin(i*TAU/6),math.cos(i*TAU/6),self.rng.uniform(-.10,.10)])*r for i in range(6)];points.append(points[0])
                self.tube('OrganicHoneycomb',points,r*.11,wax,6)
        self.wisps(['#e6a326','#b77b17','#ffd37b'],2)
    def garden(self,woodland=False):
        moss=self.mat('Moss','#ffffff',.92);stem=self.mat('MushroomStem','#eee0bd',.76);cap=self.mat('MushroomCap','#ffffff',.55);spots=self.mat('MushroomSpots','#f9ebce',.6);leaf=self.mat('Fern','#ffffff',.66)
        self.sphere('MossIsland',[0,-self.r*.35,0],self.r*np.array([.62,.16,.48]),'#395d27',moss,bump=.24)
        for j,(x,z,h) in enumerate([(-.25,.10,.52),(.28,-.08,.36),(.04,-.25,.24)]):
            base=np.array([x,-.32,z])*self.r;top=base+np.array([self.r*.045*(-1 if j%2 else 1),self.r*h,0])
            path=[base*(1-t)+top*t+np.array([math.sin(t*math.pi)*self.r*.035,0,0]) for t in np.linspace(0,1,9)]
            self.tube('CurvedMushroomStems',path,self.r*.034,stem,9)
            size=self.r*(.22 if j==0 else .17 if j==1 else .13)
            self.sphere('MushroomCanopies',top,[size,size*.43,size*.9],'#ad352c' if not woodland else '#ad7853',cap,bump=.06)
            for k in range(7):
                a=self.rng.random()*TAU;d=size*self.rng.uniform(.1,.7);q=top+np.array([math.cos(a)*d,size*.42*math.sqrt(max(0,1-(d/size)**2)),math.sin(a)*d*.9])
                self.sphere('MushroomSpots',q,[size*.075,size*.025,size*.065],'#f9ebce',spots,segments=8,rings=5,bump=0)
        for j in range(5):
            base=np.array([self.rng.uniform(-.4,.4),-.34,self.rng.uniform(-.3,.3)])*self.r
            axis=unit(np.array([self.rng.uniform(-.5,.5),1,self.rng.uniform(-.5,.5)]))
            for k in range(5):
                q=base+axis*(.06+k*.06)*self.r
                for sign in [-1,1]:self.petal('FernFronds',q,[0,0,1],self.r*(.14-k*.015),self.r*.04,'#51813e',leaf,sign*(.9+k*.05))
    def cat(self):
        black=self.mat('ObsidianCat','#16131e',.4);eyes=self.mat('CatEyes','#c2a45b',.35,.3)
        self.sphere('FamiliarBody',[0,-self.r*.15,0],self.r*np.array([.24,.31,.17]),'#16131e',black,bump=.035)
        self.sphere('FamiliarHead',[0,self.r*.24,0],self.r*np.array([.19,.17,.17]),'#16131e',black,bump=.025)
        for sign in [-1,1]:
            p=np.array([[sign*.09,.34,-.08],[sign*.23,.32,-.04],[sign*.17,.58,.01],[sign*.09,.35,.12]])*self.r
            self.add('FamiliarEars',geometry(p,[[0,1,2],[0,2,3],[1,3,2],[0,3,1]],smooth=False),black)
            self.sphere('FamiliarEyes',[sign*self.r*.075,self.r*.25,self.r*.155],[self.r*.018,self.r*.028,self.r*.014],'#c2a45b',eyes,segments=10,rings=6,bump=0)
        points=[np.array([.20+.34*math.sin(t*math.pi),-.35+.38*t,.02+.1*math.sin(t*math.pi)])*self.r for t in np.linspace(0,1,24)]
        self.tube('CurledFamiliarTail',points,self.r*.038,black,9)
    def planet(self):
        planet=self.mat('Planet','#ffffff',.35,.22);gold=self.mat('Orbit','#dab46a',.23,.8)
        centre=np.array([-.13,.08,0])*self.r
        self.sphere('TinyPlanet',centre,self.r*np.array([.26,.26,.26]),'#8775bb',planet,bump=.025)
        points=[centre+np.array([math.cos(a)*.43,math.sin(a)*.12,math.sin(a)*.35])*self.r for a in np.linspace(0,TAU,45)]
        self.tube('PlanetRings',points,self.r*.012,gold,6)
        self.wisps(['#392854','#72579d','#244b7c'],2)
    def crystals(self,palette,count=5):
        for j in range(count):
            colour=palette[j%len(palette)];mat=self.mat('NaturalCrystal',colour,.16,trans=.40)
            axis=unit(np.array([self.rng.uniform(-.6,.6),1,self.rng.uniform(-.6,.6)]));basis=frame(axis)
            centre=np.array([self.rng.uniform(-.25,.25),-.35,self.rng.uniform(-.25,.25)])*self.r
            height=self.r*self.rng.uniform(.65,.95);radius=self.r*self.rng.uniform(.10,.18)
            points=[]
            for z,factor in [(0,1),(height*.75,.9),(height,.02)]:
                points.extend([centre+basis@np.array([math.cos(i*TAU/6)*radius*factor,math.sin(i*TAU/6)*radius*factor,z]) for i in range(6)])
            faces=[list(reversed(range(6))),list(range(12,18))]
            for row in range(2):
                for i in range(6):faces.append([row*6+i,row*6+(i+1)%6,(row+1)*6+(i+1)%6,(row+1)*6+i])
            self.add('NaturalCrystalGarden',geometry(points,faces,smooth=False),mat)
    def lightning(self):
        core=self.mat('LightningCore','#d9efff',.32,emit=3.2);halo=self.mat('LightningHalo','#285cc2',.4,alpha=.25,emit=.75)
        for j in range(2):
            a=np.array([-.25 if j==0 else .25,-.65,-.1])*self.r;b=np.array([.35 if j==0 else -.35,.65,.1])*self.r
            points=[a*(1-t)+b*t+np.array([self.rng.uniform(-.11,.11),self.rng.uniform(-.035,.035),self.rng.uniform(-.11,.11)])*self.r*math.sin(t*math.pi) for t in np.linspace(0,1,18)]
            self.tube('SpatialLightning',points,self.r*.012,core,7);self.tube('SpatialLightningGlow',points,self.r*.027,halo,7)
            for k in [5,9,13]:
                start=points[k];end=start+np.array([self.rng.choice([-1,1])*.24,.22,self.rng.uniform(-.2,.2)])*self.r
                branch=[start*(1-t)+end*t+np.array([self.rng.uniform(-.04,.04),0,self.rng.uniform(-.04,.04)])*self.r*math.sin(t*math.pi) for t in np.linspace(0,1,8)]
                self.tube('SpatialLightning',branch,self.r*.006,core,6)
