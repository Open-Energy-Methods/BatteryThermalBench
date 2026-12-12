"""Conservative cell-centred 2D sheet thermal finite-volume solver.

SI units, uniform rectangular geometry, homogeneous orthotropic conductivity,
through-thickness uniform temperature. Boundary loss conductances are supplied
in W/K per control volume; no material or cooling parameters are fitted.
"""
from dataclasses import dataclass
import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import factorized


@dataclass(frozen=True)
class Sheet:
    lx: float
    ly: float
    thickness: float
    nx: int
    ny: int
    volumetric_capacity: float
    kx: float
    ky: float

    def __post_init__(self):
        if not isinstance(self.nx,int) or not isinstance(self.ny,int) or min(self.nx,self.ny)<1:
            raise ValueError("invalid grid")
        p=[self.lx,self.ly,self.thickness,self.volumetric_capacity,self.kx,self.ky]
        if not np.isfinite(p).all() or min(p)<=0:
            raise ValueError("invalid sheet properties")

    @property
    def shape(self):
        return self.ny,self.nx

    @property
    def dx(self):
        return self.lx/self.nx

    @property
    def dy(self):
        return self.ly/self.ny

    @property
    def capacity(self):
        return self.volumetric_capacity*self.dx*self.dy*self.thickness

    def conduction(self):
        """Symmetric positive graph Laplacian: pairwise face heat flows."""
        r,c,v=[],[],[]
        for y in range(self.ny):
            for x in range(self.nx):
                j=y*self.nx+x
                for xx,yy,g in ((x+1,y,self.kx*self.thickness*self.dy/self.dx),
                               (x,y+1,self.ky*self.thickness*self.dx/self.dy)):
                    if xx>=self.nx or yy>=self.ny:
                        continue
                    k=yy*self.nx+xx
                    r.extend([j,j,k,k]); c.extend([j,k,j,k]); v.extend([g,-g,-g,g])
        return coo_matrix((v,(r,c)),shape=(self.nx*self.ny,)*2).tocsc()

    def face_conductance(self,h_front,h_back):
        """Broad-face convection (both exposed faces); W/K per cell."""
        if not np.isfinite([h_front,h_back]).all() or min(h_front,h_back)<0:
            raise ValueError("invalid convection")
        return np.full(self.shape,(h_front+h_back)*self.dx*self.dy)

    def edge_patch(self,edge,start,stop,h):
        """Convective/contact Robin patch on a narrow edge.

        start/stop in metres along x for north/south, y for west/east.
        h in W/m2/K; exact geometric overlap makes total G grid-independent.
        Contact/spreading resistance is not modeled separately.
        """
        if edge not in ("north","south","west","east"):
            raise ValueError("invalid edge")
        horizontal=edge in ("north","south")
        length=self.lx if horizontal else self.ly
        n=self.nx if horizontal else self.ny
        if not np.isfinite([start,stop,h]).all() or not 0<=start<stop<=length or h<0:
            raise ValueError("invalid patch")
        coords=np.linspace(0,length,n+1)
        overlap=np.maximum(0,np.minimum(coords[1:],stop)-np.maximum(coords[:-1],start))
        g=h*self.thickness*overlap
        out=np.zeros(self.shape)
        if edge=="north": out[-1,:]=g
        elif edge=="south": out[0,:]=g
        elif edge=="east": out[:,-1]=g
        else: out[:,0]=g
        return out


class ImplicitSheet:
    """Backward Euler with fixed conductance fields and variable sources.

    Each reservoir has an independent temperature and nonnegative G field.
    Sources are cell-integrated watts, not W/m3. Heat rejection is signed.
    """
    def __init__(self,sheet,dt,reservoirs=()):
        if not np.isfinite(dt) or dt<=0:
            raise ValueError("invalid step")
        self.sheet=sheet
        self.dt=dt
        self.g=tuple(self.field(x,"conductance") for x in reservoirs)
        if any(np.any(x<0) for x in self.g):
            raise ValueError("negative conductance")
        total=sum(self.g,np.zeros(sheet.shape))
        self.matrix=sheet.conduction()+diags((total+sheet.capacity/dt).ravel(),format="csc")
        self.solve=factorized(self.matrix)

    def field(self,value,label):
        x=np.asarray(value,dtype=float)
        if x.ndim==0:
            x=np.full(self.sheet.shape,float(x))
        if x.shape!=self.sheet.shape or not np.isfinite(x).all():
            raise ValueError(f"invalid {label} field")
        return x.copy()

    def step(self,temperature,power,reservoir_temperatures=()):
        t=self.field(temperature,"temperature")
        q=self.field(power,"power")
        if np.any(t<=0) or len(reservoir_temperatures)!=len(self.g):
            raise ValueError("invalid temperature or reservoir count")
        ta=tuple(self.field(x,"reservoir temperature") for x in reservoir_temperatures)
        if any(np.any(x<=0) for x in ta):
            raise ValueError("nonpositive reservoir temperature")
        c=self.sheet.capacity
        rhs=c/self.dt*t+q+sum((g*a for g,a in zip(self.g,ta)),np.zeros(self.sheet.shape))
        nxt=self.solve(rhs.ravel()).reshape(self.sheet.shape)
        if not np.isfinite(nxt).all() or np.any(nxt<=0):
            raise ValueError("nonphysical solution")
        storage=c*float(np.sum(nxt-t))
        supplied=self.dt*float(q.sum())
        rejected=[self.dt*float(np.sum(g*(nxt-a))) for g,a in zip(self.g,ta)]
        closure=storage-supplied+sum(rejected)
        scale=max(1.,abs(storage),abs(supplied),sum(map(abs,rejected)))
        if abs(closure)>1e-8*scale:
            raise ArithmeticError("energy balance failed")
        return nxt,{"stored_J":storage,"source_J":supplied,
                    "reservoir_rejected_J":rejected,"closure_J":closure}
