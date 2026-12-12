"""Linear resistor-sheet current collection and Joule heat maps.

Uniform reaction-current injection is prescribed, not solved electrochemistry.
Unit sheet conductance and contact inputs may be synthetic shape hypotheses.
Each internal face's Joule loss is split equally between neighboring cells.
"""
import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import spsolve


def patch_contacts(nx,ny,lx,ly,edge,start,stop,conductance_per_m):
    if min(nx,ny)<1 or min(lx,ly)<=0 or not np.isfinite([lx,ly,start,stop,conductance_per_m]).all():
        raise ValueError("invalid contact grid")
    if edge not in ("north","south","west","east"):
        raise ValueError("unknown contact edge")
    horizontal=edge in ("north","south")
    n=nx if horizontal else ny
    length=lx if horizontal else ly
    if not 0<=start<stop<=length or conductance_per_m<=0:
        raise ValueError("invalid contact patch")
    e=np.linspace(0,length,n+1)
    g=conductance_per_m*np.maximum(0,np.minimum(e[1:],stop)-np.maximum(e[:-1],start))
    out=np.zeros((ny,nx))
    if edge=="north": out[-1,:]=g
    elif edge=="south": out[0,:]=g
    elif edge=="west": out[:,0]=g
    else: out[:,-1]=g
    return out


def collector(nx,ny,lx,ly,sheet_S,contact_G,current_A):
    if min(nx,ny)<1 or not np.isfinite([lx,ly,sheet_S,current_A]).all() or min(lx,ly,sheet_S)<=0:
        raise ValueError("invalid collector inputs")
    cg=np.asarray(contact_G,dtype=float)
    if cg.shape!=(ny,nx) or not np.isfinite(cg).all() or np.any(cg<0) or cg.sum()<=0:
        raise ValueError("collector requires a grounded terminal contact")
    n=nx*ny
    dx,dy=lx/nx,ly/ny
    pairs=[]
    rr,cc,vv=[],[],[]
    for y in range(ny):
        for x in range(nx):
            a=y*nx+x
            for xx,yy,g in ((x+1,y,sheet_S*dy/dx),(x,y+1,sheet_S*dx/dy)):
                if xx>=nx or yy>=ny:
                    continue
                b=yy*nx+xx
                pairs.append((a,b,g))
                rr.extend([a,a,b,b]);cc.extend([a,b,a,b]);vv.extend([g,-g,-g,g])
    mat=coo_matrix((vv,(rr,cc)),shape=(n,n)).tocsc()+diags(cg.ravel(),format="csc")
    injection=np.full(n,current_A/n)
    phi=spsolve(mat,injection)
    sheet_heat=np.zeros(n)
    for a,b,g in pairs:
        loss=g*(phi[a]-phi[b])**2
        sheet_heat[a]+=.5*loss
        sheet_heat[b]+=.5*loss
    contact_heat=cg.ravel()*phi**2
    terminal_current=float(cg.ravel()@phi)
    work=float(injection@phi)
    diss=float(sheet_heat.sum()+contact_heat.sum())
    residual=float(np.max(np.abs(mat@phi-injection)))
    if not np.isfinite(phi).all() or not np.isclose(terminal_current,current_A,rtol=1e-8,atol=1e-10) or not np.isclose(work,diss,rtol=1e-8,atol=1e-12):
        raise ArithmeticError("collector current/power closure failed")
    return {"potential_V":phi.reshape(ny,nx),"collector_W":sheet_heat.reshape(ny,nx),
            "contact_W":contact_heat.reshape(ny,nx),"terminal_current_A":terminal_current,
            "injected_power_W":work,"dissipated_power_W":diss,"max_kcl_residual_A":residual}


def pair_weights(nx,ny,lx,ly,sheet_S=1.,contact_per_m=50.):
    """Two independent collector sheets, opposite current signs.

    Relative conductances and contact positions are illustrative, not foil
    properties or identified resistance. Return combined unit-sum heat weights.
    """
    a=patch_contacts(nx,ny,lx,ly,"north",.12*lx,.36*lx,contact_per_m)
    b=patch_contacts(nx,ny,lx,ly,"north",.64*lx,.88*lx,contact_per_m)
    pos=collector(nx,ny,lx,ly,sheet_S,a,1.)
    neg=collector(nx,ny,lx,ly,sheet_S,b,-1.)
    c=pos["collector_W"]+neg["collector_W"]
    t=pos["contact_W"]+neg["contact_W"]
    total=float(c.sum()+t.sum())
    return c/total,t/total,{"synthetic_unit_current_loss_W":total,
            "collector_fraction":float(c.sum()/total),"contact_fraction":float(t.sum()/total),
            "max_kcl_residual_A":max(pos["max_kcl_residual_A"],neg["max_kcl_residual_A"])}


def allocate(total_W,ohmic_W,fraction,collector_weights,contact_weights):
    c,t=map(lambda x:np.asarray(x,dtype=float),(collector_weights,contact_weights))
    if c.ndim!=2 or c.shape!=t.shape or not np.isfinite(c).all() or not np.isfinite(t).all() or np.any(c<0) or np.any(t<0) or not np.isclose(c.sum()+t.sum(),1):
        raise ValueError("invalid normalized source maps")
    if not np.isfinite([total_W,ohmic_W,fraction]).all() or not 0<=fraction<=1 or ohmic_W<0 or total_W<0 or ohmic_W>total_W+1e-9:
        raise ValueError("invalid power split")
    redistributed=fraction*ohmic_W
    bulk=np.full(c.shape,(total_W-redistributed)/c.size)
    collector_heat=redistributed*c
    contact_heat=redistributed*t
    return bulk,collector_heat,contact_heat
