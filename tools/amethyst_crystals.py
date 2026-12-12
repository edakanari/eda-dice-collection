"""Faceted, banded amethyst inclusions, bounded by the original core radius."""
import math
from mathutils import Vector

def mineral_core(style,radius,Builder,material,image_node):
    b=Builder()
    directions=[(0,1,0),(1,.6,.2),(-.9,.55,.3),(.25,.35,1),(-.15,.55,-1)]
    for j,axis in enumerate(directions):
        axis=Vector(axis).normalized();right=axis.cross(Vector((1,0,0)) if abs(axis.x)<.8 else Vector((0,0,1))).normalized();up=axis.cross(right)
        width=radius*(.34 if j==0 else .26);bottom=-radius*(.63 if j==0 else .48);shoulder=radius*(.58 if j==0 else .52);tip=radius*(.94 if j==0 else .83)
        pts=[];uv=[]
        for y,v in [(bottom,0),(shoulder,.78)]:
            for k in range(6):
                a=(k/6+j*.11)*math.tau;pts.append(axis*y+(right*math.cos(a)+up*math.sin(a))*width);uv.append((k/6,v))
        pts.append(axis*tip);uv.append((.5,1));faces=[tuple(reversed(range(6)))]
        for k in range(6):
            n=(k+1)%6;faces.extend([(k,n,n+6,k+6),(k+6,n+6,12)])
        b.add(pts,faces,uv)
    m=material('Mineral',style,'#ffffff',0,.17);p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Transmission Weight'].default_value=.12;p.inputs['Coat Weight'].default_value=.35
    nt=m.node_tree;nt.links.new(image_node(m,'amethyst-mineral.png').outputs['Color'],p.inputs['Base Color'])
    import bpy
    tex=image_node(m,'amethyst-mineral-normal.png');tex.image.colorspace_settings.name='Non-Color';normal=nt.nodes.new('ShaderNodeNormalMap');normal.inputs['Strength'].default_value=.2
    nt.links.new(tex.outputs['Color'],normal.inputs['Color']);nt.links.new(normal.outputs['Normal'],p.inputs['Normal'])
    # Retain the legacy core node prefix used by the viewer's focus selection.
    ob=b.object('LiquidCore_'+style['key'],m)
    for v in b.v:assert Vector(v).length<radius
    return ob
