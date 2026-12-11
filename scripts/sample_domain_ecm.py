"""Conditional sample-domain one-RC response and identifiability diagnostic.

Inputs require independently qualified pseudo-OCP per sample. No source-specific
parameters are embedded. RC coefficient a is dimensionless per sample.
"""
import numpy as np


def predict(current, ocp, r0, r1, a, p0=0.0):
    current=np.asarray(current,dtype=float)
    ocp=np.asarray(ocp,dtype=float)
    if current.ndim!=1 or current.shape!=ocp.shape or len(current)<2:
        raise ValueError("aligned 1D inputs required")
    if not np.isfinite(current).all() or not np.isfinite(ocp).all():
        raise ValueError("nonfinite signals")
    if not np.isfinite([r0,r1,a,p0]).all() or r0<0 or r1<=0 or not 0<a<1:
        raise ValueError("invalid parameters")
    p=np.empty(len(current))
    p[0]=p0
    for k in range(len(current)-1):
        p[k+1]=a*p[k]+(1-a)*r1*current[k]
    return ocp+r0*current+p


def design_rank(current, sign_offset=False):
    """Rank of static columns I, 1, optionally sign(I).

    At one nonzero absolute current, I and sign(I) are collinear:
    fitting arbitrary direction-dependent OCP offsets confounds R0.
    """
    i=np.asarray(current,dtype=float)
    if i.ndim!=1 or len(i)<2 or not np.isfinite(i).all():
        raise ValueError("invalid current")
    cols=[i,np.ones_like(i)]
    if sign_offset:
        cols.append(np.sign(i))
    x=np.column_stack(cols)
    scale=np.linalg.norm(x,axis=0)
    x=x/np.where(scale>0,scale,1)
    s=np.linalg.svd(x,compute_uv=False)
    return int(np.linalg.matrix_rank(x)), len(cols), s


def tau_from_clock(a, dt):
    if not np.isfinite([a,dt]).all() or not 0<a<1 or dt<=0:
        raise ValueError("invalid decay/clock")
    return -dt/np.log(a)
