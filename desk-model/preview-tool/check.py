import json,struct,numpy as np,sys,math
def load(p):
    b=open(p,'rb').read();m,v,L=struct.unpack('<4sII',b[:12]);assert m==b'glTF' and v==2 and L==len(b)
    n=struct.unpack('<I',b[12:16])[0];return json.loads(b[20:20+n]),b[28+n:],len(b)
def pos(J,B,i):
    a=J['accessors'][i];v=J['bufferViews'][a['bufferView']];o=v.get('byteOffset',0)+a.get('byteOffset',0);st=v.get('byteStride',12)
    return np.ndarray((a['count'],3),'<f4',B,o,(st,4)).copy()
for p in ('old.glb','desk.glb'):
    J,B,L=load(p);tot=0;prims=0;lo=[];hi=[];per={}
    print('==',p,L/1e6,'MB',J.get('extensionsRequired'),'images',len(J.get('images',[])),'materials',len(J['materials']))
    for i in J['scenes'][0]['nodes']:
        n=J['nodes'][i];ex=n.get('extras',{});assert ex.get('machine') in('desk','server','ender','centauri'),n;t=np.array(n.get('translation',[0,0,0]))
        c=''
        if 'mesh' in n:
            P=[];k=0
            for q in J['meshes'][n['mesh']]['primitives']: P.append(pos(J,B,q['attributes']['POSITION']));k+=J['accessors'][q['indices']]['count']//3;prims+=1
            P=np.vstack(P);assert np.isfinite(P).all();tot+=k;w=P+t;lo.append(w.min(0));hi.append(w.max(0));m=per.setdefault(ex['machine'],[[],[]]);m[0].append(w.min(0));m[1].append(w.max(0));c=f'{k} tris'
            if 'spin' in ex:
                a=np.array(ex['spin']);a/=np.linalg.norm(a);r=P-np.outer(P@a,a);u=np.cross(a,[0,1,0] if abs(a[1])<.9 else [1,0,0]);u/=np.linalg.norm(u);v=np.cross(a,u)
                off=[(r@d).max()+(r@d).min() for d in(u,v)];c+=f' axis offset mm {np.round(np.array(off)*500,2)}'
        print(n['name'],t.round(4).tolist(),json.dumps(ex),c)
    print('tris',tot,'draws',prims,'bounds',np.min(lo,0).round(3),np.max(hi,0).round(3))
    for k,(a,b) in per.items():print('  ',k,np.min(a,0).round(3),np.max(b,0).round(3))
