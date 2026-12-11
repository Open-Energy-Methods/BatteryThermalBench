"""Constant-parameter energy-accounting kernels, SI units.

No cell-specific fitted values or safety limits. A mean electrical heat rate
is passed to the exact constant-source thermal step; substep convergence
is needed for transient heat/temperature coupling.
"""
import math


def rc_step(i,p,r0,r1,c1,dt):
    if not all(map(math.isfinite,(i,p,r0,r1,c1,dt))) or r0<0 or min(r1,c1,dt)<=0:
        raise ValueError("invalid RC inputs")
    tau=r1*c1
    k=-math.expm1(-dt/tau)
    p_inf=i*r1
    p_end=p+(p_inf-p)*k
    int_p=p_inf*dt+(p-p_inf)*tau*k
    polarization_work=i*int_p
    stored_delta=.5*c1*(p_end-p)*(p_end+p)
    irreversible=i*i*r0*dt+polarization_work-stored_delta
    work=i*i*r0*dt+polarization_work
    return {"p_end_V":p_end,"irreversible_J":irreversible,
            "polarization_storage_change_J":stored_delta,
            "excess_electrical_work_J":work}


def thermal_step(t,tamb,capacity,g,q,dt):
    """Exact one-node temperature with constant signed heat rate q."""
    if not all(map(math.isfinite,(t,tamb,capacity,g,q,dt))) or min(t,tamb,capacity,dt)<=0 or g<0:
        raise ValueError("invalid thermal inputs (Kelvin)")
    if g==0:
        end=t+q*dt/capacity
        loss=0.
    else:
        x=g*dt/capacity
        k=-math.expm1(-x)
        end=t+(tamb-t)*k+(q*dt/capacity)*(k/x)
        # Integral heat rejected; use balance, with independent analytic
        # integration in tests to verify this expression.
        loss=q*dt-capacity*(end-t)
    if end<=0:
        raise ValueError("nonphysical temperature")
    return {"T_end_K":end,"input_heat_J":q*dt,
            "stored_heat_J":capacity*(end-t),"rejected_heat_J":loss}


def coupled_step(i,p,t,tamb,r0,r1,c1,capacity,g,entropy,dt):
    """First-order coupling: reversible heat evaluated at initial T.

    Entropy must be the full-cell equilibrium derivative in V/K and
    current positive for charge. Not valid for an arbitrary electrode table.
    """
    if not math.isfinite(entropy):
        raise ValueError("invalid entropy")
    el=rc_step(i,p,r0,r1,c1,dt)
    rev=i*t*entropy*dt
    th=thermal_step(t,tamb,capacity,g,(el["irreversible_J"]+rev)/dt,dt)
    return {**el,**th,"reversible_heat_J":rev}
