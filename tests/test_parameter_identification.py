from pathlib import Path
import sys
import numpy as np
import pytest
from openpyxl import Workbook

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from audit_parameter_sources import inspect_sheet,reversal_diagnostic
from sample_domain_ecm import predict,design_rank,tau_from_clock


def test_workbook_column_order_and_header():
    s=Workbook().active
    s.append(["SOC","V"])
    s.append([0,3.0])
    s.append([0.5,3.3])
    s.append([1,3.4])
    c=inspect_sheet(s)["column_profiles"]
    assert c[0]["text_examples"]==[[1,"SOC"]]
    assert c[0]["strictly_increasing"]
    assert c[1]["numeric_max"]==3.4


def test_reversal_resistance_known_synthetic():
    i=np.array([-72.,72.,72.,-72.])
    e=np.column_stack([np.arange(4),3.3+.002*i,i,np.full(4,22)])
    r=reversal_diagnostic(e,72)
    assert r["to_charge"]["median_mohm"]==pytest.approx(2)
    assert r["to_discharge"]["median_mohm"]==pytest.approx(2)


def test_no_reversal_is_missing_not_zero():
    e=np.column_stack([np.arange(3),np.ones(3)*3.3,np.ones(3)*72,np.ones(3)*22])
    assert reversal_diagnostic(e,72)["to_charge"]["median_mohm"] is None


def test_exact_discrete_step():
    i=np.ones(5)*10
    v=predict(i,np.ones(5)*3.3,.001,.002,.5)
    assert np.allclose(v,3.31+.02*(1-.5**np.arange(5)))


def test_direction_offset_confounds_resistance_at_one_rate():
    rank,n,_=design_rank([-72,72,-72,72],True)
    assert rank==2 and n==3
    rank,n,_=design_rank([-72,72,-36,36],True)
    assert rank==n==3


def test_clock_scales_tau():
    assert tau_from_clock(.8,2)==pytest.approx(2*tau_from_clock(.8,1))
