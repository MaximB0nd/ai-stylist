"""Verify rank convention and inclusive regression boundary without service mocks."""
from client import p95
from summarize import regression


def test_nearest_rank():
    assert p95(list(range(1,201)))==190


def test_equal_threshold_passes():
    assert regression(100,120)['verdict']=='PASS'


def test_above_threshold_warns():
    assert regression(100,120.001)['verdict']=='WARN'


def test_improvement_passes():
    assert regression(100,90)['verdict']=='PASS'
